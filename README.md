# ChatPair Core

ChatPair is a local coordinator for two ordinary AI web-chat endpoints. The Core includes SQLite persistence, message routing, deterministic mock adapters, role/permission controls, bounded run state, configurable workflows, curated project memory, transcript/audit history, and an authenticated loopback control API with a minimal browser UI.

## Windows 10 setup

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[dev]"
pytest
```

Run the local control application (Windows PowerShell):

```powershell
.\scripts\start-local.ps1
```

The script generates a cryptographically random bearer token if `CHATPAIR_API_TOKEN` is not already set, prints it once in the terminal, and starts Uvicorn bound to `127.0.0.1:8000`. Keep the terminal open. Open `http://127.0.0.1:8000/` and paste the token into the UI. The UI keeps the token in tab memory only; it does not write it to browser storage. Stop the server with Ctrl+C.

Alternatively, set your own random token (minimum 32 characters) in `CHATPAIR_API_TOKEN` before starting Uvicorn. Do not expose this service through a public interface or reverse proxy. The application rejects non-loopback client connections and requires bearer authentication for all data/API operations. `/health` and the static UI shell are loopback-only and do not expose project data without authentication.

### Local control surface

- Projects: create and list projects.
- Participants: add Engineer and Customer participants; only the deterministic `mock` adapter is available.
- Runs: create runs, inspect state, initialize, start, pause, resume and stop through validated state transitions.
- Workflow: configure a JSON workflow, start it, provide required inputs, start tasks, submit evidence, review evidence as owner, request stage approval and advance stages.
- Messages: enqueue a project-scoped message and dispatch the next message through a deterministic MockAdapter. The mock returns one bounded ANSWER and does not connect to ChatGPT or any other provider.
- Decisions and memory: review pending owner decisions; propose, approve, reject and link project-memory sources.
- History: view run transcripts, project activity and filtered audit events with cursor pagination.

All `/api/*` routes require `Authorization: Bearer <token>`. Interactive API documentation is available at `http://127.0.0.1:8000/docs` while the local server is running.

## Persistence baseline

The current SQLite schema contains:

- `projects` — project identity and metadata.
- `participants` — project-scoped participant identity, role key, instructions and mock adapter configuration.
- `runs` — run status and handoff/timeout limits.
- `events` — append-only event history with actor, target, outcome, correlation and JSON payload fields.

Database migrations are versioned and applied automatically. Events cannot be updated or deleted through SQLite; run-scoped events must reference a run belonging to the same project. Project, participant, run, workflow, message, decision, memory, transcript, activity and audit operations are exposed through the authenticated loopback control API. The browser UI is intentionally minimal.

## Configuration

- `CHATPAIR_DATA_DIR`: data directory. Defaults to `%LOCALAPPDATA%\ChatPair` on Windows or `~/.local/share/chatpair` elsewhere.
- `CHATPAIR_DATABASE_PATH`: explicit SQLite file path; defaults to `chatpair.sqlite3` inside the data directory.
- `CHATPAIR_LOG_LEVEL`: Python logging level; defaults to `INFO`.
- `CHATPAIR_API_TOKEN`: bearer token required by all `/api/*` endpoints; minimum 32 characters. `scripts/start-local.ps1` generates an ephemeral token when unset.

No provider credentials or browser session data are stored. No live chat adapter, browser automation, model API, or local LLM is included.


## Adapter boundary

The implemented mock transport contract and its limitations are documented in [`ADAPTER_CONTRACT.md`](ADAPTER_CONTRACT.md). Only deterministic MockAdapter is available. Typed send, optional lifecycle and response-observation contracts, AdapterManager orchestration and the C7.4 capability registry are Core/mock infrastructure; live provider integration remains blocked by the authorization gate.
