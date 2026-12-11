"""Authenticated loopback control API and minimal browser UI."""
from contextlib import asynccontextmanager, closing
import ipaddress
from dataclasses import asdict, is_dataclass
import hmac
import json
import logging
from typing import Any

from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel, ConfigDict, Field, field_validator

from chatpair.config import Settings
from chatpair.db.connection import open_database
from chatpair.db.migrations import apply_migrations
from chatpair.logging_config import configure_logging
from chatpair.repositories.projects import ProjectRepository
from chatpair.repositories.participants import ParticipantRepository
from chatpair.repositories.permissions import PermissionGrantRepository
from chatpair.repositories.runs import RunRepository
from chatpair.repositories.messages import MessageRepository
from chatpair.repositories.workflow import WorkflowRepository
from chatpair.repositories.decisions import HumanDecisionRepository
from chatpair.services.state import StateManager
from chatpair.services.decisions import HumanDecisionQueue
from chatpair.services.workflow import WorkflowEngine
from chatpair.services.memory import ProjectMemoryService
from chatpair.services.history import HistoryManager
from chatpair.services.audit import AuditLog
from chatpair.services.permissions import PermissionManager
from chatpair.models.roles import DELEGATABLE_SENSITIVE_ACTIONS
from chatpair.models.message import MessageType
from chatpair.service import prepare_project_adapters
from chatpair.router import MessageRouter
from chatpair.services.response_scheduler import ResponsePollingScheduler

logger=logging.getLogger(__name__)

class ProjectCreate(BaseModel):
    name: str=Field(min_length=1,max_length=200)
    description: str=Field(default="",max_length=4000)

class ParticipantCreate(BaseModel):
    participant_key: str=Field(min_length=1,max_length=100)
    display_name: str=Field(min_length=1,max_length=200)
    role_key: str=Field(min_length=1,max_length=50)
    instructions: str=Field(default="",max_length=10000)
    enabled: bool=True

class ParticipantInstructionsUpdate(BaseModel):
    model_config=ConfigDict(extra="forbid")
    instructions: str=Field(max_length=10000)

