"""SQLite connection factory. Connections are request-scoped and must not be used concurrently.

    FastAPI may execute a synchronous dependency and its endpoint in different
    worker threads. Disabling sqlite3 thread affinity is safe here because each
    request owns its connection and the connection is not shared concurrently.
    """

import sqlite3
from pathlib import Path


def open_database(database_path: Path) -> sqlite3.Connection:
    database_path = Path(database_path)
    database_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(database_path, timeout=10.0, check_same_thread=False)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 10000")
    connection.execute("PRAGMA journal_mode = WAL")
    return connection
