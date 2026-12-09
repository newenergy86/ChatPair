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

    assert [row[0] for row in versions] == ["001", "002", "003", "004", "005", "006", "007", "008"]
    assert len(tables) == 1


def test_request_scoped_connection_can_be_used_by_fastapi_worker_thread(tmp_path):
    from concurrent.futures import ThreadPoolExecutor
    from chatpair.db.connection import open_database

    connection = open_database(tmp_path / "worker-thread.sqlite3")
    try:
        with ThreadPoolExecutor(max_workers=1) as pool:
            result = pool.submit(lambda: connection.execute("SELECT 42").fetchone()[0]).result()
        assert result == 42
    finally:
        connection.close()
