# ChatPair вЂ” Project Status

**Last updated:** 2026-12-09  
**Lifecycle:** Core implementation  
**Overall status:** C1.1, C1.2, C2.1, C2.2, C3.1, C3.2, C4.1, C4.2 and C5.1 implemented and verified on Windows; live ordinary Chat-mode relay remains blocked pending an authorized integration path.

## Product objective вЂ” owner-confirmed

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
- Roadmap updated with C1вЂ“C7 implementation phases.
- Core may be developed and tested against deterministic mock adapters.
- No live provider adapter is approved or implemented.
- Core code is implemented on branch `c1.2-persistence` (based on `c1.1-foundation`), installed in a Windows virtual environment, and verified with focused tests.

## C1.1 implementation status

- Python package, environment configuration, SQLite connection and numbered migrations implemented.
- Project repository/service layer and minimal FastAPI application added.
- Windows installation with Python 3.14.6 and `pip install -e ".[dev]"` succeeded.
- `pytest`: **3 passed**; `compileall`: passed.
- Windows create/close/reopen/reload smoke test: passed.
- Uvicorn startup and application lifespan initialization: passed.
- Wheel build: passed; verified `001_initial.sql` is included in the wheel.
- End-to-end HTTP endpoint and authorization behavior remain unverified.

## C1.2 persistence status

- Added migration `002_participants_runs_events.sql` without modifying the already-applied initial migration.
- Added participant, run and event data models plus dedicated repositories and service operations.
- Participant records persist project-scoped keys, display names, role keys, instructions, enabled state and mock adapter type.
- Run records persist state and bounded execution settings; new runs start in `CREATED`.
- Event records retain actor/target/outcome/reason/correlation metadata and JSON payloads.
- Events are append-only at the SQLite layer; foreign keys prevent cross-project run/event associations.
- Windows verification: **12 pytest tests passed**; `compileall` passed.
- Verified migration 001 в†’ 002 preserves existing project records and repeated migration application is idempotent.
- No live adapters, provider integrations, or permission engine were added.

## C2.1 messaging status

- Added migration 003_messaging.sql with project/run/participant-scoped message records and a persisted FIFO queue.
- Added typed message envelope and controlled message/queue state enums; unknown message types are rejected by Python and SQLite.
- Added MessageRouter with enabled-participant validation, explicit recipient routing, correlation preservation and project/run-scoped idempotency.
- Added deterministic MockAdapter and verified the complete A → B → A exchange without manual transfer.
- Ambiguous delivery becomes DELIVERY_UNKNOWN and is not automatically retried.
- Windows verification: 19 pytest tests passed; compileall passed.
- No live provider adapter or browser integration was implemented.

## C2.2 adapter contract status

- Added a provider-neutral adapter protocol with typed delivery outcomes and result validation.
- Added explicit distinction between confirmed delivery, definite pre-submission failure, and unknown submission outcome.
- MockAdapter now supports deterministic success, injected delay, timeout, definite failure, partial response and ambiguous-delivery scenarios.
- Router only forwards a response when the adapter marks it complete; partial response content is not treated as a completed ANSWER.
- Unclassified adapter exceptions and invalid adapter results are conservatively recorded as DELIVERY_UNKNOWN to prevent unsafe blind retries.
- Windows verification: **28 pytest tests passed**; compileall passed.
- No live provider adapter, browser integration or external service was used.

## C3.1 role and permission status

- Added role definitions for Engineer, Customer and Human Owner. Reviewer remains future scope.
- Added a deterministic permission policy with ALLOW, DENY and HUMAN_REQUIRED results.
- Customer authority is limited to source-brief answers, clarification, delegated choices and review against the brief. Engineer authority is limited to analysis, proposals, questions, in-scope execution and reporting.
- Sensitive changes require an exact, persisted, revocable owner-issued grant scoped to the specific action and scope key. Project objective/scope, acceptance criteria, permission changes and external actions remain human-owner-only.
- Permission checks and grant/revoke operations are recorded in the append-only event log with rationale and correlation metadata.
- Migration 004 adds permission grants without changing previous migrations.
- Windows 10 / Python 3.14.6 verification: **36 pytest tests passed**; compileall and git diff checks passed.
- Implemented on branch `c3.1-roles-permissions`; `main` remains unchanged.

## C3.2 human decision queue status

- Added migration 005 and persistent human decision requests with exact action/scope, requester, reason, structured context, idempotency and resolution metadata.
- Submitting a request moves a RUNNING or PAUSED run to HUMAN_REQUIRED. Multiple pending requests keep it gated.
- Approval restores the prior state only when all requests are resolved and none was rejected. Rejection leaves the run PAUSED.
- Approval is a one-time authorization for the exact run, requester, action and scope; PermissionManager consumes it on the next matching check. It is not a reusable grant.
- Requests and resolutions are audited. Duplicate submissions do not duplicate requests or request events.
- Windows 10 / Python 3.14.6 verification: **56 pytest tests passed**; compileall and diff checks passed.
- Implemented on branch `c3.2-human-required-queue`; `main` remains unchanged.

