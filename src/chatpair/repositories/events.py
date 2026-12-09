"""Append-only event persistence operations."""

from datetime import datetime, timezone
import json
import sqlite3
from typing import Any
from uuid import uuid4

from chatpair.models.event import Event


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")


def _from_row(row: sqlite3.Row) -> Event:
    return Event(
        id=row["id"],
        project_id=row["project_id"],
        run_id=row["run_id"],
        event_type=row["event_type"],
        actor_type=row["actor_type"],
        actor_id=row["actor_id"],
        target_type=row["target_type"],
        target_id=row["target_id"],
        outcome=row["outcome"],
        reason=row["reason"],
        correlation_id=row["correlation_id"],
        payload=json.loads(row["payload_json"]),
        created_at=row["created_at"],
    )


class EventRepository:
    def __init__(self, connection: sqlite3.Connection) -> None:
        self._connection = connection

    def record(
        self,
        project_id: str,
        event_type: str,
        *,
        run_id: str | None = None,
        actor_type: str = "system",
        actor_id: str | None = None,
        target_type: str | None = None,
        target_id: str | None = None,
        outcome: str | None = None,
        reason: str | None = None,
        correlation_id: str | None = None,
        payload: dict[str, Any] | None = None,
    ) -> Event:
        event_type = event_type.strip()
        actor_type = actor_type.strip()
        if not event_type:
            raise ValueError("Event type must not be empty")
        if not actor_type:
            raise ValueError("Actor type must not be empty")
        if payload is not None and not isinstance(payload, dict):
            raise ValueError("Event payload must be a dictionary")

        try:
            payload_json = json.dumps(payload or {}, ensure_ascii=False, sort_keys=True)
        except (TypeError, ValueError) as exc:
            raise ValueError("Event payload must be JSON serializable") from exc

        event_id = str(uuid4())
        created_at = _utc_now()
        self._connection.execute(
            """INSERT INTO events(
                id, project_id, run_id, event_type, actor_type, actor_id,
                target_type, target_id, outcome, reason, correlation_id,
                payload_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                event_id, project_id, run_id, event_type, actor_type, actor_id,
                target_type, target_id, outcome, reason, correlation_id,
                payload_json, created_at,
            ),
        )
        self._connection.commit()
        row = self._connection.execute(
            "SELECT * FROM events WHERE id = ?", (event_id,)
        ).fetchone()
        assert row is not None
        return _from_row(row)

    def list_for_project(self, project_id: str, limit: int = 100) -> list[Event]:
        if limit <= 0:
            raise ValueError("limit must be greater than zero")
        rows = self._connection.execute(
            """SELECT * FROM events WHERE project_id = ?
            ORDER BY created_at, id LIMIT ?""",
            (project_id, limit),
        ).fetchall()
        return [_from_row(row) for row in rows]

    def list_for_run(self, run_id: str, limit: int = 100) -> list[Event]:
        if limit <= 0:
            raise ValueError("limit must be greater than zero")
        rows = self._connection.execute(
            """SELECT * FROM events WHERE run_id = ?
            ORDER BY created_at, id LIMIT ?""",
            (run_id, limit),
        ).fetchall()
        return [_from_row(row) for row in rows]
