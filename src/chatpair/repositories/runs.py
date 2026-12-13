"""Run persistence operations."""

from datetime import datetime, timezone
import sqlite3
from uuid import uuid4

from chatpair.models.run import Run


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")


def _from_row(row: sqlite3.Row | None) -> Run | None:
    return Run(**dict(row)) if row is not None else None


class RunRepository:
    def __init__(self, connection: sqlite3.Connection) -> None:
        self._connection = connection

    def create(
        self,
        project_id: str,
        max_handoffs: int = 20,
        response_timeout_seconds: int = 300,
        max_duration_seconds: int = 3600,
    ) -> Run:
        if max_handoffs <= 0:
            raise ValueError("max_handoffs must be greater than zero")
        if response_timeout_seconds <= 0:
            raise ValueError("response_timeout_seconds must be greater than zero")
        if max_duration_seconds <= 0:
            raise ValueError("max_duration_seconds must be greater than zero")

        now = _utc_now()
        run_id = str(uuid4())
        self._connection.execute(
            """INSERT INTO runs(
                id, project_id, status, max_handoffs, response_timeout_seconds,
                max_duration_seconds, created_at, updated_at
            ) VALUES (?, ?, 'CREATED', ?, ?, ?, ?, ?)""",
            (
                run_id, project_id, max_handoffs, response_timeout_seconds,
                max_duration_seconds, now, now,
            ),
        )
        self._connection.commit()
        run = self.get(run_id)
        assert run is not None
        return run

    def get(self, run_id: str) -> Run | None:
        row = self._connection.execute(
            "SELECT * FROM runs WHERE id = ?", (run_id,)
        ).fetchone()
        return _from_row(row)

    def list_for_project(self, project_id: str) -> list[Run]:
        rows = self._connection.execute(
            "SELECT * FROM runs WHERE project_id = ? ORDER BY created_at DESC, id DESC",
            (project_id,),
        ).fetchall()
        return [Run(**dict(row)) for row in rows]
