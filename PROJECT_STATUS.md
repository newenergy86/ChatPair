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
- API HTTP endpoint/auth behavior has not yet been verified end-to-end.

## Reusable audit findings

**Two-Chat Relay:** reuse sequential queueing, message identity, delivery confirmation, bounded handoffs, diagnostics, and fail-closed handling of ambiguous delivery. Do not use DOM extraction/submission without explicit authorization.

**Project Relay:** reuse SQLite-backed state, state machines, event history, role separation, structured protocol, project memory, watchdog/recovery concepts. Do not reuse Bash Runner, Shell Guard, or arbitrary OS command execution.

## Current hard constraints

- Exactly two ordinary ChatGPT chats in MVP.
- Autonomous message exchange; no manual copying.
- No paid model-provider API.
- No Work-chat / Business / Enterprise/Edu migration (D-012).
- No local model substitution or Ollama dependency.
- No unauthorized programmatic extraction of ChatGPT Output.
- No arbitrary command execution from chat output.
- Human owner retains final authority over material scope, budget, architecture, safety and external-action decisions.

## Integration blocker

No supported/authorized method has been identified for autonomous message exchange between two ordinary Chat-mode conversations under the current constraints. This remains a separate research task (G1.3). Core implementation must use mock adapters until the integration gate is cleared.

## C1.1 implementation status

- Python package, configuration, SQLite connection, numbered migration runner, initial project schema, repository/service layer, minimal FastAPI endpoints, and focused tests are implemented on branch `c1.1-foundation`.
- Isolated verification: 3 pytest tests passed; bytecode compilation and create/reload smoke test passed.
- Target Windows 10 runtime verification remains pending because the registered desktop device was offline during implementation.
- `POST /projects` requires `CHATPAIR_API_TOKEN`; the API should be run on loopback only.

## Next action

**C1.1-WIN — Windows verification:** install the project in a Windows 10 virtual environment, run `pytest`, start the local API, and verify project creation/reload. Then proceed to C1.2.

## Verification record

- GitHub repository records inspected before this update.
- Core specification added and project architecture/roadmap/status prepared for mock-adapter development.
- C1.1 Windows verification completed on `DESKTOP-7DTJF0N`; see `BUILD_LOG.md`.
- No browser bridge installed or run; no credentials/session tokens accessed.
- No paid model-provider API used.
