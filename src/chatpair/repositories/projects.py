"""Project persistence operations."""

from dataclasses import dataclass
from datetime import datetime, timezone
import sqlite3
from uuid import uuid4


@dataclass(frozen=True, slots=True)
class Project:
    id: str
    name: str
    description: str
    created_at: str
    updated_at: str


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")


def _from_row(row: sqlite3.Row | None) -> Project | None:
    if row is None:
        return None
    return Project(**dict(row))


class ProjectRepository:
    def __init__(self, connection: sqlite3.Connection) -> None:
        self._connection = connection

    def create(self, name: str, description: str = "") -> Project:
        normalized_name = name.strip()
        if not normalized_name:
            raise ValueError("Project name must not be empty")
        now = _utc_now()
        project_id = str(uuid4())
        self._connection.execute(
            "INSERT INTO projects(id, name, description, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?)",
            (project_id, normalized_name, description.strip(), now, now),
        )
        self._connection.commit()
        project = self.get(project_id)
        assert project is not None
        return project

    def get(self, project_id: str) -> Project | None:
        row = self._connection.execute(
            "SELECT id, name, description, created_at, updated_at "
            "FROM projects WHERE id = ?",
            (project_id,),
        ).fetchone()
        return _from_row(row)
