"""Append-only event persistence model."""

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class Event:
    id: str
    project_id: str
    run_id: str | None
    event_type: str
    actor_type: str
    actor_id: str | None
    target_type: str | None
    target_id: str | None
    outcome: str | None
    reason: str | None
    correlation_id: str | None
    payload: dict[str, Any]
    created_at: str
