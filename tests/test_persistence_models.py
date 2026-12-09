import sqlite3

import pytest

from chatpair.db.connection import open_database
from chatpair.service import (
    create_participant,
    create_project,
    create_run,
    get_participant,
    get_run,
    list_participants,
    list_project_events,
    list_run_events,
    list_runs,
    record_event,
)


def test_participants_survive_database_reopen_and_are_project_scoped(tmp_path):
    database_path = tmp_path / "chatpair.sqlite3"
    project = create_project(database_path, "Relay project")

    engineer = create_participant(
        database_path,
        project.id,
        "chat-a",
        "Engineer",
        "engineer",
        "Follow the engineering workflow.",
    )
    customer = create_participant(
        database_path,
        project.id,
        "chat-b",
        "Customer",
        "customer",
        "Answer only within delegated authority.",
    )

    assert get_participant(database_path, engineer.id) == engineer
    assert [item.id for item in list_participants(database_path, project.id)] == [
        engineer.id,
        customer.id,
    ]
    assert engineer.adapter_type == "mock"
    assert engineer.enabled is True


def test_participant_key_is_unique_within_project(tmp_path):
    database_path = tmp_path / "chatpair.sqlite3"
    project = create_project(database_path, "Uniqueness")
    create_participant(database_path, project.id, "chat-a", "Engineer", "engineer")

    with open_database(database_path) as connection:
        from chatpair.db.migrations import apply_migrations
        from chatpair.repositories.participants import ParticipantRepository

        apply_migrations(connection)
        with pytest.raises(sqlite3.IntegrityError):
            ParticipantRepository(connection).create(
                project.id, "chat-a", "Duplicate", "customer"
            )


def test_runs_persist_limits_and_initial_state(tmp_path):
    database_path = tmp_path / "chatpair.sqlite3"
    project = create_project(database_path, "Run persistence")
    run = create_run(
        database_path,
        project.id,
        max_handoffs=12,
        response_timeout_seconds=90,
        max_duration_seconds=1800,
    )

    assert get_run(database_path, run.id) == run
    assert list_runs(database_path, project.id) == [run]
    assert run.status == "CREATED"
    assert run.max_handoffs == 12
    assert run.response_timeout_seconds == 90
    assert run.max_duration_seconds == 1800
    assert run.started_at is None
    assert run.finished_at is None


def test_run_limits_must_be_positive(tmp_path):
    database_path = tmp_path / "chatpair.sqlite3"
    project = create_project(database_path, "Invalid run")

    with pytest.raises(ValueError, match="max_handoffs"):
        create_run(database_path, project.id, max_handoffs=0)


def test_events_are_persisted_with_json_payload_and_correlation(tmp_path):
    database_path = tmp_path / "chatpair.sqlite3"
    project = create_project(database_path, "Event persistence")
    run = create_run(database_path, project.id)
    event = record_event(
        database_path,
        project.id,
        "RUN_CREATED",
        run_id=run.id,
        actor_type="human",
        actor_id="owner",
        target_type="run",
        target_id=run.id,
        outcome="success",
        reason="Owner initiated a run",
        correlation_id="corr-001",
        payload={"max_handoffs": 20, "label": "Проверка"},
    )

    assert event.payload == {"label": "Проверка", "max_handoffs": 20}
    assert event.run_id == run.id
    assert event.correlation_id == "corr-001"
    assert list_project_events(database_path, project.id) == [event]
    assert list_run_events(database_path, run.id) == [event]


def test_events_are_append_only(tmp_path):
    database_path = tmp_path / "chatpair.sqlite3"
    project = create_project(database_path, "Append-only")
    event = record_event(database_path, project.id, "PROJECT_OPENED")

    with open_database(database_path) as connection:
        with pytest.raises(sqlite3.IntegrityError, match="append-only"):
            connection.execute(
                "UPDATE events SET event_type = 'ALTERED' WHERE id = ?",
                (event.id,),
            )
        with pytest.raises(sqlite3.IntegrityError, match="append-only"):
            connection.execute("DELETE FROM events WHERE id = ?", (event.id,))


def test_event_run_must_belong_to_same_project(tmp_path):
    database_path = tmp_path / "chatpair.sqlite3"
    project_a = create_project(database_path, "Project A")
    project_b = create_project(database_path, "Project B")
    run_a = create_run(database_path, project_a.id)

    with pytest.raises(sqlite3.IntegrityError):
        record_event(
            database_path,
            project_b.id,
            "INVALID_CROSS_PROJECT_EVENT",
            run_id=run_a.id,
        )


def test_migration_002_is_idempotent_and_records_all_tables(tmp_path):
    database_path = tmp_path / "chatpair.sqlite3"
    with open_database(database_path) as connection:
        from chatpair.db.migrations import apply_migrations

        apply_migrations(connection)
        apply_migrations(connection)
        versions = connection.execute(
            "SELECT version FROM schema_migrations ORDER BY version"
        ).fetchall()
        tables = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            ).fetchall()
        }

    assert [row[0] for row in versions] == ["001", "002"]
    assert {"projects", "participants", "runs", "events"} <= tables
