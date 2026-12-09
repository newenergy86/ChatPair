"""Run persistence model."""

from dataclasses import dataclass


RUN_STATUSES = frozenset({
    "CREATED",
    "INITIALIZING",
    "RUNNING",
    "PAUSED",
    "HUMAN_REQUIRED",
    "COMPLETED",
    "FAILED",
    "STOPPED",
})


@dataclass(frozen=True, slots=True)
class Run:
    id: str
    project_id: str
    status: str
    max_handoffs: int
    response_timeout_seconds: int
    max_duration_seconds: int
    created_at: str
    updated_at: str
    started_at: str | None
    finished_at: str | None
    handoff_count: int = 0
    response_started_at: str | None = None
    last_handoff_at: str | None = None
