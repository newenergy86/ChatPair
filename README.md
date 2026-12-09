# ChatPair Core

Initial Python foundation for the ChatPair coordinator. The current increment contains configuration, SQLite persistence, versioned SQL migrations, minimal project operations, a small FastAPI surface, and focused tests.

## Windows 10 setup

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[dev]"
pytest
```

Run the local API:

```powershell
$env:CHATPAIR_API_TOKEN = "replace-with-a-long-random-token"
uvicorn chatpair.main:app --host 127.0.0.1 --port 8000
```

The API binds to loopback in the documented command. `GET /health`, `POST /projects`, and `GET /projects/{project_id}` are available. Set `CHATPAIR_API_TOKEN` before using state-changing endpoints; `POST /projects` requires `Authorization: Bearer <token>`.

## Configuration

- `CHATPAIR_DATA_DIR`: data directory. Defaults to `%LOCALAPPDATA%\ChatPair` on Windows or `~/.local/share/chatpair` elsewhere.
- `CHATPAIR_DATABASE_PATH`: explicit SQLite file path; defaults to `chatpair.sqlite3` inside the data directory.
- `CHATPAIR_LOG_LEVEL`: Python logging level; defaults to `INFO`.
- `CHATPAIR_API_TOKEN`: bearer token required by state-changing API endpoints.

No provider credentials or browser session data are stored. No live chat adapter, browser automation, model API, or local LLM is included.
