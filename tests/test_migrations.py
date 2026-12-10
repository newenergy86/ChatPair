from chatpair.db.connection import open_database
from chatpair.db.migrations import apply_migrations


def test_migrations_are_idempotent(tmp_path):
    database_path = tmp_path / "chatpair.sqlite3"
    with open_database(database_path) as connection:
        apply_migrations(connection)
        apply_migrations(connection)
        versions = connection.execute(
            "SELECT version FROM schema_migrations ORDER BY version"
        ).fetchall()
        tables = connection.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name = 'projects'"
        ).fetchall()

    assert [row[0] for row in versions] == ["001", "002", "003", "004", "005", "006", "007", "008", "009"]
    assert len(tables) == 1
