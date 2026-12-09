"""Configurable workflow orchestration with evidence-gated task completion."""
import json
import sqlite3
from uuid import uuid4

from chatpair.repositories.workflow import WorkflowRepository
from chatpair.repositories.participants import ParticipantRepository
from chatpair.repositories.runs import RunRepository
from chatpair.services.decisions import HumanDecisionQueue
from chatpair.services.state import StateManager
from chatpair.services.permissions import PermissionManager, RoleManager


class WorkflowEngine:
    """Controls stage/task lifecycle. Owner identity must come from trusted auth context."""
    EVIDENCE_TYPES = {"text", "test_result", "commit", "file_reference", "url"}

    def __init__(self, connection: sqlite3.Connection):
        self.connection = connection
        self.repo = WorkflowRepository(connection)
        self.participants = ParticipantRepository(connection)
        self.runs = RunRepository(connection)
        self.decisions = HumanDecisionQueue(connection)
        self.states = StateManager(connection)
        self.permissions = PermissionManager(connection)
        self.roles = RoleManager(connection)

    def configure(self, *, project_id: str, run_id: str, stages: list[dict]):
        run = self.runs.get(run_id)
        if run is None or run.project_id != project_id:
            raise ValueError("Run does not belong to this project")
        if run.status not in {"CREATED", "INITIALIZING"}:
            raise ValueError("Workflow can only be configured before the run starts")
        normalized = self._validate_definition(stages, project_id)
        self.connection.execute("BEGIN IMMEDIATE")
        try:
            current_run = self.connection.execute("SELECT status FROM runs WHERE id=? AND project_id=?", (run_id, project_id)).fetchone()
            if current_run is None or current_run["status"] not in {"CREATED", "INITIALIZING"}:
                raise ValueError("Run changed state before workflow configuration")
            if self.connection.execute("SELECT 1 FROM workflow_stages WHERE run_id=? LIMIT 1", (run_id,)).fetchone():
                raise ValueError("Workflow is already configured for this run")
            for index, stage in enumerate(normalized, 1):
                saved = self.repo.create_stage(
                    project_id=project_id, run_id=run_id, stage_key=stage["key"], name=stage["name"],
                    objective=stage["objective"], sequence=index, required_inputs=stage["required_inputs"],
                    allowed_next_stage_keys=stage["allowed_next_stage_keys"],
                    requires_human_approval=stage["requires_human_approval"],
                )
                for task in stage["tasks"]:
                    self.repo.create_task(project_id=project_id, run_id=run_id, stage_id=saved.id,
                        task_key=task["key"], title=task["title"], description=task["description"],
                        assigned_participant_id=task["assigned_participant_id"],
                        sequence_criteria=task["acceptance_criteria"])
            self._event(project_id, run_id, "WORKFLOW_CONFIGURED", "Workflow definition persisted",
                        {"stage_count": len(normalized), "stage_keys": [s["key"] for s in normalized]})
            self.connection.commit()
        except Exception:
            if self.connection.in_transaction: self.connection.rollback()
            raise
        return self.repo.list_stages(run_id)

    def start(self, *, run_id: str):
        run = self.runs.get(run_id)
        if run is None or run.status != "RUNNING":
            raise ValueError("Workflow can only start while its run is RUNNING")
        stages = self.repo.list_stages(run_id)
        if not stages: raise ValueError("No workflow is configured for this run")
        self.connection.execute("BEGIN IMMEDIATE")
        try:
            current_run = self.connection.execute("SELECT status FROM runs WHERE id=?", (run_id,)).fetchone()
            if current_run is None or current_run["status"] != "RUNNING":
                raise ValueError("Workflow run changed state before activation")
            if any(stage.status != "PENDING" for stage in stages): raise ValueError("Workflow has already started or changed")
            now=self._now(); first=stages[0]
            self.connection.execute("UPDATE workflow_stages SET status='ACTIVE',updated_at=? WHERE id=? AND status='PENDING'",(now,first.id))
            self.connection.execute("UPDATE workflow_tasks SET status='READY',updated_at=? WHERE stage_id=? AND status='PENDING'",(now,first.id))
            self._event(first.project_id,run_id,"WORKFLOW_STARTED","First workflow stage activated",{"stage_id":first.id})
            self.connection.commit()
        except Exception:
            if self.connection.in_transaction: self.connection.rollback()
            raise
        return self.repo.get_stage(first.id)

    def supply_stage_input(self, *, stage_id: str, input_key: str, content: str, supplied_by: str):
        stage=self.repo.get_stage(stage_id)
        if stage is None: raise ValueError("Stage not found")
        if stage.status!="ACTIVE": raise ValueError("Inputs can only be supplied to the active stage")
        self._require_run_status(stage.run_id, {"RUNNING"}, "supply stage inputs")
        if input_key not in stage.required_inputs: raise ValueError("Input key is not declared as required by this stage")
        participant=self._enabled_participant(supplied_by,stage.project_id)
        if not isinstance(content,str) or not content.strip(): raise ValueError("Input content must not be empty")
        self.connection.execute("BEGIN IMMEDIATE")
        try:
            current = self.connection.execute(
                """SELECT r.status AS run_status,s.status AS stage_status
                   FROM runs r JOIN workflow_stages s ON s.run_id=r.id
                   WHERE r.id=? AND s.id=?""",
                (stage.run_id, stage.id),
            ).fetchone()
            if current is None or current["run_status"] != "RUNNING" or current["stage_status"] != "ACTIVE":
                raise ValueError("Run or stage changed state before input was recorded")
            self.connection.execute("INSERT INTO workflow_stage_inputs(id,project_id,run_id,stage_id,input_key,content,supplied_by,created_at) VALUES(?,?,?,?,?,?,?,?)",(str(uuid4()),stage.project_id,stage.run_id,stage.id,input_key,content.strip(),participant.id,self._now()))
            self._event(stage.project_id,stage.run_id,"WORKFLOW_INPUT_SUPPLIED","Required stage input recorded",{"stage_id":stage.id,"input_key":input_key,"supplied_by":supplied_by},actor_type="participant",actor_id=supplied_by)
            self.connection.commit()
        except Exception:
            if self.connection.in_transaction: self.connection.rollback()
            raise
        return self.connection.execute("SELECT * FROM workflow_stage_inputs WHERE stage_id=? AND input_key=?",(stage.id,input_key)).fetchone()

    def start_task(self, *, task_id: str, actor_id: str):
        task=self.repo.get_task(task_id)
        if task is None: raise ValueError("Task not found")
        if not isinstance(actor_id, str) or not actor_id.strip(): raise ValueError("Task actor is required")
        self._enabled_participant(actor_id,task.project_id)
        self._require_run_status(task.run_id, {"RUNNING"}, "start tasks")
        if task.assigned_participant_id is not None and task.assigned_participant_id!=actor_id: raise PermissionError("Task is assigned to another participant")
        permission = self.permissions.check(project_id=task.project_id, actor_id=actor_id,
                                             action_key="task.execute_in_scope", run_id=task.run_id)
        if permission.outcome.value != "ALLOW":
            raise PermissionError(f"Participant cannot execute workflow tasks: {permission.reason}")
        stage=self.repo.get_stage(task.stage_id)
        if stage.status!="ACTIVE": raise ValueError("Tasks can only start in the active stage")
        missing=[key for key in stage.required_inputs if not self.connection.execute("SELECT 1 FROM workflow_stage_inputs WHERE stage_id=? AND input_key=?",(stage.id,key)).fetchone()]
        if missing: raise ValueError(f"Stage is missing required input(s): {', '.join(missing)}")
        if task.status not in {"READY","REWORK"}: raise ValueError(f"Cannot start task in {task.status}")
        self.connection.execute("BEGIN IMMEDIATE")
        try:
            current = self.connection.execute(
                """SELECT r.status AS run_status,s.status AS stage_status,t.status AS task_status
                   FROM workflow_tasks t JOIN workflow_stages s ON s.id=t.stage_id
                   JOIN runs r ON r.id=t.run_id WHERE t.id=?""", (task_id,)
            ).fetchone()
            if current is None or current["run_status"] != "RUNNING" or current["stage_status"] != "ACTIVE":
                raise ValueError("Run or stage changed state before task activation")
            if current["task_status"] not in {"READY", "REWORK"}:
                raise ValueError("Task state changed concurrently")
            now=self._now(); cur=self.connection.execute("UPDATE workflow_tasks SET status='IN_PROGRESS',updated_at=? WHERE id=? AND status IN ('READY','REWORK')",(now,task_id))
            if cur.rowcount!=1: raise ValueError("Task state changed concurrently")
            self._event(task.project_id,task.run_id,"WORKFLOW_TASK_STARTED","Task started",{"task_id":task_id,"actor_id":actor_id},actor_type="participant",actor_id=actor_id)
            self.connection.commit()
        except Exception:
            if self.connection.in_transaction: self.connection.rollback()
            raise
        return self.repo.get_task(task_id)

    def submit_evidence(self, *, task_id: str, criterion_id: str, submitted_by: str, evidence_type: str, content: str):
        task=self.repo.get_task(task_id)
        if task is None: raise ValueError("Task not found")
        if not isinstance(submitted_by, str) or not submitted_by.strip(): raise ValueError("Evidence submitter is required")
        self._enabled_participant(submitted_by,task.project_id)
        self._require_run_status(task.run_id, {"RUNNING"}, "submit task evidence")
        if task.assigned_participant_id is not None and task.assigned_participant_id!=submitted_by: raise PermissionError("Only the assigned participant may submit task evidence")
        permission = self.permissions.check(project_id=task.project_id, actor_id=submitted_by,
                                             action_key="task.execute_in_scope", run_id=task.run_id)
        if permission.outcome.value != "ALLOW":
            raise PermissionError(f"Participant cannot submit engineering evidence: {permission.reason}")
        if task.status not in {"IN_PROGRESS","REWORK"}: raise ValueError("Evidence can only be submitted for an in-progress or rework task")
        criterion=self.repo.get_criterion(criterion_id)
        if criterion is None or criterion.task_id!=task_id: raise ValueError("Acceptance criterion does not belong to this task")
        if not isinstance(evidence_type, str) or evidence_type not in self.EVIDENCE_TYPES: raise ValueError("Unsupported evidence type")
        if not isinstance(content,str) or not content.strip(): raise ValueError("Evidence content must not be empty")
        self.connection.execute("BEGIN IMMEDIATE")
        try:
            current = self.connection.execute(
                """SELECT r.status AS run_status,s.status AS stage_status,t.status AS task_status
                   FROM workflow_tasks t JOIN workflow_stages s ON s.id=t.stage_id
                   JOIN runs r ON r.id=t.run_id WHERE t.id=?""", (task_id,)
            ).fetchone()
            if current is None or current["run_status"] != "RUNNING" or current["stage_status"] != "ACTIVE":
                raise ValueError("Run or stage changed state before evidence submission")
            if current["task_status"] not in {"IN_PROGRESS", "REWORK"}:
                raise ValueError("Task state changed before evidence submission")
            evidence=self.repo.submit_evidence(project_id=task.project_id,run_id=task.run_id,task_id=task_id,criterion_id=criterion_id,submitted_by=submitted_by,evidence_type=evidence_type,content=content.strip())
            self._event(task.project_id,task.run_id,"TASK_EVIDENCE_SUBMITTED","Acceptance evidence submitted",{"task_id":task_id,"criterion_id":criterion_id,"evidence_id":evidence.id,"submitted_by":submitted_by,"evidence_type":evidence_type},actor_type="participant",actor_id=submitted_by)
            self.connection.commit()
        except Exception:
            if self.connection.in_transaction: self.connection.rollback()
            raise
        return evidence

    def verify_evidence(self, *, evidence_id: str, accepted: bool, verified_by_role: str, note: str):
        if verified_by_role!="human_owner": raise PermissionError("Only the authenticated human owner may verify acceptance evidence")
        evidence=self.repo.get_evidence(evidence_id)
        if evidence is None: raise ValueError("Evidence not found")
        if not isinstance(accepted,bool): raise ValueError("accepted must be boolean")
        if not isinstance(note,str) or not note.strip(): raise ValueError("A verification note is required")
        task=self.repo.get_task(evidence.task_id)
        self._require_run_status(task.run_id, {"RUNNING", "PAUSED"}, "verify task evidence")
        self.connection.execute("BEGIN IMMEDIATE")
        try:
            current = self.connection.execute("SELECT status FROM runs WHERE id=?", (task.run_id,)).fetchone()
            if current is None or current["status"] not in {"RUNNING", "PAUSED"}:
                raise ValueError("Run changed state before evidence verification")
            verified=self.repo.verify_evidence(evidence_id,accepted=accepted,verified_by=verified_by_role,note=note.strip())
            now=self._now()
            if not accepted:
                self.connection.execute("UPDATE workflow_tasks SET status='REWORK',completed_at=NULL,updated_at=? WHERE id=? AND status!='COMPLETED'",(now,task.id))
                self._event(task.project_id,task.run_id,"WORKFLOW_TASK_REWORK","Acceptance evidence rejected; task returned for rework",{"task_id":task.id,"evidence_id":evidence_id},actor_type="human_owner",actor_id=verified_by_role,outcome="REWORK")
            else:
                missing=self.connection.execute("""SELECT COUNT(*) FROM task_acceptance_criteria c WHERE c.task_id=? AND c.is_required=1 AND NOT EXISTS (SELECT 1 FROM task_evidence e WHERE e.criterion_id=c.id AND e.status='VERIFIED')""",(task.id,)).fetchone()[0]
                if missing==0:
                    self.connection.execute("UPDATE workflow_tasks SET status='COMPLETED',completed_at=?,updated_at=? WHERE id=? AND status IN ('IN_PROGRESS','REWORK')",(now,now,task.id))
                    self._event(task.project_id,task.run_id,"WORKFLOW_TASK_COMPLETED","All required acceptance criteria have verified evidence",{"task_id":task.id})
            self._event(task.project_id,task.run_id,"TASK_EVIDENCE_VERIFIED" if accepted else "TASK_EVIDENCE_REJECTED","Evidence reviewed by human owner",{"task_id":task.id,"evidence_id":evidence_id,"verified_by":verified_by_role,"note":note.strip()},actor_type="human_owner",actor_id=verified_by_role,outcome="ACCEPTED" if accepted else "REJECTED")
            self.connection.commit()
        except Exception:
            if self.connection.in_transaction: self.connection.rollback()
            raise
        return verified,self.repo.get_task(task.id)

    def return_task_for_rework(self, *, task_id: str, requested_by_role: str, reason: str):
        if requested_by_role != "human_owner":
            raise PermissionError("Only the authenticated human owner may return a completed task for rework")
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("A rework reason is required")
        task = self.repo.get_task(task_id)
        if task is None:
            raise ValueError("Task not found")
        stage = self.repo.get_stage(task.stage_id)
        if stage.status != "ACTIVE" or task.status != "COMPLETED":
            raise ValueError("Only a completed task in the active stage can be returned for rework")
        self.connection.execute("BEGIN IMMEDIATE")
        try:
            current = self.connection.execute(
                """SELECT r.status AS run_status,s.status AS stage_status,t.status AS task_status
                   FROM workflow_tasks t JOIN workflow_stages s ON s.id=t.stage_id
                   JOIN runs r ON r.id=t.run_id WHERE t.id=?""", (task_id,)
            ).fetchone()
            if current is None or current["run_status"] not in {"RUNNING", "PAUSED"} or current["stage_status"] != "ACTIVE" or current["task_status"] != "COMPLETED":
                raise ValueError("Run, stage or task changed state before rework")
            now = self._now()
            cur = self.connection.execute(
                "UPDATE workflow_tasks SET status='REWORK',completed_at=NULL,updated_at=? WHERE id=? AND status='COMPLETED'",
                (now, task_id),
            )
            if cur.rowcount != 1:
                raise ValueError("Task state changed concurrently")
            self.connection.execute(
                """UPDATE task_evidence SET status='SUPERSEDED',verified_by=?,verified_at=?,verification_note=?
                   WHERE task_id=? AND status='VERIFIED'""",
                (requested_by_role, now, reason.strip(), task_id),
            )
            self._event(task.project_id, task.run_id, "WORKFLOW_TASK_REWORK", reason,
                        {"task_id": task_id, "requested_by": requested_by_role},
                        actor_type="human_owner", actor_id=requested_by_role, outcome="REWORK")
            self.connection.commit()
        except Exception:
            if self.connection.in_transaction:
                self.connection.rollback()
            raise
        return self.repo.get_task(task_id)

    def advance_stage(self, *, stage_id: str, next_stage_key: str | None = None):
        stage=self.repo.get_stage(stage_id)
        if stage is None: raise ValueError("Stage not found")
        if stage.status!="ACTIVE": raise ValueError("Only an ACTIVE stage can advance")
        self._require_run_status(stage.run_id, {"RUNNING"}, "advance workflow stages")
        self._require_tasks_complete(stage_id)
        target=self._resolve_next_stage(stage,next_stage_key)
        if stage.requires_human_approval: raise ValueError("This stage requires owner approval; use request_stage_approval")
        return self._complete_stage(stage,target)

    def request_stage_approval(self, *, stage_id: str, requester_id: str):
        stage=self.repo.get_stage(stage_id)
        if stage is None: raise ValueError("Stage not found")
        if stage.status=="AWAITING_APPROVAL" and stage.approval_request_id:
            return self.decisions.get(stage.approval_request_id)
        if stage.status!="ACTIVE" or not stage.requires_human_approval: raise ValueError("Stage is not configured for an approval gate")
        self._require_tasks_complete(stage.id); self._enabled_participant(requester_id,stage.project_id)
        request=self.decisions.submit(project_id=stage.project_id,run_id=stage.run_id,requester_id=requester_id,
            action_key="workflow.stage.complete",scope_key=stage.stage_key,
            reason=f"Stage '{stage.name}' met task acceptance criteria and requires owner approval",
            context={"stage_id":stage.id,"stage_key":stage.stage_key,"objective":stage.objective},
            idempotency_key=f"workflow-stage-approval:{stage.id}:{stage.approval_attempts + 1}")
        self.connection.execute("BEGIN IMMEDIATE")
        try:
            cur=self.connection.execute("UPDATE workflow_stages SET status='AWAITING_APPROVAL',approval_request_id=?,approval_attempts=approval_attempts+1,updated_at=? WHERE id=? AND status='ACTIVE'",(request.id,self._now(),stage.id))
            if cur.rowcount!=1: raise ValueError("Stage state changed concurrently")
            self._event(stage.project_id,stage.run_id,"WORKFLOW_STAGE_APPROVAL_REQUESTED","Stage awaits human-owner approval",{"stage_id":stage.id,"request_id":request.id})
            self.connection.commit()
        except Exception:
            if self.connection.in_transaction: self.connection.rollback()
            raise
        return request

    def resolve_stage_approval(self, *, stage_id: str, approved: bool, resolved_by_role: str, note: str | None = None):
        stage=self.repo.get_stage(stage_id)
        if stage is None or stage.status!="AWAITING_APPROVAL" or not stage.approval_request_id: raise ValueError("Stage has no pending approval request")
        request=self.decisions.resolve(request_id=stage.approval_request_id,approved=approved,resolved_by_role=resolved_by_role,note=note)
        if not approved:
            self.connection.execute("BEGIN IMMEDIATE")
            try:
                self.connection.execute("UPDATE workflow_stages SET status='ACTIVE',approval_request_id=NULL,updated_at=? WHERE id=? AND status='AWAITING_APPROVAL'",(self._now(),stage.id))
                self._event(stage.project_id,stage.run_id,"WORKFLOW_STAGE_APPROVAL_REJECTED","Owner rejected stage completion",{"stage_id":stage.id,"request_id":request.id},actor_type="human_owner",actor_id=resolved_by_role,outcome="REJECTED")
                self.connection.commit()
            except Exception:
                if self.connection.in_transaction: self.connection.rollback()
                raise
            return self.repo.get_stage(stage_id)
        if self.runs.get(stage.run_id).status!="RUNNING": return self.repo.get_stage(stage_id)
        return self.finalize_approved_stage(stage_id=stage_id)

    def finalize_approved_stage(self, *, stage_id: str):
        stage=self.repo.get_stage(stage_id)
        if stage is None or stage.status!="AWAITING_APPROVAL" or not stage.approval_request_id: raise ValueError("Stage has no approved pending finalization")
        request=self.decisions.get(stage.approval_request_id)
        if request is None or request.status!="APPROVED": raise ValueError("Stage approval has not been granted")
        if self.runs.get(stage.run_id).status!="RUNNING": raise ValueError("Run is still gated or paused; resolve other decisions and resume first")
        self._require_tasks_complete(stage.id)
        return self._complete_stage(stage,self._resolve_next_stage(stage,None))

    def _complete_stage(self,stage,target):
        self.connection.execute("BEGIN IMMEDIATE")
        try:
            current = self.connection.execute("SELECT status FROM runs WHERE id=?", (stage.run_id,)).fetchone()
            if current is None or current["status"] != "RUNNING":
                raise ValueError("Run is no longer RUNNING; stage cannot advance")
            self._require_tasks_complete(stage.id)
            now=self._now(); cur=self.connection.execute("UPDATE workflow_stages SET status='COMPLETED',updated_at=? WHERE id=? AND status IN ('ACTIVE','AWAITING_APPROVAL')",(now,stage.id))
            if cur.rowcount!=1: raise ValueError("Stage state changed concurrently")
            if target is not None:
                cur=self.connection.execute("UPDATE workflow_stages SET status='ACTIVE',updated_at=? WHERE id=? AND status IN ('PENDING','READY')",(now,target.id))
                if cur.rowcount!=1: raise ValueError("Next stage is not available")
                self.connection.execute("UPDATE workflow_tasks SET status='READY',updated_at=? WHERE stage_id=? AND status='PENDING'",(now,target.id))
            self._event(stage.project_id,stage.run_id,"WORKFLOW_STAGE_COMPLETED","Stage acceptance criteria satisfied",{"stage_id":stage.id,"next_stage_id":target.id if target else None})
            remaining=self.connection.execute("SELECT COUNT(*) FROM workflow_stages WHERE run_id=? AND status!='COMPLETED'",(stage.run_id,)).fetchone()[0]
            if remaining==0: self._event(stage.project_id,stage.run_id,"WORKFLOW_COMPLETED","All workflow stages completed",{"stage_id":stage.id})
            self.connection.commit()
        except Exception:
            if self.connection.in_transaction: self.connection.rollback()
            raise
        if target is None:
            run=self.runs.get(stage.run_id)
            if run and run.status=="RUNNING": self.states.transition(stage.run_id,"COMPLETED",reason="All workflow stages and acceptance criteria completed",expected_status="RUNNING")
        return self.repo.get_stage(stage.id)

    def _resolve_next_stage(self,stage,next_key):
        stages=self.repo.list_stages(stage.run_id); later=[s for s in stages if s.sequence>stage.sequence]
        allowed=stage.allowed_next_stage_keys
        if next_key is None:
            choices=allowed if allowed else ([later[0].stage_key] if later else [])
            if len(choices)>1: raise ValueError("An explicit allowed next_stage_key is required")
            next_key=choices[0] if choices else None
        if next_key is None: return None
        target=next((s for s in stages if s.stage_key==next_key),None)
        if target is None or target.sequence<=stage.sequence: raise ValueError("Next stage must be a later stage in this workflow")
        if allowed and next_key not in allowed: raise ValueError("Requested stage transition is not allowed by the workflow definition")
        return target

    def _require_run_status(self, run_id, allowed, operation):
        run = self.runs.get(run_id)
        if run is None or run.status not in allowed:
            raise ValueError(f"Cannot {operation} while run is {run.status if run else 'missing'}")

    def _require_tasks_complete(self,stage_id):
        incomplete=self.connection.execute("SELECT COUNT(*) FROM workflow_tasks WHERE stage_id=? AND status!='COMPLETED'",(stage_id,)).fetchone()[0]
        if incomplete: raise ValueError(f"Stage has {incomplete} incomplete task(s)")

    def _enabled_participant(self,participant_id,project_id):
        participant=self.participants.get(participant_id)
        if participant is None or participant.project_id!=project_id or not participant.enabled: raise PermissionError("Actor must be an enabled participant in this project")
        return participant

    def _validate_definition(self,stages,project_id):
        if not isinstance(stages,list) or not stages: raise ValueError("Workflow must contain at least one stage")
        normalized=[]; keys=set()
        for stage in stages:
            if not isinstance(stage,dict): raise ValueError("Each stage definition must be an object")
            key,name,objective=(stage.get(k) for k in ("key","name","objective"))
            if not all(isinstance(v,str) and v.strip() for v in (key,name,objective)): raise ValueError("Each stage requires non-empty key, name and objective")
            key,name,objective=key.strip(),name.strip(),objective.strip()
            if key in keys: raise ValueError(f"Duplicate stage key: {key}")
            keys.add(key)
            tasks=stage.get("tasks")
            if not isinstance(tasks,list) or not tasks: raise ValueError(f"Stage {key} must contain at least one task")
            task_keys=set(); clean_tasks=[]
            for task in tasks:
                if not isinstance(task,dict): raise ValueError("Each task definition must be an object")
                tkey,title=task.get("key"),task.get("title")
                if not all(isinstance(v,str) and v.strip() for v in (tkey,title)): raise ValueError("Each task requires non-empty key and title")
                tkey,title=tkey.strip(),title.strip()
                if tkey in task_keys: raise ValueError(f"Duplicate task key in stage {key}: {tkey}")
                task_keys.add(tkey)
                criteria=task.get("acceptance_criteria")
                if not isinstance(criteria,list) or not criteria: raise ValueError(f"Task {tkey} must define acceptance criteria")
                ckeys=set(); clean_criteria=[]
                for criterion in criteria:
                    if not isinstance(criterion,dict) or not all(isinstance(criterion.get(k),str) and criterion[k].strip() for k in ("key","description")): raise ValueError(f"Task {tkey} has an invalid acceptance criterion")
                    criterion_key,criterion_description=criterion["key"].strip(),criterion["description"].strip()
                    if criterion_key in ckeys: raise ValueError(f"Duplicate criterion key in task {tkey}")
                    ckeys.add(criterion_key); required=criterion.get("required",True)
                    if not isinstance(required,bool): raise ValueError("Criterion required flag must be boolean")
                    clean_criteria.append({"key":criterion_key,"description":criterion_description,"required":required})
                if not any(item["required"] for item in clean_criteria): raise ValueError(f"Task {tkey} must have at least one required acceptance criterion")
                description=task.get("description", "")
                if not isinstance(description, str): raise ValueError(f"Task {tkey} description must be a string")
                assignee=task.get("assigned_participant_id")
                if assignee is not None and (not isinstance(assignee, str) or not assignee.strip()): raise ValueError(f"Task {tkey} has an invalid assignee")
                if assignee is not None:
                    self._enabled_participant(assignee,project_id)
                    role = self.roles.get_role(assignee)
                    if role is None or "task.execute_in_scope" not in role.capabilities:
                        raise ValueError(f"Task {tkey} must be assigned to a participant allowed to execute engineering tasks")
                clean_tasks.append({"key":tkey,"title":title,"description":description.strip(),"assigned_participant_id":assignee,"acceptance_criteria":clean_criteria})
            inputs=stage.get("required_inputs",[]); allowed=stage.get("allowed_next_stage_keys",[]); approval=stage.get("requires_human_approval",False)
            if not isinstance(inputs,list) or any(not isinstance(v,str) or not v.strip() for v in inputs): raise ValueError(f"Stage {key} has invalid required inputs")
            inputs=[v.strip() for v in inputs]
            if len(inputs)!=len(set(inputs)): raise ValueError(f"Stage {key} has duplicate required inputs")
            if not isinstance(allowed,list) or any(not isinstance(v,str) or not v.strip() for v in allowed) or len(allowed)>1: raise ValueError(f"Stage {key} must declare zero or one allowed next stage")
            allowed=[v.strip() for v in allowed]
            if not isinstance(approval,bool): raise ValueError(f"Stage {key} approval flag must be boolean")
            normalized.append({"key":key,"name":name,"objective":objective,"required_inputs":inputs,"allowed_next_stage_keys":allowed,"requires_human_approval":approval,"tasks":clean_tasks})
        for index,stage in enumerate(normalized):
            expected = normalized[index+1]["key"] if index+1<len(normalized) else None
            if stage["allowed_next_stage_keys"] and stage["allowed_next_stage_keys"] != [expected]: raise ValueError(f"Stage {stage['key']} may only allow its immediate next stage")
        return normalized

    def _event(self, project_id, run_id, event_type, reason, payload, *,
               actor_type="system", actor_id=None, outcome="SUCCESS"):
        self.connection.execute(
            """INSERT INTO events(
                id,project_id,run_id,event_type,actor_type,actor_id,target_type,target_id,
                outcome,reason,payload_json,created_at
            ) VALUES(?,?,?,?,?,?,'workflow',?,?,?,?,?)""",
            (str(uuid4()), project_id, run_id, event_type, actor_type, actor_id,
             run_id, outcome, reason, json.dumps(payload, ensure_ascii=False, sort_keys=True), self._now()),
        )

    @staticmethod
    def _now():
        from datetime import datetime,timezone
        return datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00","Z")
