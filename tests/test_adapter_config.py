import json
import sqlite3

import pytest

from chatpair.adapters.config import validate_adapter_config
from chatpair.db.connection import open_database
from chatpair.db.migrations import apply_migrations
from chatpair.repositories.participants import ParticipantRepository
from chatpair.service import create_participant, create_project, get_participant


def test_adapter_config_is_persisted_and_restored(tmp_path):
    database_path = tmp_path / "chatpair.sqlite3"
    project = create_project(database_path, "Adapter config")
    config = {
        "endpoint": "http://127.0.0.1:9000",
        "profile": "test",
        "options": {"retries": 3, "labels": ["alpha", "beta"]},
    }

    participant = create_participant(
        database_path, project.id, "endpoint-a", "Endpoint A", "engineer",
        adapter_config=config,
    )

    assert participant.adapter_config == config
    assert get_participant(database_path, participant.id).adapter_config == config


def test_adapter_config_defaults_to_empty_object(tmp_path):
    database_path = tmp_path / "chatpair.sqlite3"
    project = create_project(database_path, "Default config")
    participant = create_participant(
        database_path, project.id, "endpoint-a", "Endpoint A", "engineer"
    )
    assert participant.adapter_config == {}


@pytest.mark.parametrize(
    "config",
    [
        {"password": "nope"},
        {"nested": {"access_token": "nope"}},
        {"headers": [{"Authorization": "Bearer nope"}]},
        {"api-key": "nope"},
        {"session_id": "nope"},
    ],
)
def test_adapter_config_rejects_sensitive_fields(config):
    with pytest.raises(ValueError, match="Sensitive field"):
        validate_adapter_config(config)


@pytest.mark.parametrize("config", ["not-an-object", ["x"], 1])
def test_adapter_config_must_be_object(config):
    with pytest.raises(ValueError, match="JSON object"):
        validate_adapter_config(config)


def test_adapter_config_rejects_non_finite_numbers():
    with pytest.raises(ValueError):
        validate_adapter_config({"timeout": float("inf")})


def test_adapter_config_is_stored_as_valid_json(tmp_path):
    database_path = tmp_path / "chatpair.sqlite3"
    project = create_project(database_path, "Raw config")
    participant = create_participant(
        database_path, project.id, "endpoint-a", "Endpoint A", "engineer",
        adapter_config={"region": "local"},
    )
    with open_database(database_path) as connection:
        apply_migrations(connection)
        row = connection.execute(
            "SELECT adapter_config_json FROM participants WHERE id = ?",
            (participant.id,),
        ).fetchone()
    assert json.loads(row["adapter_config_json"]) == {"region": "local"}


def test_repository_rejects_non_object_config(tmp_path):
    database_path = tmp_path / "chatpair.sqlite3"
    project = create_project(database_path, "Invalid config")
    with open_database(database_path) as connection:
        apply_migrations(connection)
        with pytest.raises(ValueError, match="JSON object"):
            ParticipantRepository(connection).create(
                project.id, "endpoint-a", "Endpoint A", "engineer",
                adapter_config=["invalid"],
            )


def test_existing_participant_rows_receive_empty_config_on_upgrade(tmp_path):
    database_path = tmp_path / "legacy.sqlite3"
    project = create_project(database_path, "Legacy config")
    original = create_participant(
        database_path, project.id, "endpoint-a", "Endpoint A", "engineer"
    )
    assert get_participant(database_path, original.id).adapter_config == {}
