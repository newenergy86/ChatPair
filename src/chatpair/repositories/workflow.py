"""Persistence operations for configurable project workflows."""
from datetime import datetime, timezone
import json
import sqlite3
from uuid import uuid4
from chatpair.models.workflow import AcceptanceCriterion, TaskEvidence, WorkflowStage, WorkflowTask

def _now(): return datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")
def _stage(row):
    if row is None: return None
    v=dict(row); v["required_inputs"]=json.loads(v.pop("required_inputs_json")); v["allowed_next_stage_keys"]=json.loads(v.pop("allowed_next_stage_keys_json")); v["requires_human_approval"]=bool(v["requires_human_approval"]); return WorkflowStage(**v)
def _task(row): return WorkflowTask(**dict(row)) if row is not None else None
def _criterion(row):
    if row is None: return None
    v=dict(row); v["is_required"]=bool(v["is_required"]); return AcceptanceCriterion(**v)
def _evidence(row): return TaskEvidence(**dict(row)) if row is not None else None

class WorkflowRepository:
    def __init__(self, connection: sqlite3.Connection): self.connection=connection
    def create_stage(self, *, project_id, run_id, stage_key, name, objective, sequence, required_inputs, allowed_next_stage_keys, requires_human_approval):
        sid,now=str(uuid4()),_now()
        self.connection.execute("""INSERT INTO workflow_stages(id,project_id,run_id,stage_key,name,objective,sequence,required_inputs_json,allowed_next_stage_keys_json,requires_human_approval,status,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,'PENDING',?,?)""",(sid,project_id,run_id,stage_key,name,objective,sequence,json.dumps(required_inputs,ensure_ascii=False,sort_keys=True),json.dumps(allowed_next_stage_keys),int(requires_human_approval),now,now))
        return self.get_stage(sid)
    def create_task(self, *, project_id, run_id, stage_id, task_key, title, description, assigned_participant_id, sequence_criteria):
        tid,now=str(uuid4()),_now()
        self.connection.execute("""INSERT INTO workflow_tasks(id,project_id,run_id,stage_id,task_key,title,description,assigned_participant_id,status,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,'PENDING',?,?)""",(tid,project_id,run_id,stage_id,task_key,title,description,assigned_participant_id,now,now))
        for i,c in enumerate(sequence_criteria,1): self.connection.execute("INSERT INTO task_acceptance_criteria(id,project_id,run_id,task_id,criterion_key,description,is_required,sequence,created_at) VALUES(?,?,?,?,?,?,?,?,?)",(str(uuid4()),project_id,run_id,tid,c["key"],c["description"],int(c["required"]),i,now))
        return self.get_task(tid)
    def get_stage(self,sid): return _stage(self.connection.execute("SELECT * FROM workflow_stages WHERE id=?",(sid,)).fetchone())
    def get_task(self,tid): return _task(self.connection.execute("SELECT * FROM workflow_tasks WHERE id=?",(tid,)).fetchone())
    def get_criterion(self,cid): return _criterion(self.connection.execute("SELECT * FROM task_acceptance_criteria WHERE id=?",(cid,)).fetchone())
    def get_evidence(self,eid): return _evidence(self.connection.execute("SELECT * FROM task_evidence WHERE id=?",(eid,)).fetchone())
    def list_stages(self,rid): return [_stage(r) for r in self.connection.execute("SELECT * FROM workflow_stages WHERE run_id=? ORDER BY sequence",(rid,)).fetchall()]
    def list_tasks(self,sid): return [_task(r) for r in self.connection.execute("SELECT * FROM workflow_tasks WHERE stage_id=? ORDER BY created_at,id",(sid,)).fetchall()]
    def list_criteria(self,tid): return [_criterion(r) for r in self.connection.execute("SELECT * FROM task_acceptance_criteria WHERE task_id=? ORDER BY sequence",(tid,)).fetchall()]
    def list_evidence(self,tid): return [_evidence(r) for r in self.connection.execute("SELECT * FROM task_evidence WHERE task_id=? ORDER BY created_at,id",(tid,)).fetchall()]
    def submit_evidence(self, *, project_id, run_id, task_id, criterion_id, submitted_by, evidence_type, content):
        eid,now=str(uuid4()),_now()
        self.connection.execute("INSERT INTO task_evidence(id,project_id,run_id,task_id,criterion_id,submitted_by,evidence_type,content,status,created_at) VALUES(?,?,?,?,?,?,?,?,'SUBMITTED',?)",(eid,project_id,run_id,task_id,criterion_id,submitted_by,evidence_type,content,now))
        return self.get_evidence(eid)
    def verify_evidence(self,eid,*,accepted,verified_by,note):
        now=_now(); status="VERIFIED" if accepted else "REJECTED"
        cur=self.connection.execute("UPDATE task_evidence SET status=?,verified_by=?,verified_at=?,verification_note=? WHERE id=? AND status='SUBMITTED'",(status,verified_by,now,note,eid))
        if cur.rowcount!=1: raise ValueError("Evidence is missing or already reviewed")
        return self.get_evidence(eid)
