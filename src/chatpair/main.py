"""Authenticated loopback control API and minimal browser UI."""
from contextlib import asynccontextmanager, closing
import ipaddress
from dataclasses import asdict, is_dataclass
import hmac
import json
import logging
from typing import Any, Literal
from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from chatpair.config import Settings
from chatpair.db.connection import open_database
from chatpair.db.migrations import apply_migrations
from chatpair.logging_config import configure_logging
from chatpair.repositories.projects import ProjectRepository
from chatpair.repositories.participants import ParticipantRepository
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
from chatpair.models.message import MessageType
from chatpair.adapters.mock import MockAdapter
from chatpair.adapters.protocol import AdapterReply
from chatpair.router import MessageRouter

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

class ParticipantUpdate(BaseModel):
    display_name: str=Field(min_length=1,max_length=200)
    role_key: Literal["engineer","customer"]
    instructions: str=Field(default="",max_length=10000)
    enabled: bool=True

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
        logger.info("ChatPair local control API initialized")
        yield

    def apply_startup():
        with closing(open_database(cfg.database_path)) as connection: apply_migrations(connection)

    app=FastAPI(title="ChatPair Local Control",version="0.2.0",lifespan=lifespan)

    @app.exception_handler(Exception)
    async def report_internal_error(request, exc):
        # Local-only diagnostic: keep the full traceback in the server log and
        # return a concise exception description to the authenticated UI.
        logger.exception("Unhandled API error for %s %s", request.method, request.url.path)
        detail=f"{type(exc).__name__}: {exc}"
        return JSONResponse({"detail":detail},status_code=500)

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

    @app.post("/api/projects/{project_id}/participants",status_code=201)
    def create_participant(project_id:str,payload:ParticipantCreate,owner:str=Depends(require_owner),db=Depends(connection)):
        project_exists(db,project_id)
        try: return _data(ParticipantRepository(db).create(project_id,payload.participant_key,payload.display_name,payload.role_key,payload.instructions,"mock",payload.enabled))
        except ValueError as exc: handle_value_error(exc)
        except Exception as exc:
            import sqlite3
            if isinstance(exc,sqlite3.IntegrityError): handle_value_error(exc)
            raise

    @app.put("/api/projects/{project_id}/participants/{participant_id}")
    def update_participant(project_id:str,participant_id:str,payload:ParticipantUpdate,owner:str=Depends(require_owner),db=Depends(connection)):
        project_exists(db,project_id)
        try:
            return _data(ParticipantRepository(db).update(
                participant_id,project_id,payload.display_name,payload.role_key,
                payload.instructions,payload.enabled))
        except ValueError as exc:
            handle_value_error(exc)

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
        if target not in {"INITIALIZING","RUNNING","PAUSED","COMPLETED","STOPPED","FAILED"}:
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
        participants=ParticipantRepository(db).list_for_project(project_id)
        adapters={p.id:MockAdapter(handler=lambda message: AdapterReply(MessageType.ANSWER,
            "Mock response: "+message.content) if message.message_type!=MessageType.ANSWER else None)
            for p in participants if p.enabled}
        try:
            result=MessageRouter(cfg.database_path).dispatch_next(adapters,project_id=project_id,run_id=run_id)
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


UI_HTML=(Path(__file__).parent / "static" / "index.html").read_text(encoding="utf-8-sig")

app=create_app()
