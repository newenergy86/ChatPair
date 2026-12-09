"""Audit query result."""
from dataclasses import dataclass
from typing import Any

@dataclass(frozen=True, slots=True)
class AuditPage:
    events: list[Any]
    next_cursor: tuple[str, str] | None