## C4.1 State Manager and Turn Controller status

- Added migration 006 with persistent handoff count, response-wait timestamps and a per-run handoff ledger for correlation-scoped cycle detection.
- Added StateManager with an explicit transition matrix, compare-and-set state updates, transactional append-only transition events, pause/resume/stop controls and terminal-state enforcement.
- The generic StateManager cannot resume or otherwise release `HUMAN_REQUIRED`; the owner may still stop a gated run. The gate remains owned by the C3.2 human-decision workflow.
- Added TurnController with atomic handoff accounting, maximum handoff enforcement, response timeout and total run-duration enforcement.
- Integrated the controller into MessageRouter: queued messages are dispatched only for RUNNING runs; unknown delivery and definite send failures pause the run; exceeded handoff/cycle limits prevent the next send.
- Repeated directed handoff edges under the same correlation ID pause the run as a cycle. Distinct correlations remain independent.
- Restart recovery converts in-flight `SENDING` messages to `DELIVERY_UNKNOWN`, pauses active runs and leaves HUMAN_REQUIRED runs gated. No ambiguous send is replayed.
- Windows 10 / Python 3.14.6 verification: **70 pytest tests passed**; compileall and diff checks passed.
- Implemented on branch `c4.1-state-turn-controller`; `main` remains unchanged.

## C4.2 Configurable Workflow Engine status

- Added migration 007 with per-run workflow stages, tasks, acceptance criteria, stage inputs and evidence records. Composite foreign keys keep every record within its project/run/task scope.
- Added `WorkflowEngine`, `WorkflowRepository` and typed workflow models. A workflow is configured once before run execution and is persisted independently for each run.
- Stages define an objective, required input keys, ordered tasks, an optional owner-approval gate and an allowed next-stage transition. The MVP progression is sequential; arbitrary branching and parallel stages are not implemented.
- Tasks can be assigned only to enabled project participants with the Engineer execution capability. Runtime task execution and evidence submission are checked through the existing PermissionManager; Customer cannot execute engineering tasks.
- Required stage inputs must be recorded before a task can start. Tasks move through READY, IN_PROGRESS, REWORK and COMPLETED states.
- Every task must define at least one required acceptance criterion. Evidence is stored with submitter, type, content and timestamps; only the trusted human-owner context can verify or reject it. A task completes only when all required criteria have verified evidence.
- Rejected evidence returns a task to REWORK. The owner can also return a completed task for rework; previous verified evidence is marked SUPERSEDED, preserving provenance.
- Stages advance only when all tasks are complete. Optional owner approval is routed through the existing C3.2 HUMAN_REQUIRED decision queue. Rejection pauses the run and allows an explicit rework/reapproval cycle. If other decisions keep the run gated, approved stage finalization waits until the run is RUNNING again.
- Final stage completion moves the run to COMPLETED. Workflow state changes and their audit events are transactional; events record participant or human-owner actor provenance where applicable.
- Windows 10 / Python 3.14.6 verification: **94 pytest tests passed**; compileall and diff checks passed.
- Implemented on branch `c4.2-workflow-engine`; `main` remains unchanged.

## C5.1 Project Memory, History Manager and Audit Log status

- Added migration 008 with curated project memory entries and source links. Memory content and provenance fields are immutable; entries are retained and move only through PROPOSED ? APPROVED/REJECTED and APPROVED ? SUPERSEDED transitions.
- Added `ProjectMemoryService` and repository. Proposed memory is excluded from approved context. Only the trusted human-owner context may approve/reject. One approved value per project/category/key is enforced; replacing it requires an explicit reference to the exact approved entry being superseded.
- Approval, rejection, supersession and source-link changes are audited in the same SQLite transaction as the memory change. Old approved records retain their original approver and approval timestamp after supersession.
- Memory entries record author, source type/ID, category, key, structured content and timestamps. Sources can be messages, events, human-decision requests or manual owner input. Source IDs are validated within the project; additional source links are supported.
- Added `HistoryManager`: chronological run transcript with message delivery state and cursor pagination, plus unified project/run activity combining immutable messages, append-only events and decision records. History is read-only and project/run scoped.
- Added `AuditLog` facade with append-only event recording and cursor-paginated filtering by run, event type, actor and correlation ID. Existing append-only event triggers remain the audit source of truth.
- Migration 008 also makes message envelopes immutable and retained; delivery state remains separately mutable in `message_queue`.
- Restart tests verify approved memory and transcript/activity records are persisted in SQLite. Audit and memory rollback tests verify that failed audit writes do not leave partial memory changes.
- Windows 10 / Python 3.14.6 verification: **114 pytest tests passed**; compileall and diff checks passed.
- Implemented on branch `c5.1-memory-history-audit`; `main` remains unchanged.

## Next action

**C6.1 - Minimal local control API/UI:** expose project, participant, run, workflow, memory, transcript, audit and human-decision controls through the loopback-only local interface. Bind owner-only operations to actual local authentication before enabling approvals.
