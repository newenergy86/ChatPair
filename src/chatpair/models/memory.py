"""Curated, provenance-aware project memory."""
from dataclasses import dataclass
from typing import Any

@dataclass(frozen=True, slots=True)
class ProjectMemoryEntry:
    id: str
    project_id: str
    memory_key: str
    category: str
    content: dict[str, Any]
    status: str
    source_type: str
    source_id: str | None
    created_by_type: str
    created_by_id: str | None
    approved_by: str | None
    approved_at: str | None
    supersedes_entry_id: str | None
    created_at: str
    updated_at: str

@dataclass(frozen=True, slots=True)
class MemorySource:
    source_type: str
    source_id: str | None
