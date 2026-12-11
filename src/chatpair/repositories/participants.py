"""Participant persistence operations."""

from datetime import datetime, timezone
import json
import sqlite3
from typing import Any
from uuid import uuid4

from chatpair.adapters.config import serialize_adapter_config, validate_adapter_config
from chatpair.models.participant import Participant


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")


def _from_row(row: sqlite3.Row | None) -> Participant | None:
    if row is None:
        return None
    values = dict(row)
    values["enabled"] = bool(values["enabled"])
    raw_config = values.pop("adapter_config_json", "{}")
    try:
        values["adapter_config"] = validate_adapter_config(json.loads(raw_config))
    except (TypeError, ValueError, json.JSONDecodeError) as exc:
        raise ValueError("Stored participant adapter config is invalid") from exc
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
        adapter_config: dict[str, Any] | None = None,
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
        config_json = serialize_adapter_config(adapter_config)

        now = _utc_now()
        participant_id = str(uuid4())
        self._connection.execute(
            """INSERT INTO participants(
                id, project_id, participant_key, display_name, role_key,
                instructions, adapter_type, enabled, created_at, updated_at,
                adapter_config_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                participant_id, project_id, participant_key, display_name,
                role_key, instructions.strip(), adapter_type, int(enabled), now, now,
                config_json,
            ),
        )
        self._connection.commit()
        participant = self.get(participant_id)
        assert participant is not None
        return participant

    def update_instructions(
        self, project_id: str, participant_id: str, instructions: str
    ) -> Participant:
        if not isinstance(instructions, str):
            raise ValueError("Participant instructions must be a string")
        if len(instructions) > 10000:
            raise ValueError("Participant instructions must be at most 10000 characters")
        cursor = self._connection.execute(
            """UPDATE participants SET instructions = ?, updated_at = ?
            WHERE id = ? AND project_id = ?""",
            (instructions.strip(), _utc_now(), participant_id, project_id),
        )
        if cursor.rowcount != 1:
            raise ValueError("Participant not found in project")
        self._connection.commit()
        participant = self.get(participant_id)
        assert participant is not None
        return participant

    def get(self, participant_id: str) -> Participant | None:
        row = self._connection.execute(
            "SELECT * FROM participants WHERE id = ?", (participant_id,)
        ).fetchone()
        return _from_row(row)

    def list_for_project(self, project_id: str) -> list[Participant]:
        rows = self._connection.execute(
            """SELECT * FROM participants
            WHERE project_id = ? ORDER BY created_at, id""",
            (project_id,),
        ).fetchall()
        participants = [_from_row(row) for row in rows]
        return [participant for participant in participants if participant is not None]
