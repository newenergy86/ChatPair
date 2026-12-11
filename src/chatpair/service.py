"""Application-level persistence operations."""

from contextlib import closing
from pathlib import Path
from typing import Any

from chatpair.db.connection import open_database
from chatpair.db.migrations import apply_migrations
from chatpair.models.event import Event
from chatpair.models.participant import Participant
from chatpair.models.run import Run
from chatpair.repositories.events import EventRepository
from chatpair.repositories.participants import ParticipantRepository
from chatpair.repositories.projects import Project, ProjectRepository
from chatpair.repositories.runs import RunRepository


def initialize_database(database_path: Path) -> None:
    with closing(open_database(database_path)) as connection:
        apply_migrations(connection)


def create_project(database_path: Path, name: str, description: str = "") -> Project:
    with closing(open_database(database_path)) as connection:
        apply_migrations(connection)
        return ProjectRepository(connection).create(name, description)


def get_project(database_path: Path, project_id: str) -> Project | None:
    with closing(open_database(database_path)) as connection:
        apply_migrations(connection)
        return ProjectRepository(connection).get(project_id)


def create_participant(
    database_path: Path,
    project_id: str,
    participant_key: str,
    display_name: str,
    role_key: str,
    instructions: str = "",
    adapter_type: str = "mock",
    enabled: bool = True,
    adapter_config: dict[str, Any] | None = None,
) -> Participant:
    with closing(open_database(database_path)) as connection:
        apply_migrations(connection)
        return ParticipantRepository(connection).create(
            project_id, participant_key, display_name, role_key,
            instructions, adapter_type, enabled, adapter_config,
        )


def get_participant(database_path: Path, participant_id: str) -> Participant | None:
    with closing(open_database(database_path)) as connection:
        apply_migrations(connection)
        return ParticipantRepository(connection).get(participant_id)


def list_participants(database_path: Path, project_id: str) -> list[Participant]:
    with closing(open_database(database_path)) as connection:
        apply_migrations(connection)
        return ParticipantRepository(connection).list_for_project(project_id)


def create_run(
    database_path: Path,
    project_id: str,
    max_handoffs: int = 20,
    response_timeout_seconds: int = 300,
    max_duration_seconds: int = 3600,
) -> Run:
    with closing(open_database(database_path)) as connection:
        apply_migrations(connection)
        return RunRepository(connection).create(
            project_id, max_handoffs, response_timeout_seconds, max_duration_seconds
        )


def get_run(database_path: Path, run_id: str) -> Run | None:
    with closing(open_database(database_path)) as connection:
        apply_migrations(connection)
        return RunRepository(connection).get(run_id)


def list_runs(database_path: Path, project_id: str) -> list[Run]:
    with closing(open_database(database_path)) as connection:
        apply_migrations(connection)
        return RunRepository(connection).list_for_project(project_id)


def record_event(
    database_path: Path,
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
    with closing(open_database(database_path)) as connection:
        apply_migrations(connection)
        return EventRepository(connection).record(
            project_id, event_type, run_id=run_id, actor_type=actor_type,
            actor_id=actor_id, target_type=target_type, target_id=target_id,
            outcome=outcome, reason=reason, correlation_id=correlation_id,
            payload=payload,
        )


def list_project_events(
    database_path: Path, project_id: str, limit: int = 100
) -> list[Event]:
    with closing(open_database(database_path)) as connection:
        apply_migrations(connection)
        return EventRepository(connection).list_for_project(project_id, limit)


def list_run_events(
    database_path: Path, run_id: str, limit: int = 100
) -> list[Event]:
    with closing(open_database(database_path)) as connection:
        apply_migrations(connection)
        return EventRepository(connection).list_for_run(run_id, limit)


def prepare_project_adapters(
    database_path: Path,
    project_id: str,
    requirements: dict[str, Any] | None = None,
    *,
    migrations_managed: bool = False,
):
    """Build and preflight all enabled project adapters before run dispatch.

    The returned registry is runtime-only. Participant configuration remains
    persisted; adapter instances and connection state are never serialized.
    """
    from chatpair.adapters.factory import AdapterFactory
    from chatpair.adapters.registry import AdapterRequirements

    with closing(open_database(database_path)) as connection:
        if not migrations_managed:
            apply_migrations(connection)
        project = ProjectRepository(connection).get(project_id)
        if project is None:
            raise ValueError("Project not found")
        participants = ParticipantRepository(connection).list_for_project(project_id)
    normalized_requirements = requirements or {}
    if not all(
        isinstance(value, AdapterRequirements)
        for value in normalized_requirements.values()
    ):
        raise ValueError("requirements values must be AdapterRequirements")
    return AdapterFactory().build_registry(participants, normalized_requirements)
