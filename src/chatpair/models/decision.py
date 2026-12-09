"""Persisted request for a human decision."""

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class HumanDecisionRequest:
    id: str
    project_id: str
    run_id: str
    requester_id: str
    action_key: str
    scope_key: str | None
    reason: str
    context: dict[str, Any]
    idempotency_key: str
    status: str
    resume_status: str
    created_at: str
    updated_at: str
    resolved_at: str | None
    resolved_by: str | None
    resolution_note: str | None
    consumed_at: str | None
