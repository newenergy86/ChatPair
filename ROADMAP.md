# ChatPair вЂ” Roadmap

**Status:** Core specification recorded; Core implementation may proceed on mock adapters. Live ChatGPT integration remains blocked by the authorization gate.

## Product direction

ChatPair coordinates two ordinary ChatGPT conversations:
- Chat A вЂ” Engineer, following Engineering Workflow.
- Chat B вЂ” Customer/owner simulator with explicitly delegated authority.

Messages must pass autonomously; manual copy/paste is unacceptable. Paid model-provider APIs are not approved. Work chats, Business/Enterprise migration, and local model agents are not substitutes for the approved product.

## Current baseline

- Product requirements: `PROJECT_SPEC.md`.
- Core technical requirements: `CORE_SPEC.md`.
- Architecture: `ARCHITECTURE.md`.
- Decisions: D-010, D-012, D-013 in `DECISIONS.md`.

## Roadmap

| ID | Priority | Task | Exit criteria |
|---|---|---|---|
| G1.3 | P0 | Supported/authorized integration research for two ordinary Chat-mode chats | **COMPLETE — BLOCKED**: current official docs and EEA Terms reviewed; no supported/authorized send+receive path identified; blocker reaffirmed |
| C1.1 | P1 | Foundation implementation (branch `c1.1-foundation`) вЂ” **COMPLETE** | Windows install, 3 tests, create/reload smoke test, API startup and wheel contents verified |
| C1.2 | P1 | Persistence models and repositories вЂ” **COMPLETE** | Participants, runs and events persist/reload; migration upgrade, constraints and append-only event tests pass |
| C2.1 | P1 | Implement message envelope, queue and Message Router | **COMPLETE** ? deterministic A ? B ? A mock relay, FIFO queue, idempotency and safe ambiguous-delivery handling verified |
| C2.2 | P1 | Implement MockAdapter contract and fault simulation | **COMPLETE** ? typed delivery receipt; delay, timeout, definite failure, partial response and ambiguous-delivery behavior verified |
| C3.1 | P1 | Implement Role Manager and Permission Manager | **COMPLETE** - role and delegated-authority tests pass (36 total) |
| C3.2 | P1 | Implement HUMAN_REQUIRED decision queue | **COMPLETE** - requests persist, runs gate safely, owner decisions resolve and one-time approvals are consumed |
| C4.1 | P1 | Implement State Manager and Turn Controller | **COMPLETE** - transactional state transitions, bounded handoffs, response/run deadlines, cycle detection and restart recovery verified |
| C4.2 | P1 | Implement configurable Workflow Engine | **COMPLETE** - per-run stages, assigned tasks, required inputs, verified evidence, rework and owner approval gates tested |
| C5.1 | P1 | Implement Project Memory, History Manager and Audit Log | **COMPLETE** - approved/proposed memory, source provenance, immutable transcript, cursor-paginated activity and audit tests pass |
| C6.1 | P2 | Add minimal local control API/UI | **COMPLETE** - authenticated loopback UI/API controls projects, participants, runs, workflow, memory, decisions, history and deterministic mock message relay |
| C7.1 | P0 | Verify adapter contract and integration readiness | **COMPLETE** - v1 typed send contract, idempotency propagation and mock contract tests pass; live gate unchanged |
| C7.2.1 | P1 | Implement adapter lifecycle contract and MockAdapter behavior | **COMPLETE** - typed connect/disconnect/health check; Windows full suite (140) and focused suite (30) pass |
| C7.2.2 | P1 | Define response observation and asynchronous waiting boundary | **COMPLETE** - typed PENDING/COMPLETE/FAILED/UNKNOWN snapshots; optional non-blocking observer; deterministic mock polling; focused suite (36) and full suite (146) pass |
| C7.2.3 | P1 | Core response-wait orchestration | **COMPLETE** - persistent wait records, bounded polling, timeout, cancellation, idempotent reply forwarding and restart recovery; Windows focused suite (52) and full suite (152) pass |
| C7.3 | P1 | Core Adapter Manager orchestration | **COMPLETE** - adapter registry facade, lifecycle health checks, safe reconnect before send/observation, definite pre-submit failure handling and send-only compatibility; Windows focused suite (48) and full suite (158) pass |
| C7.4 | P1 | Transport Adapter Foundation | **COMPLETE — Windows verification: 194 passed** — typed registry, persisted non-secret config, mock-only factory, project adapter preparation and fail-closed capability preflight implemented |
| C7.5 | P1 | Runtime Adapter Wiring | **COMPLETE — Windows verification: 197 passed** — shared project-scoped registry, retained router manager, lazy project runtime cache and restart reconstruction verified |
| C7.6 | P1 | Response Polling Runtime Consistency | **COMPLETE — Windows verification: focused 10 passed; full suite 198 passed** — due polling reuses the retained project registry, preserves per-call compatibility, forwards one reply once and never resubmits the original message |
| C7.7 | P1 | Response Polling Scheduler | **COMPLETE — Windows verification: focused 7 passed; full suite 206 passed** — application-lifespan scheduler polls projects sequentially, uses a single background task, bounds each tick to 100 responses, and stops cleanly |
| C7.8 | P1 | Startup Recovery Wiring | **COMPLETE — Windows verification: focused 42 passed; full suite 208 passed** — startup applies migrations, recovers in-flight delivery/active run state, then starts polling; INITIALIZING recovery is covered and idempotent |
| C7.9 | P1 | Atomic Response Completion | **COMPLETE — Windows verification: focused 43 passed; full suite 209 passed** — response-wait completion, run timer reset, audit event and idempotent reply enqueue commit atomically; rollback regression covered |
| C7.10 | P1 | Response Polling Concurrency Safety | **COMPLETE ? Windows verification: focused 47 passed; full suite 213 passed** ? atomically claim each due wait, fence stale observer results, release claims on completion/cancellation/failure, and clear claims during startup recovery |
| C7.11 | P1 | Response Deadline Concurrency Safety | **COMPLETE** - deadline wins over an in-flight observer result; late completion is ignored and timeout side effects occur once |
| C7.12 | P1 | Polling Fairness and Scheduling | **COMPLETE - Windows verified** - bounded 100-response tick uses rotating project order and fair per-round batch quotas; idle/failed project capacity is redistributed |
| C7.13 | P1 | Polling Migration Overhead | **COMPLETE - Windows verified** - startup owns schema migration for the application runtime; scheduler and managed router/response-wait polling paths do not rerun migrations; standalone managers retain safe migration behavior |
| C7.14 | P1 | Participant Instructions UI | **COMPLETE** - create, view, edit and persist role instructions through the authenticated local UI/API; audit owner edits; enforce project scoping and input bounds |
| C7.15 | P1 | Permission Management API/UI | **FROZEN / DEPRIORITIZED** - API and core remain preserved; permission UI is removed from the primary conversation surface until a concrete project operation requires delegated authority |
| C8.1 | P0 | Unified conversation interface | **COMPLETE — Windows/browser verified** - unified chronological activity feed (messages, audit events, decisions), project/run controls, composer, queue visibility, secondary tools, cursor pagination, local authentication bootstrap and responsive UI; existing APIs and mock-only boundary preserved |
| C8.2 | P0 | Owner-to-participant message path and conversation UX | **COMPLETE - Windows/browser verified** - authenticated human-owner messages to enabled Engineer/Customer participants, mock queue dispatch, participant replies returned to owner; 229 tests pass; mock-only boundary preserved |
| C8.3 | P0 | Automated agent orchestration | IMPLEMENTATION IN PROGRESS - background queue dispatch, explicit system actor identity, and scheduler-driven Workflow task dispatch/response traceability are implemented; next implement bounded role-aware review/rework routing and evidence handoff; MockAdapter only |
| G4.1 | P0 | Validate live MVP relay when and only when integration is authorized | At least 10 alternating handoffs, no manual transfer, no paid model API |
| G5.1 | P2 | Evaluate third independent Reviewer | Separate proposal and explicit owner approval |

