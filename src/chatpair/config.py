"""Runtime configuration with environment-variable overrides."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def _default_data_dir() -> Path:
    if os.name == "nt":
        base = os.environ.get("LOCALAPPDATA")
        if base:
            return Path(base) / "ChatPair"
    return Path.home() / ".local" / "share" / "chatpair"


@dataclass(frozen=True, slots=True)
class Settings:
    data_dir: Path
    database_path: Path
    log_level: str = "INFO"
    api_token: str | None = None

    @classmethod
    def from_env(cls) -> "Settings":
        data_dir = Path(os.environ.get("CHATPAIR_DATA_DIR", _default_data_dir())).expanduser()
        database_path = Path(
            os.environ.get("CHATPAIR_DATABASE_PATH", data_dir / "chatpair.sqlite3")
        ).expanduser()
        log_level = os.environ.get("CHATPAIR_LOG_LEVEL", "INFO").upper()
        api_token = os.environ.get("CHATPAIR_API_TOKEN")
        return cls(
            data_dir=data_dir,
            database_path=database_path,
            log_level=log_level,
            api_token=api_token,
        )
