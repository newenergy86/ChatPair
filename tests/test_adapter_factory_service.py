import pytest

from chatpair.adapters.factory import AdapterFactoryError
from chatpair.adapters.mock import MockAdapter, MockFault
from chatpair.service import (
    create_participant,
    create_project,
    initialize_database,
    prepare_project_adapters,
)


def test_prepare_project_adapters_uses_persisted_participant_config(tmp_path):
    database = tmp_path / "chatpair.sqlite3"
    initialize_database(database)
    project = create_project(database, "Factory project")
    participant = create_participant(
        database, project.id, "engineer", "Engineer", "engineer",
        adapter_config={"fault": "PENDING_RESPONSE", "pending_polls": 2},
    )

    registry = prepare_project_adapters(database, project.id)

    adapter = registry.get(participant.id)
    assert isinstance(adapter, MockAdapter)
    assert adapter._fault == MockFault.PENDING_RESPONSE
    assert adapter._pending_polls == 2


def test_prepare_project_adapters_validates_requirement_participant_ids(tmp_path):
    database = tmp_path / "chatpair.sqlite3"
    initialize_database(database)
    project = create_project(database, "Factory project")
    participant = create_participant(
        database, project.id, "engineer", "Engineer", "engineer"
    )

    with pytest.raises(ValueError, match="AdapterRequirements"):
        prepare_project_adapters(database, project.id, {"missing": object()})


def test_prepare_project_adapters_rejects_unknown_project(tmp_path):
    database = tmp_path / "chatpair.sqlite3"
    initialize_database(database)
    with pytest.raises(ValueError, match="Project not found"):
        prepare_project_adapters(database, "missing-project")
