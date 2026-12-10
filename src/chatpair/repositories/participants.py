"""Participant persistence operations."""

from datetime import datetime, timezone
import sqlite3
from uuid import uuid4

from chatpair.models.participant import Participant


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")


def _from_row(row: sqlite3.Row | None) -> Participant | None:
    if row is None:
        return None
    values = dict(row)
    values["enabled"] = bool(values["enabled"])
    return Participant(**values)


class ParticipantRepository:
    def __init__(self, connection: sqlite3.Connection) -> None:
        self._connection = connection

    def create(
        self,
        project_id: str,
        participant_key: str,
        display_name: str,
        role_key: str,
        instructions: str = "",
        adapter_type: str = "mock",
        enabled: bool = True,
    ) -> Participant:
        participant_key = participant_key.strip()
        display_name = display_name.strip()
        role_key = role_key.strip()
        if not participant_key:
            raise ValueError("Participant key must not be empty")
        if not display_name:
            raise ValueError("Participant display name must not be empty")
        if not role_key:
            raise ValueError("Participant role key must not be empty")
        if adapter_type != "mock":
            raise ValueError("Only the mock adapter is available in this phase")

        now = _utc_now()
        participant_id = str(uuid4())
        self._connection.execute(
            """INSERT INTO participants(
                id, project_id, participant_key, display_name, role_key,
                instructions, adapter_type, enabled, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                participant_id, project_id, participant_key, display_name,
                role_key, instructions.strip(), adapter_type, int(enabled), now, now,
            ),
        )
        self._connection.commit()
        participant = self.get(participant_id)
        assert participant is not None
        return participant

    def get(self, participant_id: str) -> Participant | None:
        row = self._connection.execute(
            "SELECT * FROM participants WHERE id = ?", (participant_id,)
        ).fetchone()
        return _from_row(row)

    def update(self, participant_id: str, project_id: str, display_name: str, role_key: str, instructions: str = "", enabled: bool = True) -> Participant:
        display_name = display_name.strip()
        role_key = role_key.strip()
        if not display_name:
            raise ValueError("Participant display name must not be empty")
        if role_key not in {"engineer", "customer"}:
            raise ValueError("Participant role must be engineer or customer")
        cursor = self._connection.execute(
            "UPDATE participants SET display_name=?, role_key=?, instructions=?, enabled=?, updated_at=? WHERE id=? AND project_id=?",
            (display_name, role_key, instructions.strip(), int(enabled), _utc_now(), participant_id, project_id),
        )
        if cursor.rowcount == 0:
            raise ValueError("Participant not found in project")
        self._connection.commit()
        participant = self.get(participant_id)
        assert participant is not None
        return participant

    def list_for_project(self, project_id: str) -> list[Participant]:
        rows = self._connection.execute(
            """SELECT * FROM participants
            WHERE project_id = ? ORDER BY created_at, id""",
            (project_id,),
        ).fetchall()
        return [Participant(**{**dict(row), "enabled": bool(row["enabled"])}) for row in rows]