class PermissionGrantCreate(BaseModel):
    model_config=ConfigDict(extra="forbid")
    action_key: str=Field(min_length=1,max_length=100)
    scope_key: str=Field(min_length=1,max_length=200)

    @field_validator("action_key", "scope_key")
    @classmethod
    def reject_blank_values(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Value must not be blank")
        return value.strip()

class RunCreate(BaseModel):
    max_handoffs: int=Field(default=20,ge=1,le=10000)
    response_timeout_seconds: int=Field(default=300,ge=1,le=86400)
    max_duration_seconds: int=Field(default=3600,ge=1,le=604800)

class RunTransition(BaseModel):
    status: str
    reason: str=Field(min_length=1,max_length=2000)

class ReasonRequest(BaseModel):
    reason: str=Field(min_length=1,max_length=2000)

class WorkflowConfigure(BaseModel):
    stages: list[dict[str,Any]]=Field(min_length=1,max_length=50)

class StageInput(BaseModel):
    input_key: str=Field(min_length=1,max_length=100)
    content: str=Field(min_length=1,max_length=20000)
    supplied_by: str

class TaskStart(BaseModel):
    actor_id: str

class EvidenceSubmit(BaseModel):
    criterion_id: str
    submitted_by: str
    evidence_type: str
    content: str=Field(min_length=1,max_length=50000)

class EvidenceReview(BaseModel):
    accepted: bool
    note: str=Field(min_length=1,max_length=2000)

class DecisionResolve(BaseModel):
    approved: bool
    note: str|None=Field(default=None,max_length=2000)

class MemoryPropose(BaseModel):
    model_config=ConfigDict(extra="forbid")
    memory_key: str=Field(min_length=1,max_length=200)
    category: str=Field(min_length=1,max_length=100)
    content: dict[str,Any]
    source_type: str=Field(default="manual")
    source_id: str|None=None
    supersedes_entry_id: str|None=None

class MemorySourceLink(BaseModel):
    source_type: str
    source_id: str|None=None

class MemoryReject(BaseModel):
    reason: str=Field(min_length=1,max_length=2000)

class MessageCreate(BaseModel):
    run_id: str
    conversation_id: str=Field(min_length=1,max_length=200)
    sender_id: str
    recipient_id: str
    message_type: MessageType
    content: str=Field(min_length=1,max_length=100000)
    correlation_id: str=Field(min_length=1,max_length=200)
    idempotency_key: str=Field(min_length=1,max_length=200)
    metadata: dict[str,Any]=Field(default_factory=dict)


def _data(value):
    if is_dataclass(value): return asdict(value)
    if isinstance(value,list): return [_data(item) for item in value]
    if isinstance(value,tuple): return [_data(item) for item in value]
    if isinstance(value,dict): return {k:_data(v) for k,v in value.items()}
    if hasattr(value,"value") and isinstance(value.value,str): return value.value
    return value


def create_app(settings: Settings|None=None)->FastAPI:
    cfg=settings or Settings.from_env()
    configure_logging(cfg.log_level)

    @asynccontextmanager
    async def lifespan(_:FastAPI):
        apply_startup()
        scheduler = ResponsePollingScheduler(poll_all_projects, interval_seconds=1.0)
        app.state.response_scheduler = scheduler
        await scheduler.start()
        logger.info("ChatPair local control API initialized")
        try:
            yield
        finally:
            await scheduler.stop()
            logger.info("ChatPair response polling scheduler stopped")

    def apply_startup():
        with closing(open_database(cfg.database_path)) as connection:
            apply_migrations(connection)
            recovery = StateManager(connection).recover()
            logger.info(
                "Startup recovery completed: paused_runs=%d unknown_messages=%d",
                len(recovery["paused_runs"]),
                len(recovery["unknown_messages"]),
            )

    app=FastAPI(title="ChatPair Local Control",version="0.2.0",lifespan=lifespan)
    app.state.project_routers = {}
    app.state.poll_project_cursor = 0

    def project_router(project_id: str) -> MessageRouter:
        router = app.state.project_routers.get(project_id)
        if router is None:
            registry = prepare_project_adapters(
                cfg.database_path, project_id, migrations_managed=True
            )
            # Application lifespan applies migrations before any runtime polling.
            router = MessageRouter(cfg.database_path, registry, migrations_managed=True)
            app.state.project_routers[project_id] = router
        return router

    def poll_all_projects() -> None:
        """Poll at most 100 due waits per tick, rotating fairly across projects."""
        with closing(open_database(cfg.database_path)) as connection:
            project_ids = [
                row["id"] for row in connection.execute(
                    "SELECT id FROM projects ORDER BY created_at, id"
                ).fetchall()
            ]
        if not project_ids:
            app.state.poll_project_cursor = 0
            return

        # Rotate the first project on each tick. Each round gives projects an
        # equal batch quota; unused capacity is redistributed in later rounds
        # when a project has fewer due waits or fails.
        start = app.state.poll_project_cursor % len(project_ids)
        ordered_ids = project_ids[start:] + project_ids[:start]
        processed = 0
        while processed < 100:
            progress = False
            for index, project_id in enumerate(ordered_ids):
                if processed >= 100:
                    break
                projects_left = len(ordered_ids) - index
                quota = max(1, (100 - processed + projects_left - 1) // projects_left)
                try:
                    results = project_router(project_id).poll_due_responses(limit=quota)
                    if results:
                        processed += len(results)
                        progress = True
                except Exception:
                    logger.exception(
                        "Response polling failed for project %s; continuing with next project",
                        project_id,
                    )
            if not progress:
                break

        app.state.poll_project_cursor = (start + 1) % len(project_ids)

    app.state.poll_all_projects = poll_all_projects

    @app.middleware("http")
    async def enforce_loopback(request, call_next):
        host=request.client.host if request.client else ""
        try: is_loopback=ipaddress.ip_address(host).is_loopback
        except ValueError: is_loopback=False
        if not is_loopback:
            return JSONResponse({"detail":"ChatPair control API accepts loopback connections only"},status_code=403)
        return await call_next(request)

    def connection():
        db=open_database(cfg.database_path)
        try:
            apply_migrations(db)
            yield db
        finally: db.close()

    def require_owner(authorization: str|None=Header(default=None))->str:
        if not cfg.api_token or len(cfg.api_token)<32:
            raise HTTPException(status_code=503,detail="CHATPAIR_API_TOKEN must be configured with at least 32 characters")
        scheme,_,token=(authorization or "").partition(" ")
        if scheme.lower()!="bearer" or not token or not hmac.compare_digest(token,cfg.api_token):
            raise HTTPException(status_code=401,detail="Valid bearer token required",headers={"WWW-Authenticate":"Bearer"})
        return "human_owner"

    def not_found_if_none(value,message):
        if value is None: raise HTTPException(status_code=404,detail=message)
        return value

    def run_in_project(db,project_id,run_id):
        row=db.execute("SELECT * FROM runs WHERE id=? AND project_id=?",(run_id,project_id)).fetchone()
        if row is None: raise HTTPException(status_code=404,detail="Run not found in project")
        return dict(row)

    def project_exists(db,project_id):
        return not_found_if_none(ProjectRepository(db).get(project_id),"Project not found")

    def handle_value_error(exc):
        message=str(exc)
        status=404 if any(x in message.lower() for x in ("not found","does not belong")) else 409 if any(x in message.lower() for x in ("already","invalid run transition","cannot ","only ","changed state","no longer")) else 422
        raise HTTPException(status_code=status,detail=message) from exc

    @app.get("/health")
    def health(): return {"status":"ok"}

    @app.get("/",response_class=HTMLResponse)
    def ui(): return HTMLResponse(UI_HTML)

    @app.get("/api/projects")
    def list_projects(owner:str=Depends(require_owner),db=Depends(connection)):
        rows=db.execute("SELECT * FROM projects ORDER BY created_at,id").fetchall()
        return [_data(dict(r)) for r in rows]

    @app.post("/api/projects",status_code=201)
    def create_project(payload:ProjectCreate,owner:str=Depends(require_owner),db=Depends(connection)):
        try: return _data(ProjectRepository(db).create(payload.name,payload.description))
        except ValueError as exc: handle_value_error(exc)

    @app.get("/api/projects/{project_id}")
    def get_project(project_id:str,owner:str=Depends(require_owner),db=Depends(connection)):
        return _data(project_exists(db,project_id))

    @app.get("/api/projects/{project_id}/participants")
    def list_participants(project_id:str,owner:str=Depends(require_owner),db=Depends(connection)):
        project_exists(db,project_id); return _data(ParticipantRepository(db).list_for_project(project_id))

    @app.get("/api/permissions/catalog")
    def permission_catalog(owner:str=Depends(require_owner)):
        return [{"action_key": key} for key in sorted(DELEGATABLE_SENSITIVE_ACTIONS)]

    @app.get("/api/projects/{project_id}/participants/{participant_id}/permissions")
    def list_participant_permissions(project_id:str,participant_id:str,owner:str=Depends(require_owner),db=Depends(connection)):
        project_exists(db,project_id)
        participant=ParticipantRepository(db).get(participant_id)
        if participant is None or participant.project_id != project_id:
            raise HTTPException(status_code=404,detail="Participant not found in project")
        grants=PermissionGrantRepository(db).list_for_participant(project_id,participant_id)
        return [_data(grant) for grant in grants if grant.revoked_at is None]

    @app.post("/api/projects/{project_id}/participants/{participant_id}/permissions",status_code=201)
    def grant_participant_permission(project_id:str,participant_id:str,payload:PermissionGrantCreate,owner:str=Depends(require_owner),db=Depends(connection)):
        project_exists(db,project_id)
        participant=ParticipantRepository(db).get(participant_id)
        if participant is None or participant.project_id != project_id:
            raise HTTPException(status_code=404,detail="Participant not found in project")
        try:
            grant=PermissionManager(db).grant_permission(project_id=project_id,participant_id=participant_id,
                action_key=payload.action_key,scope_key=payload.scope_key,granted_by_role=owner)
            return _data(grant)
        except ValueError as exc:
            raise HTTPException(status_code=422,detail=str(exc)) from exc

    @app.delete("/api/projects/{project_id}/permissions/{grant_id}")
    def revoke_project_permission(project_id:str,grant_id:str,owner:str=Depends(require_owner),db=Depends(connection)):
        project_exists(db,project_id)
        grant=PermissionGrantRepository(db).get(grant_id)
        if grant is None or grant.project_id != project_id:
            raise HTTPException(status_code=404,detail="Permission grant not found in project")
        if not PermissionManager(db).revoke_permission(grant_id=grant_id,revoked_by_role=owner):
            raise HTTPException(status_code=404,detail="Active permission grant not found")
        return {"revoked":True,"grant_id":grant_id}

    @app.put("/api/projects/{project_id}/participants/{participant_id}/instructions")
    def update_participant_instructions(project_id:str,participant_id:str,payload:ParticipantInstructionsUpdate,owner:str=Depends(require_owner),db=Depends(connection)):
        project_exists(db,project_id)
        try:
            participant = ParticipantRepository(db).update_instructions(project_id,participant_id,payload.instructions)
            AuditLog(db).record(project_id,"PARTICIPANT_INSTRUCTIONS_UPDATED",actor_type="human_owner",actor_id=owner,target_type="participant",target_id=participant_id,outcome="updated",reason="Owner updated participant role instructions")
            app.state.project_routers.pop(project_id, None)
            return _data(participant)
        except ValueError as exc: handle_value_error(exc)

    @app.post("/api/projects/{project_id}/participants",status_code=201)
    def create_participant(project_id:str,payload:ParticipantCreate,owner:str=Depends(require_owner),db=Depends(connection)):
        project_exists(db,project_id)
        try:
            participant = ParticipantRepository(db).create(project_id,payload.participant_key,payload.display_name,payload.role_key,payload.instructions,"mock",payload.enabled)
            app.state.project_routers.pop(project_id, None)
            return _data(participant)
        except ValueError as exc: handle_value_error(exc)
        except Exception as exc:
            import sqlite3
            if isinstance(exc,sqlite3.IntegrityError): handle_value_error(exc)
            raise

    @app.get("/api/projects/{project_id}/runs")
    def list_runs(project_id:str,owner:str=Depends(require_owner),db=Depends(connection)):
        project_exists(db,project_id); return _data(RunRepository(db).list_for_project(project_id))

    @app.post("/api/projects/{project_id}/runs",status_code=201)
    def create_run(project_id:str,payload:RunCreate,owner:str=Depends(require_owner),db=Depends(connection)):
        project_exists(db,project_id)
        try: return _data(RunRepository(db).create(project_id,payload.max_handoffs,payload.response_timeout_seconds,payload.max_duration_seconds))
        except ValueError as exc: handle_value_error(exc)

    @app.get("/api/projects/{project_id}/runs/{run_id}")
    def get_run(project_id:str,run_id:str,owner:str=Depends(require_owner),db=Depends(connection)):
        return run_in_project(db,project_id,run_id)

    @app.post("/api/projects/{project_id}/runs/{run_id}/transition")
    def transition_run(project_id:str,run_id:str,payload:RunTransition,owner:str=Depends(require_owner),db=Depends(connection)):
        run_in_project(db,project_id,run_id)
        target=payload.status; reason=payload.reason
        if target not in {"INITIALIZING","RUNNING","PAUSED","STOPPED","FAILED"}:
            raise HTTPException(status_code=422,detail="Unsupported owner transition")
        if not isinstance(reason,str) or not reason.strip(): raise HTTPException(status_code=422,detail="A reason is required")
        try: return StateManager(db).transition(run_id,target,reason=reason,actor_type="human_owner",actor_id=owner)
        except ValueError as exc: handle_value_error(exc)

    @app.get("/api/projects/{project_id}/runs/{run_id}/workflow")
    def get_workflow(project_id:str,run_id:str,owner:str=Depends(require_owner),db=Depends(connection)):
        run_in_project(db,project_id,run_id); repo=WorkflowRepository(db)
        stages=repo.list_stages(run_id)
        return [{"stage":_data(stage),"tasks":[{"task":_data(task),"criteria":_data(repo.list_criteria(task.id)),"evidence":_data(repo.list_evidence(task.id))} for task in repo.list_tasks(stage.id)]} for stage in stages]

    @app.put("/api/projects/{project_id}/runs/{run_id}/workflow")
    def configure_workflow(project_id:str,run_id:str,payload:WorkflowConfigure,owner:str=Depends(require_owner),db=Depends(connection)):
        run_in_project(db,project_id,run_id)
        try: return _data(WorkflowEngine(db).configure(project_id=project_id,run_id=run_id,stages=payload.stages))
        except (ValueError,PermissionError) as exc: handle_value_error(exc)

    @app.post("/api/projects/{project_id}/runs/{run_id}/workflow/start")
    def start_workflow(project_id:str,run_id:str,owner:str=Depends(require_owner),db=Depends(connection)):
        run_in_project(db,project_id,run_id)
        try: return _data(WorkflowEngine(db).start(run_id=run_id))
        except ValueError as exc: handle_value_error(exc)

    @app.post("/api/projects/{project_id}/workflow/stages/{stage_id}/inputs")
    def supply_input(project_id:str,stage_id:str,payload:StageInput,owner:str=Depends(require_owner),db=Depends(connection)):
        stage=not_found_if_none(WorkflowRepository(db).get_stage(stage_id),"Stage not found")
        if stage.project_id!=project_id: raise HTTPException(status_code=404,detail="Stage not found in project")
        try: return _data(WorkflowEngine(db).supply_stage_input(stage_id=stage_id,input_key=payload.input_key,content=payload.content,supplied_by=payload.supplied_by))
        except (ValueError,PermissionError) as exc: handle_value_error(exc)

    @app.post("/api/projects/{project_id}/workflow/tasks/{task_id}/start")
    def start_task(project_id:str,task_id:str,payload:TaskStart,owner:str=Depends(require_owner),db=Depends(connection)):
        task=not_found_if_none(WorkflowRepository(db).get_task(task_id),"Task not found")
        if task.project_id!=project_id: raise HTTPException(status_code=404,detail="Task not found in project")
        try: return _data(WorkflowEngine(db).start_task(task_id=task_id,actor_id=payload.actor_id))
        except (ValueError,PermissionError) as exc: handle_value_error(exc)

    @app.post("/api/projects/{project_id}/workflow/tasks/{task_id}/evidence",status_code=201)
    def submit_evidence(project_id:str,task_id:str,payload:EvidenceSubmit,owner:str=Depends(require_owner),db=Depends(connection)):
        task=not_found_if_none(WorkflowRepository(db).get_task(task_id),"Task not found")
        if task.project_id!=project_id: raise HTTPException(status_code=404,detail="Task not found in project")
        try: return _data(WorkflowEngine(db).submit_evidence(task_id=task_id,criterion_id=payload.criterion_id,submitted_by=payload.submitted_by,evidence_type=payload.evidence_type,content=payload.content))
        except (ValueError,PermissionError) as exc: handle_value_error(exc)

    @app.post("/api/projects/{project_id}/workflow/evidence/{evidence_id}/review")
    def review_evidence(project_id:str,evidence_id:str,payload:EvidenceReview,owner:str=Depends(require_owner),db=Depends(connection)):
        evidence=not_found_if_none(WorkflowRepository(db).get_evidence(evidence_id),"Evidence not found")
        if evidence.project_id!=project_id: raise HTTPException(status_code=404,detail="Evidence not found in project")
        try: return _data(WorkflowEngine(db).verify_evidence(evidence_id=evidence_id,accepted=payload.accepted,verified_by_role=owner,note=payload.note))
        except (ValueError,PermissionError) as exc: handle_value_error(exc)

    @app.post("/api/projects/{project_id}/workflow/stages/{stage_id}/request-approval")
    def request_stage_approval(project_id:str,stage_id:str,payload:dict[str,str],owner:str=Depends(require_owner),db=Depends(connection)):
        stage=not_found_if_none(WorkflowRepository(db).get_stage(stage_id),"Stage not found")
        if stage.project_id!=project_id: raise HTTPException(status_code=404,detail="Stage not found in project")
        try: return _data(WorkflowEngine(db).request_stage_approval(stage_id=stage_id,requester_id=payload.get("requester_id","")))
        except (ValueError,PermissionError) as exc: handle_value_error(exc)

    @app.post("/api/projects/{project_id}/workflow/tasks/{task_id}/rework")
    def return_task_for_rework(project_id:str,task_id:str,payload:ReasonRequest,owner:str=Depends(require_owner),db=Depends(connection)):
        task=not_found_if_none(WorkflowRepository(db).get_task(task_id),"Task not found")
        if task.project_id!=project_id: raise HTTPException(status_code=404,detail="Task not found in project")
        try: return _data(WorkflowEngine(db).return_task_for_rework(task_id=task_id,requested_by_role=owner,reason=payload.reason))
        except (ValueError,PermissionError) as exc: handle_value_error(exc)

    @app.post("/api/projects/{project_id}/workflow/stages/{stage_id}/advance")
    def advance_stage(project_id:str,stage_id:str,owner:str=Depends(require_owner),db=Depends(connection)):
        stage=not_found_if_none(WorkflowRepository(db).get_stage(stage_id),"Stage not found")
        if stage.project_id!=project_id: raise HTTPException(status_code=404,detail="Stage not found in project")
        try: return _data(WorkflowEngine(db).advance_stage(stage_id=stage_id))
        except ValueError as exc: handle_value_error(exc)

    @app.get("/api/projects/{project_id}/decisions")
    def list_decisions(project_id:str,pending:bool=True,limit:int=Query(default=100,ge=1,le=500),owner:str=Depends(require_owner),db=Depends(connection)):
        project_exists(db,project_id); repo=HumanDecisionRepository(db)
        if pending: return _data(repo.list_pending(project_id,limit))
        rows=db.execute("SELECT * FROM human_decision_requests WHERE project_id=? ORDER BY created_at,id LIMIT ?",(project_id,limit)).fetchall()
        return [dict(row) for row in rows]

    @app.post("/api/projects/{project_id}/decisions/{request_id}/resolve")
    def resolve_decision(project_id:str,request_id:str,payload:DecisionResolve,owner:str=Depends(require_owner),db=Depends(connection)):
        request=not_found_if_none(HumanDecisionRepository(db).get(request_id),"Decision request not found")
        if request.project_id!=project_id: raise HTTPException(status_code=404,detail="Decision request not found in project")
        try:
            if request.action_key=="workflow.stage.complete":
                stage_id=request.context.get("stage_id")
                stage=WorkflowRepository(db).get_stage(stage_id) if stage_id else None
                if stage is None or stage.project_id!=project_id:
                    raise HTTPException(status_code=409,detail="Workflow stage approval reference is invalid")
                return _data(WorkflowEngine(db).resolve_stage_approval(stage_id=stage.id,approved=payload.approved,resolved_by_role=owner,note=payload.note))
            return _data(HumanDecisionQueue(db).resolve(request_id=request_id,approved=payload.approved,resolved_by_role=owner,note=payload.note))
        except HTTPException: raise
        except (ValueError,PermissionError) as exc: handle_value_error(exc)

    @app.get("/api/projects/{project_id}/memory")
    def list_memory(project_id:str,status:str|None=None,category:str|None=None,limit:int=Query(default=100,ge=1,le=500),owner:str=Depends(require_owner),db=Depends(connection)):
        project_exists(db,project_id)
        if status is not None and status not in {"PROPOSED","APPROVED","SUPERSEDED","REJECTED"}: raise HTTPException(status_code=422,detail="Invalid memory status")
        return _data(ProjectMemoryService(db).list_entries(project_id,status=status,category=category,limit=limit))

    @app.post("/api/projects/{project_id}/memory",status_code=201)
    def propose_memory(project_id:str,payload:MemoryPropose,owner:str=Depends(require_owner),db=Depends(connection)):
        project_exists(db,project_id)
        try: return _data(ProjectMemoryService(db).propose(project_id=project_id,memory_key=payload.memory_key,category=payload.category,content=payload.content,source_type=payload.source_type,source_id=payload.source_id,created_by_type="human_owner",created_by_id=owner,supersedes_entry_id=payload.supersedes_entry_id))
        except (ValueError,PermissionError) as exc: handle_value_error(exc)

    @app.post("/api/projects/{project_id}/memory/{entry_id}/sources",status_code=201)
    def link_memory_source(project_id:str,entry_id:str,payload:MemorySourceLink,owner:str=Depends(require_owner),db=Depends(connection)):
        entry=ProjectMemoryService(db).repo.get(entry_id)
        if entry is None or entry.project_id!=project_id: raise HTTPException(status_code=404,detail="Memory entry not found")
        try: return {"link_id":ProjectMemoryService(db).link_source(entry_id=entry_id,source_type=payload.source_type,source_id=payload.source_id)}
        except ValueError as exc: handle_value_error(exc)

    @app.post("/api/projects/{project_id}/memory/{entry_id}/approve")
    def approve_memory(project_id:str,entry_id:str,owner:str=Depends(require_owner),db=Depends(connection)):
        entry=ProjectMemoryService(db).repo.get(entry_id)
        if entry is None or entry.project_id!=project_id: raise HTTPException(status_code=404,detail="Memory entry not found")
        try: return _data(ProjectMemoryService(db).approve(entry_id=entry_id,approved_by_role=owner))
        except (ValueError,PermissionError) as exc: handle_value_error(exc)

    @app.post("/api/projects/{project_id}/memory/{entry_id}/reject")
    def reject_memory(project_id:str,entry_id:str,payload:MemoryReject,owner:str=Depends(require_owner),db=Depends(connection)):
        entry=ProjectMemoryService(db).repo.get(entry_id)
        if entry is None or entry.project_id!=project_id: raise HTTPException(status_code=404,detail="Memory entry not found")
        try: return _data(ProjectMemoryService(db).reject(entry_id=entry_id,rejected_by_role=owner,reason=payload.reason))
        except (ValueError,PermissionError) as exc: handle_value_error(exc)

    @app.get("/api/projects/{project_id}/runs/{run_id}/transcript")
    def transcript(project_id:str,run_id:str,limit:int=Query(default=100,ge=1,le=500),cursor_created_at:str|None=None,cursor_id:str|None=None,owner:str=Depends(require_owner),db=Depends(connection)):
        run_in_project(db,project_id,run_id)
        if (cursor_created_at is None)!=(cursor_id is None): raise HTTPException(status_code=422,detail="Both cursor fields are required")
        page=HistoryManager(db).transcript(project_id,run_id,cursor=(cursor_created_at,cursor_id) if cursor_id else None,limit=limit)
        return {"items":_data(page.items),"next_cursor":page.next_cursor}

    @app.get("/api/projects/{project_id}/activity")
    def activity(project_id:str,run_id:str|None=None,limit:int=Query(default=100,ge=1,le=500),cursor_created_at:str|None=None,cursor_id:str|None=None,owner:str=Depends(require_owner),db=Depends(connection)):
        project_exists(db,project_id)
        if (cursor_created_at is None)!=(cursor_id is None): raise HTTPException(status_code=422,detail="Both cursor fields are required")
        page=HistoryManager(db).activity(project_id,run_id=run_id,cursor=(cursor_created_at,cursor_id) if cursor_id else None,limit=limit)
        return {"items":_data(page.items),"next_cursor":page.next_cursor}

    @app.get("/api/projects/{project_id}/audit")
    def audit(project_id:str,run_id:str|None=None,event_type:str|None=None,actor_id:str|None=None,correlation_id:str|None=None,limit:int=Query(default=100,ge=1,le=500),cursor_created_at:str|None=None,cursor_id:str|None=None,owner:str=Depends(require_owner),db=Depends(connection)):
        project_exists(db,project_id)
        if (cursor_created_at is None)!=(cursor_id is None): raise HTTPException(status_code=422,detail="Both cursor fields are required")
        page=AuditLog(db).list_events(project_id,run_id=run_id,event_type=event_type,actor_id=actor_id,correlation_id=correlation_id,limit=limit,cursor=(cursor_created_at,cursor_id) if cursor_id else None)
        return {"items":_data(page.events),"next_cursor":page.next_cursor}

    @app.post("/api/projects/{project_id}/runs/{run_id}/dispatch-next")
    def dispatch_next(project_id:str,run_id:str,owner:str=Depends(require_owner),db=Depends(connection)):
        run=run_in_project(db,project_id,run_id)
        if run["status"]!="RUNNING": raise HTTPException(status_code=409,detail="Run must be RUNNING before dispatch")
        try:
            result=project_router(project_id).dispatch_next(project_id=project_id,run_id=run_id)
            return _data(result) if result is not None else {"status":"empty","message":"No queued messages for this run"}
        except (ValueError,PermissionError) as exc: handle_value_error(exc)

    @app.get("/api/projects/{project_id}/runs/{run_id}/messages")
    def messages(project_id:str,run_id:str,owner:str=Depends(require_owner),db=Depends(connection)):
        run_in_project(db,project_id,run_id); return _data(MessageRepository(db).list_for_run(project_id,run_id))

    @app.post("/api/projects/{project_id}/messages",status_code=201)
    def enqueue_message(project_id:str,payload:MessageCreate,owner:str=Depends(require_owner),db=Depends(connection)):
        run_in_project(db,project_id,payload.run_id)
        try:
            message=MessageRouter(cfg.database_path).enqueue(project_id=project_id,run_id=payload.run_id,conversation_id=payload.conversation_id,
                sender_id=payload.sender_id,recipient_id=payload.recipient_id,message_type=payload.message_type,content=payload.content,
                correlation_id=payload.correlation_id,idempotency_key=payload.idempotency_key,metadata=payload.metadata)
            return _data(message)
        except (ValueError,PermissionError) as exc: handle_value_error(exc)

    return app


UI_HTML="""<!doctype html>
<html lang='ru'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>ChatPair Control</title>
<style>
:root{color-scheme:light dark;font:15px system-ui}body{max-width:1100px;margin:32px auto;padding:0 18px}header,.bar{display:flex;gap:12px;align-items:center;flex-wrap:wrap}input,button,select{font:inherit;padding:9px;border-radius:7px;border:1px solid #888}button{cursor:pointer}button:disabled{opacity:.5}section{border:1px solid #8886;border-radius:10px;padding:16px;margin:16px 0}pre{white-space:pre-wrap;overflow-wrap:anywhere;max-height:360px;overflow:auto}#status{margin-left:auto}.muted{opacity:.7}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:12px}</style></head>
<body><header><h1>ChatPair Control</h1><span id='status' class='muted'>Не подключено</span></header>
<section><h2>Подключение</h2><div class='bar'><input id='token' type='password' autocomplete='off' placeholder='API bearer token' style='min-width:320px'><button onclick='connect()'>Подключиться</button><button onclick='disconnect()'>Отключиться</button></div><p class='muted'>Токен хранится только в памяти этой вкладки и не сохраняется в localStorage.</p></section>
<div class='grid'><section><h2>Проекты</h2><div class='bar'><input id='projectName' placeholder='Название проекта'><button onclick='createProject()'>Создать</button></div><select id='projects' onchange='loadProject()' style='width:100%;margin-top:10px'><option value=''>Выберите проект</option></select><pre id='projectInfo'></pre></section>
<section><h2>Участники</h2><div class='bar'><input id='participantKey' placeholder='Ключ'><input id='participantName' placeholder='Имя'></div><div class='bar'><select id='participantRole'><option value='engineer'>Инженер</option><option value='customer'>Заказчик</option></select></div><textarea id='participantInstructions' rows='4' maxlength='10000' style='width:100%' placeholder='Инструкции роли (до 10000 символов)'></textarea><div class='bar'><button onclick='createParticipant()'>Добавить участника</button></div><div id='participants'></div></section>
<section><h2>Запуски</h2><div class='bar'><button onclick='createRun()'>Создать запуск</button><button onclick='loadRuns()'>Обновить</button></div><select id='runs' onchange='loadRun()' style='width:100%;margin-top:10px'><option value=''>Выберите запуск</option></select><div class='bar'><button onclick="transition('INITIALIZING','Initialize')">Инициализировать</button><button onclick="transition('RUNNING','Start')">Запустить</button><button onclick="transition('PAUSED','Owner pause')">Пауза</button><button onclick="transition('RUNNING','Owner resume')">Продолжить</button><button onclick="transition('STOPPED','Owner stop')">Остановить</button></div><pre id='runInfo'></pre></section>
<section><h2>Рабочий процесс (Workflow)</h2><textarea id='workflowJson' rows='8' style='width:100%' placeholder='JSON-конфигурация этапов и задач'></textarea><div class='bar'><button onclick='sampleWorkflow()'>Пример конфигурации</button><button onclick='configureWorkflow()'>Настроить workflow</button><button onclick='startWorkflow()'>Запустить workflow</button><button onclick='loadWorkflow()'>Обновить</button><button onclick='requestStageApproval()'>Запросить одобрение этапа</button></div><div id='workflow'></div></section>
<section><h2>Сообщения (MockAdapter)</h2><div class='bar'><select id='sender'></select><select id='recipient'></select></div><input id='messageText' placeholder='Текст сообщения' style='width:100%;margin:8px 0'><div class='bar'><button onclick='enqueueMessage()'>Добавить в очередь</button><button onclick='dispatchNext()'>Отправить следующее</button><button onclick='loadMessages()'>Обновить сообщения</button></div><pre id='messages'></pre><p class='muted'>Используется тестовый MockAdapter. Реальные чаты ChatGPT не подключены.</p></section>
<section><h2>Очередь решений</h2><button onclick='loadDecisions()'>Обновить очередь</button><div id='decisions'></div></section>
<section><h2>Память проекта</h2><div class='bar'><input id='memoryKey' placeholder='Ключ записи'><input id='memoryCategory' placeholder='Категория'></div><textarea id='memoryContent' rows='3' style='width:100%' placeholder='JSON, например {"text":"Текст записи"}'></textarea><div class='bar'><button onclick='createMemory()'>Предложить запись</button><button onclick='loadMemory()'>Обновить</button></div><div id='memory'></div></section>
<section><h2>История и аудит</h2><div class='bar'><button onclick='loadTranscript()'>Транскрипт</button><button onclick='loadActivity()'>Активность</button><button onclick='loadAudit()'>Аудит</button></div><pre id='history'></pre></section></div>
<script>
let token='',projectId='',runId='',participants=[];const $=id=>document.getElementById(id);const esc=s=>String(s??'').replace(/[&<>\"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','\"':'&quot;',"'":'&#39;'}[c]));const api=async(path,method='GET',body)=>{if(!token)throw Error('авторизация Ошибка');const r=await fetch('/api'+path,{method,headers:{'Authorization':'Bearer '+token,'Content-Type':'application/json'},body:body===undefined?undefined:JSON.stringify(body)});const d=await r.json();if(!r.ok)throw Error(d.detail||r.statusText);return d};const show=(id,v)=>$(id).textContent=JSON.stringify(v,null,2);const status=s=>$('status').textContent=s;const err=e=>{status('ошибка');alert(e.message)};
async function connect(){try{token=$('token').value;await api('/projects');status('Подключено');await loadProjects()}catch(e){token='';err(e)}}function disconnect(){token='';projectId='';runId='';$('token').value='';status('Отключено');$('projects').innerHTML='';$('runs').innerHTML=''}
async function loadProjects(){try{const a=await api('/projects');$('projects').innerHTML='<option value="">Выберите проект</option>'+a.map(x=>`<option value="${x.id}">${esc(x.name)}</option>`).join('')}catch(e){err(e)}}
async function createProject(){try{const p=await api('/projects','POST',{name:$('projectName').value});await loadProjects();$('projects').value=p.id;await loadProject()}catch(e){err(e)}}
async function loadProject(){projectId=$('projects').value;if(!projectId)return;try{show('projectInfo',await api('/projects/'+projectId));await loadParticipants();await loadRuns();await loadDecisions();await loadMemory()}catch(e){err(e)}}
async function loadParticipants(){participants=await api(`/projects/${projectId}/participants`);$('participants').innerHTML=participants.map(x=>`<section class="section"><b>${esc(x.display_name)} (${esc(x.role_key)})</b><p class="muted">${esc(x.participant_key)} - ${x.enabled?'\u0432\u043a\u043b\u044e\u0447\u0451\u043d':'\u043e\u0442\u043a\u043b\u044e\u0447\u0451\u043d'}</p><textarea id="instructions-${esc(x.id)}" rows="4" maxlength="10000" style="width:100%">${esc(x.instructions||'')}</textarea><button onclick="saveParticipantInstructions('${esc(x.id)}')">\u0421\u043e\u0445\u0440\u0430\u043d\u0438\u0442\u044c \u0438\u043d\u0441\u0442\u0440\u0443\u043a\u0446\u0438\u0438</button><div class="section"><b>\u0420\u0430\u0437\u0440\u0435\u0448\u0435\u043d\u0438\u044f</b><div id="permissions-${esc(x.id)}">\u0417\u0430\u0433\u0440\u0443\u0437\u043a\u0430...</div><select id="permission-action-${esc(x.id)}"></select><input id="permission-scope-${esc(x.id)}" maxlength="200" placeholder="\u041e\u0431\u043b\u0430\u0441\u0442\u044c \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f (scope_key)"><button onclick="grantParticipantPermission('${esc(x.id)}')">\u0412\u044b\u0434\u0430\u0442\u044c \u0440\u0430\u0437\u0440\u0435\u0448\u0435\u043d\u0438\u0435</button></div></section>`).join('')||'<p class="muted">\u0423\u0447\u0430\u0441\u0442\u043d\u0438\u043a\u0438 \u043d\u0435 \u0434\u043e\u0431\u0430\u0432\u043b\u0435\u043d\u044b</p>';await loadAllParticipantPermissions();const options=participants.map(x=>`<option value="${x.id}">${esc(x.display_name)} (${esc(x.role_key)})</option>`).join('');$('sender').innerHTML=options;$('recipient').innerHTML=options}
async function loadAllParticipantPermissions(){const catalog=await api('/permissions/catalog');for(const p of participants){const grants=await api(`/projects/${projectId}/participants/${p.id}/permissions`);const target=$(`permissions-${p.id}`);if(!target)continue;target.innerHTML=grants.map(g=>`<div class="section"><b>${esc(g.action_key)}</b><p class="muted">\u041e\u0431\u043b\u0430\u0441\u0442\u044c: ${esc(g.scope_key)}</p><button onclick="revokeParticipantPermission('${p.id}','${g.id}')">\u041e\u0442\u043e\u0437\u0432\u0430\u0442\u044c</button></div>`).join('')||'<p class="muted">\u0410\u043a\u0442\u0438\u0432\u043d\u044b\u0445 \u0440\u0430\u0437\u0440\u0435\u0448\u0435\u043d\u0438\u0439 \u043d\u0435\u0442</p>';const select=$(`permission-action-${p.id}`);if(select)select.innerHTML='<option value="">\u0412\u044b\u0431\u0435\u0440\u0438\u0442\u0435 \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u0435</option>'+catalog.map(a=>`<option value="${esc(a.action_key)}">${esc(a.action_key)}</option>`).join('')}}
async function grantParticipantPermission(id){try{const action=$(`permission-action-${id}`).value,scope=$(`permission-scope-${id}`).value;if(!action||!scope.trim())throw Error('\u0412\u044b\u0431\u0435\u0440\u0438\u0442\u0435 \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u0435 \u0438 \u0443\u043a\u0430\u0436\u0438\u0442\u0435 \u043e\u0431\u043b\u0430\u0441\u0442\u044c');await api(`/projects/${projectId}/participants/${id}/permissions`,'POST',{action_key:action,scope_key:scope});$(`permission-scope-${id}`).value='';await loadAllParticipantPermissions();status('\u0420\u0430\u0437\u0440\u0435\u0448\u0435\u043d\u0438\u0435 \u0432\u044b\u0434\u0430\u043d\u043e')}catch(e){err(e)}}
async function revokeParticipantPermission(participantId,grantId){if(!confirm('\u041e\u0442\u043e\u0437\u0432\u0430\u0442\u044c \u044d\u0442\u043e \u0440\u0430\u0437\u0440\u0435\u0448\u0435\u043d\u0438\u0435?'))return;try{await api(`/projects/${projectId}/permissions/${grantId}`,'DELETE');await loadAllParticipantPermissions();status('\u0420\u0430\u0437\u0440\u0435\u0448\u0435\u043d\u0438\u0435 \u043e\u0442\u043e\u0437\u0432\u0430\u043d\u043e')}catch(e){err(e)}}
function sampleWorkflow(){const engineer=participants.find(x=>x.role_key==='engineer');if(!engineer){alert('Сначала добавьте участника Engineer');return}const stages=[{key:'design',name:'Design',objective:'Prepare and verify a short specification',required_inputs:[],allowed_next_stage_keys:[],requires_human_approval:false,tasks:[{key:'spec',title:'Prepare specification',description:'Prepare a bounded test specification',assigned_participant_id:engineer.id,acceptance_criteria:[{key:'document',description:'Specification is documented and testable',required:true}]}]}];$('workflowJson').value=JSON.stringify(stages,null,2)}
async function createParticipant(){try{await api(`/projects/${projectId}/participants`,'POST',{participant_key:$('participantKey').value,display_name:$('participantName').value,role_key:$('participantRole').value,instructions:$('participantInstructions').value});$('participantKey').value='';$('participantName').value='';$('participantInstructions').value='';await loadParticipants()}catch(e){err(e)}}
async function saveParticipantInstructions(id){try{await api(`/projects/${projectId}/participants/${id}/instructions`,'PUT',{instructions:$(`instructions-${id}`).value});await loadParticipants();status('Инструкции сохранены')}catch(e){err(e)}}
async function loadRuns(){const a=await api(`/projects/${projectId}/runs`);$('runs').innerHTML='<option value="">Выберите запуск</option>'+a.map(x=>`<option value="${x.id}">${x.status} ? ${x.id.slice(0,8)}</option>`).join('')}
async function createRun(){try{const r=await api(`/projects/${projectId}/runs`,'POST',{});await loadRuns();$('runs').value=r.id;await loadRun()}catch(e){err(e)}}async function loadRun(){runId=$('runs').value;if(runId){show('runInfo',await api(`/projects/${projectId}/runs/${runId}`));await loadWorkflow();await loadMessages()}}
async function transition(state,reason){try{if(!runId)throw Error('Выберите запуск');await api(`/projects/${projectId}/runs/${runId}/transition`,'POST',{status:state,reason});await loadRun();await loadRuns()}catch(e){err(e)}}
async function configureWorkflow(){try{if(!runId)throw Error('Выберите запуск');const stages=JSON.parse($('workflowJson').value);await api(`/projects/${projectId}/runs/${runId}/workflow`,'PUT',{stages});await loadWorkflow()}catch(e){err(e)}}
async function startWorkflow(){try{await api(`/projects/${projectId}/runs/${runId}/workflow/start`,'POST');await loadWorkflow()}catch(e){err(e)}}
async function loadWorkflow(){try{const data=await api(`/projects/${projectId}/runs/${runId}/workflow`);renderWorkflow(data)}catch(e){err(e)}}
function renderWorkflow(data){$('workflow').innerHTML=data.map(({stage,tasks})=>`<section><b>${esc(stage.name)} ? ${esc(stage.status)}</b><p>${esc(stage.objective)}</p>${stage.status==='ACTIVE'?(stage.required_inputs||[]).map(k=>`<button onclick="supplyStageInput('${stage.id}','${esc(k)}')">Ввести: ${esc(k)}</button>`).join(''):''}${tasks.map(({task,criteria,evidence})=>`<div class="section"><b>${esc(task.title)} ? ${esc(task.status)}</b><p>${esc(task.description)}</p>${task.status==='READY'||task.status==='REWORK'?`<button onclick="startTask('${task.id}','${task.assigned_participant_id||''}')">значение Запустить</button>`:''}${task.status==='IN_PROGRESS'||task.status==='REWORK'?criteria.map(c=>`<button onclick="submitEvidence('${task.id}','${c.id}','${task.assigned_participant_id||''}')">задачу Отправить: ${esc(c.criterion_key)}</button>`).join(''):''}${evidence.map(e=>`<p>${esc(e.evidence_type)} ? ${esc(e.status)}: ${esc(e.content)}</p>${e.status==='SUBMITTED'?`<button onclick="reviewEvidence('${e.id}',true)">доказательство</button><button onclick="reviewEvidence('${e.id}',false)">Принять</button>`:''}`).join('')}</div>`).join('')}${stage.status==='ACTIVE'&&stage.requires_human_approval?'<small>Отклонить Ожидает решения владельца.</small>':''}${stage.status==='ACTIVE'&&!stage.requires_human_approval?`<button onclick="advanceStage('${stage.id}')">Перейти к / следующему этапу</button>`:''}</section>`).join('')||'<p class="muted">Workflow завершить workflow не настроен.</p>'}
async function supplyStageInput(stage,key){try{const engineer=participants.find(x=>x.role_key==='engineer');if(!engineer)throw Error('Не найден участник Engineer');const content=prompt('Engineer Введите значение для этапа: '+key);if(!content)return;await api(`/projects/${projectId}/workflow/stages/${stage}/inputs`,'POST',{input_key:key,content,supplied_by:engineer.id});await loadWorkflow()}catch(e){err(e)}}
async function startTask(id,assigned){try{const actor=assigned||prompt('ID ID участника Engineer Engineer');if(!actor)return;await api(`/projects/${projectId}/workflow/tasks/${id}/start`,'POST',{actor_id:actor});await loadWorkflow()}catch(e){err(e)}}
async function submitEvidence(task,criterion,assigned){try{const actor=assigned||prompt('ID ID участника Engineer Engineer');if(!actor)return;const content=prompt('Введите текст доказательства результат проверки / для задачи подтверждение');if(!content)return;await api(`/projects/${projectId}/workflow/tasks/${task}/evidence`,'POST',{criterion_id:criterion,submitted_by:actor,evidence_type:'text',content});await loadWorkflow()}catch(e){err(e)}}
async function reviewEvidence(id,accepted){try{const note=prompt(accepted?'Подтвердите результат Укажите причину возврата':'Проверено Требуется доработка')|| (accepted?'Verified':'Needs rework');await api(`/projects/${projectId}/workflow/evidence/${id}/review`,'POST',{accepted,note});await loadWorkflow()}catch(e){err(e)}}
async function advanceStage(id){try{await api(`/projects/${projectId}/workflow/stages/${id}/advance`,'POST',{});await loadWorkflow();await loadRun()}catch(e){err(e)}}
async function requestStageApproval(){try{const data=await api(`/projects/${projectId}/runs/${runId}/workflow`);const active=data.find(x=>x.stage.status==='ACTIVE'&&x.stage.requires_human_approval);const engineer=participants.find(x=>x.role_key==='engineer');if(!active||!engineer)throw Error('Нет активного этапа с одобрением ? или участника Engineer Engineer Engineer');await api(`/projects/${projectId}/workflow/stages/${active.stage.id}/request-approval`,'POST',{requester_id:engineer.id});await loadWorkflow();await loadDecisions()}catch(e){err(e)}}
async function enqueueMessage(){try{const sender=$('sender').value,recipient=$('recipient').value;if(!sender||!recipient||sender===recipient)throw Error('Отправитель и получатель должны отличаться ? Укажите текст');const content=$('messageText').value;if(!content.trim())throw Error('сообщения для отправки');await api(`/projects/${projectId}/messages`,'POST',{run_id:runId,conversation_id:'mock-conversation',sender_id:sender,recipient_id:recipient,message_type:'TASK',content,correlation_id:'ui-'+Date.now(),idempotency_key:'ui-'+crypto.randomUUID()});$('messageText').value='';await loadMessages()}catch(e){err(e)}}
async function dispatchNext(){try{show('messages',await api(`/projects/${projectId}/runs/${runId}/dispatch-next`,'POST',{}));await loadMessages()}catch(e){err(e)}}
async function loadMessages(){try{show('messages',await api(`/projects/${projectId}/runs/${runId}/messages`))}catch(e){err(e)}}
async function loadDecisions(){if(!projectId)return;const a=await api(`/projects/${projectId}/decisions?pending=true`);$('decisions').innerHTML=a.map(x=>`<section><b>${esc(x.action_key)}</b><p>${esc(x.reason)}</p><small>${esc(x.scope_key||'')}</small><div class="bar"><button onclick="resolveDecision('${x.id}',true)">Одобрить</button><button onclick="resolveDecision('${x.id}',false)">Отклонить</button></div></section>`).join('')||'<p class="muted">Нет ожидающих решения</p>'}
async function resolveDecision(id,approved){try{const note=prompt('Комментарий (необязательно)')||null;await api(`/projects/${projectId}/decisions/${id}/resolve`,'POST',{approved,note});await loadDecisions();await loadRuns()}catch(e){err(e)}}
async function createMemory(){try{const content=JSON.parse($('memoryContent').value);await api(`/projects/${projectId}/memory`,'POST',{memory_key:$('memoryKey').value,category:$('memoryCategory').value,content});$('memoryContent').value='';await loadMemory()}catch(e){err(e)}}
async function loadMemory(){if(!projectId)return;const a=await api(`/projects/${projectId}/memory`);$('memory').innerHTML=a.map(x=>`<section><b>${esc(x.category)} / ${esc(x.memory_key)}</b><p>${esc(JSON.stringify(x.content))}</p><small>${esc(x.status)} ? ${x.id.slice(0,8)}</small>${x.status==='PROPOSED'?`<div class="bar"><button onclick="memoryAction('${x.id}','approve')">Одобрить</button><button onclick="memoryAction('${x.id}','reject')">Отклонить</button></div>`:''}</section>`).join('')||'<p class="muted">Нет записей памяти</p>'}
async function memoryAction(id,action){try{const body=action==='reject'?{reason:prompt('Укажите причину отклонения')||'Rejected by owner'}:undefined;await api(`/projects/${projectId}/memory/${id}/${action}`,'POST',body);await loadMemory()}catch(e){err(e)}}
async function loadTranscript(){try{show('history',await api(`/projects/${projectId}/runs/${runId}/transcript`))}catch(e){err(e)}}async function loadActivity(){try{show('history',await api(`/projects/${projectId}/activity${runId?'?run_id='+encodeURIComponent(runId):''}`))}catch(e){err(e)}}async function loadAudit(){try{show('history',await api(`/projects/${projectId}/audit${runId?'?run_id='+encodeURIComponent(runId):''}`))}catch(e){err(e)}}
</script></body></html>"""

app=create_app()
