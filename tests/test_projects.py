from chatpair.service import create_project, get_project


def test_project_survives_database_reopen(tmp_path):
    database_path = tmp_path / "state" / "chatpair.sqlite3"

    created = create_project(database_path, "  Prototype  ", "  first test  ")
    loaded = get_project(database_path, created.id)

    assert loaded == created
    assert loaded is not None
    assert loaded.name == "Prototype"
    assert loaded.description == "first test"


def test_project_name_must_not_be_blank(tmp_path):
    import pytest

    with pytest.raises(ValueError, match="must not be empty"):
        create_project(tmp_path / "chatpair.sqlite3", "   ")
