"""Application-level project operations."""

from contextlib import closing
from pathlib import Path

from chatpair.db.connection import open_database
from chatpair.db.migrations import apply_migrations
from chatpair.repositories.projects import Project, ProjectRepository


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
