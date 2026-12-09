"""Workflow persistence models."""
from dataclasses import dataclass
from typing import Any

@dataclass(frozen=True, slots=True)
class WorkflowStage:
    id: str
    project_id: str
    run_id: str
    stage_key: str
    name: str
    objective: str
    sequence: int
    required_inputs: list[Any]
    allowed_next_stage_keys: list[str]
    requires_human_approval: bool
    approval_request_id: str | None
    approval_attempts: int
    status: str
    created_at: str
    updated_at: str

@dataclass(frozen=True, slots=True)
class WorkflowTask:
    id: str
    project_id: str
    run_id: str
    stage_id: str
    task_key: str
    title: str
    description: str
    assigned_participant_id: str | None
    status: str
    created_at: str
    updated_at: str
    completed_at: str | None

@dataclass(frozen=True, slots=True)
class AcceptanceCriterion:
    id: str
    project_id: str
    run_id: str
    task_id: str
    criterion_key: str
    description: str
    is_required: bool
    sequence: int
    created_at: str

@dataclass(frozen=True, slots=True)
class TaskEvidence:
    id: str
    project_id: str
    run_id: str
    task_id: str
    criterion_id: str
    submitted_by: str
    evidence_type: str
    content: str
    status: str
    verification_note: str | None
    verified_by: str | None
    created_at: str
    verified_at: str | None