## Execution rules

- Preserve ordinary ChatGPT chats as the MVP endpoints.
- No manual message transfer and no paid model-provider API.
- No browser/UI automation that programmatically extracts ChatGPT Output absent explicit authorization.
- Do not use Work chats, Business/Enterprise migration, local model agents, or Ollama as substitutes.
- Core may be developed and tested using deterministic mock adapters while the live integration gate remains closed.
- Mock-adapter success does not prove live provider compatibility or permission.
- No Shell Runner or arbitrary OS command execution.
- Prefer reuse; custom code only where a documented gap exists.
- Each task has a bounded effort and explicit exit criteria.
- Only the owner approves material changes to scope, architecture baseline or acceptance criteria.

## Current next task

**Current: C8.3 - Automated agent orchestration.** The application scheduler polls completed responses and automatically dispatches queued messages for RUNNING runs, with a bounded 100-message tick and fair project rotation. System-originated messages now have a distinct sender identity and response audit event, without impersonating the owner or a participant. Workflow tasks now enter this path automatically when assigned, ready, in an active stage, and all required inputs are present; system replies retain task/stage references. Next implement bounded role-aware review/rework routing. MockAdapter only; live integration remains gated. C7.15 permission management is preserved in the API/core but frozen as a secondary capability.

### C8.3.3 ? Workflow task dispatch bridge (IMPLEMENTED; browser acceptance pending)
- Scheduler automatically converts eligible assigned workflow tasks into idempotent system-originated TASK messages.
- Eligibility requires RUNNING run, ACTIVE stage, READY/REWORK task, enabled assigned participant, and all required stage inputs. Unassigned tasks are deliberately skipped.
- Task instructions include objective, description, acceptance criteria, and a clear statement that a reply is not accepted evidence.
- Immediate and delayed system reply audit events retain workflow task/stage IDs.
- Windows regression: 232 passed. MockAdapter only; no semantic AI execution, automatic evidence acceptance, or automatic rework decisions.
- Next: bounded role-aware review/rework routing with explicit evidence and owner gates.
