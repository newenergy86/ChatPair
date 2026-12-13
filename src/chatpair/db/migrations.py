"""Apply ordered SQL migrations exactly once."""
from pathlib import Path
import sqlite3

MIGRATIONS_DIR = Path(__file__).with_name("migrations")
_REBUILD_MIGRATIONS = {"012", "013"}


def apply_migrations(connection: sqlite3.Connection) -> None:
    connection.execute(
        """CREATE TABLE IF NOT EXISTS schema_migrations (
            version TEXT PRIMARY KEY,
            applied_at TEXT NOT NULL
        )"""
    )
    connection.commit()

    for migration_path in sorted(MIGRATIONS_DIR.glob("[0-9][0-9][0-9]_*.sql")):
        version = migration_path.name.split("_", 1)[0]
        applied = connection.execute(
            "SELECT 1 FROM schema_migrations WHERE version = ?", (version,)
        ).fetchone()
        if applied:
            continue

        sql = migration_path.read_text(encoding="utf-8")
        foreign_keys_disabled = version in _REBUILD_MIGRATIONS
        try:
            # SQLite only permits changing foreign_keys outside a transaction.
            if foreign_keys_disabled:
                connection.commit()
                connection.execute("PRAGMA foreign_keys = OFF")
            connection.executescript(
                "BEGIN IMMEDIATE;\n"
                + sql
                + "\nINSERT INTO schema_migrations(version, applied_at) "
                + f"VALUES ('{version}', strftime('%Y-%m-%dT%H:%M:%fZ', 'now'));\n"
                + "COMMIT;"
            )
            if foreign_keys_disabled:
                violations = connection.execute("PRAGMA foreign_key_check").fetchall()
                if violations:
                    raise sqlite3.IntegrityError(
                        f"foreign key violations after migration {version}: {violations!r}"
                    )
        except Exception:
            if connection.in_transaction:
                connection.rollback()
            raise
        finally:
            if foreign_keys_disabled:
                connection.execute("PRAGMA foreign_keys = ON")
