# ChatPair — Project Status

**Last updated:** 2026-12-09  
**Lifecycle:** Core implementation  
**Overall status:** C1.1 Foundation implemented and verified on Windows; live ordinary Chat-mode relay remains blocked pending an authorized integration path.

## Product objective — owner-confirmed

ChatPair coordinates **two ordinary ChatGPT conversations**, not locally hosted model agents.

- **Chat A:** Engineer, following Engineering Workflow.
- **Chat B:** Customer/owner simulator, limited to the source brief and explicitly delegated authority.
- ChatPair autonomously relays messages, detects completed replies through a supported method, enforces bounded turns/timeouts/stop, and stores transcript/history.
- Manual copy/paste is unacceptable.
- Paid model-provider APIs are not approved.
- A third independent Reviewer remains a future extension, outside MVP.

The product baseline is defined in `PROJECT_SPEC.md`. The Core implementation requirements are defined separately in `CORE_SPEC.md`.

## Core design status

- Consolidated technical specification created in `CORE_SPEC.md`.
- Architecture updated in `ARCHITECTURE.md`.
- Roadmap updated with C1–C7 implementation phases.
- Core may be developed and tested against deterministic mock adapters.
- No live provider adapter is approved or implemented.
- Core code is implemented on branch `c1.1-foundation`, installed in a Windows virtual environment, and verified with focused tests.

## C1.1 implementation status

- Python package, environment configuration, SQLite connection and numbered migrations implemented.
- Project repository/service layer and minimal FastAPI application added.
- Windows installation with Python 3.14.6 and `pip install -e ".[dev]"` succeeded.
- `pytest`: **3 passed**; `compileall`: passed.
- Windows create/close/reopen/reload smoke test: passed.
- Uvicorn startup and application lifespan initialization: passed.
- Wheel build: passed; verified `001_initial.sql` is included in the wheel.
- End-to-end HTTP endpoint and authorization behavior remain unverified.

## Next action

**C1.2 — Persistence models:** add participant, run and event persistence models/repositories, keeping the schema normalized and migrations backward-compatible.

## Verification record

- GitHub repository records inspected before this update.
- Core specification added and project architecture/roadmap/status prepared for mock-adapter development.
- C1.1 Windows verification completed on `DESKTOP-7DTJF0N`; see `BUILD_LOG.md`.
- No browser bridge installed or run; no credentials/session tokens accessed.
- No paid model-provider API used.
