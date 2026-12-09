"""Persistence operations for explicit, revocable permission grants."""

from datetime import datetime, timezone
import sqlite3
from uuid import uuid4

from chatpair.models.permission import PermissionGrant


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")


def _from_row(row: sqlite3.Row) -> PermissionGrant:
    return PermissionGrant(**dict(row))


class PermissionGrantRepository:
    def __init__(self, connection: sqlite3.Connection) -> None:
        self._connection = connection

    def grant(
        self, project_id: str, participant_id: str, action_key: str,
        scope_key: str, granted_by: str,
    ) -> PermissionGrant:
        values = (project_id, participant_id, action_key, scope_key, granted_by)
        if any(not isinstance(v, str) or not v.strip() for v in values):
            raise ValueError("Grant fields must be non-empty strings")
        existing = self._connection.execute(
            """SELECT * FROM permission_grants WHERE project_id=? AND participant_id=?
               AND action_key=? AND scope_key=? AND revoked_at IS NULL
               ORDER BY created_at DESC LIMIT 1""",
            (project_id, participant_id, action_key, scope_key),
        ).fetchone()
        if existing:
            return _from_row(existing)
        grant_id, created_at = str(uuid4()), _now()
        with self._connection:
            self._connection.execute(
                """INSERT INTO permission_grants
                   (id,project_id,participant_id,action_key,scope_key,granted_by,created_at)
                   VALUES (?,?,?,?,?,?,?)""",
                (grant_id, *values, created_at),
            )
        row = self._connection.execute(
            "SELECT * FROM permission_grants WHERE id=?", (grant_id,)
        ).fetchone()
        assert row is not None
        return _from_row(row)

    def get(self, grant_id: str) -> PermissionGrant | None:
        row = self._connection.execute(
            "SELECT * FROM permission_grants WHERE id=?", (grant_id,)
        ).fetchone()
        return _from_row(row) if row else None

    def find_active(
        self, project_id: str, participant_id: str, action_key: str, scope_key: str,
    ) -> PermissionGrant | None:
        row = self._connection.execute(
            """SELECT * FROM permission_grants WHERE project_id=? AND participant_id=?
               AND action_key=? AND scope_key=? AND revoked_at IS NULL
               ORDER BY created_at DESC LIMIT 1""",
            (project_id, participant_id, action_key, scope_key),
        ).fetchone()
        return _from_row(row) if row else None

    def revoke(self, grant_id: str) -> bool:
        with self._connection:
            cur = self._connection.execute(
                "UPDATE permission_grants SET revoked_at=? WHERE id=? AND revoked_at IS NULL",
                (_now(), grant_id),
            )
        return cur.rowcount == 1

    def list_for_participant(self, project_id: str, participant_id: str) -> list[PermissionGrant]:
        rows = self._connection.execute(
            """SELECT * FROM permission_grants WHERE project_id=? AND participant_id=?
               ORDER BY created_at,id""",
            (project_id, participant_id),
        ).fetchall()
        return [_from_row(row) for row in rows]
