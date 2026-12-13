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
        payload={"max_handoffs": 20, "label": "Р СџРЎР‚Р С•Р Р†Р ВµРЎР‚Р С”Р В°"},
    )

    assert event.payload == {"label": "Р СџРЎР‚Р С•Р Р†Р ВµРЎР‚Р С”Р В°", "max_handoffs": 20}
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

    assert [row[0] for row in versions] == ["001", "002", "003", "004", "005", "006", "007", "008", "009", "010", "011", "012", "013"]
    assert {"projects", "participants", "runs", "events", "messages", "message_queue", "permission_grants", "human_decision_requests", "run_handoffs", "workflow_stages", "workflow_tasks", "task_acceptance_criteria", "task_evidence", "workflow_stage_inputs", "project_memory_entries", "project_memory_links", "response_waits"} <= tables


def test_migration_002_upgrades_existing_project_database_without_data_loss(tmp_path):
    from chatpair.db.migrations import MIGRATIONS_DIR, apply_migrations

    database_path = tmp_path / "existing.sqlite3"
    with open_database(database_path) as connection:
        connection.executescript((MIGRATIONS_DIR / "001_initial.sql").read_text(encoding="utf-8"))
        connection.execute(
            """CREATE TABLE schema_migrations (
                version TEXT PRIMARY KEY,
                applied_at TEXT NOT NULL
            )"""
        )
        connection.execute(
            "INSERT INTO schema_migrations(version, applied_at) VALUES ('001', '2026-01-01T00:00:00Z')"
        )
        connection.execute(
            """INSERT INTO projects(id, name, description, created_at, updated_at)
            VALUES ('existing-project', 'Existing project', '', '2026-01-01T00:00:00Z', '2026-01-01T00:00:00Z')"""
        )
        connection.commit()

        apply_migrations(connection)

        existing = connection.execute(
            "SELECT name FROM projects WHERE id = 'existing-project'"
        ).fetchone()
        versions = connection.execute(
            "SELECT version FROM schema_migrations ORDER BY version"
        ).fetchall()

    assert existing["name"] == "Existing project"
    assert [row["version"] for row in versions] == ["001", "002", "003", "004", "005", "006", "007", "008", "009", "010", "011", "012", "013"]
