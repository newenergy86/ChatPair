"""Unified project activity and transcript models."""
from dataclasses import dataclass
from typing import Any

@dataclass(frozen=True, slots=True)
class HistoryItem:
    id: str
    project_id: str
    run_id: str | None
    kind: str
    created_at: str
    actor_type: str | None
    actor_id: str | None
    summary: str
    content: str | None
    status: str | None
    correlation_id: str | None
    payload: dict[str, Any]

@dataclass(frozen=True, slots=True)
class HistoryPage:
    items: list[HistoryItem]
    next_cursor: tuple[str, str] | None
