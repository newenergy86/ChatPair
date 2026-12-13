# ChatPair РІР‚вЂќ Project Status

**Last updated:** 2026-12-11
**Lifecycle:** Core implementation
**Overall status:** C1.1 through C7.14 verified against MockAdapter; C7.15 Permission Management API/UI in progress; live ordinary Chat-mode relay remains blocked pending an authorized integration path.

## Product objective РІР‚вЂќ owner-confirmed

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
- Roadmap updated with C1РІР‚вЂњC7 implementation phases.
- Core may be developed and tested against deterministic mock adapters.
- No live provider adapter is approved or implemented.
- Core implementation is maintained on incremental feature branches; the latest completed phase is `c7.7-response-polling-scheduler`. The `main` branch remains unchanged until an explicit integration decision.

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
- Verified migration 001 РІвЂ вЂ™ 002 preserves existing project records and repeated migration application is idempotent.
- No live adapters, provider integrations, or permission engine were added.

## C2.1 messaging status

- Added migration 003_messaging.sql with project/run/participant-scoped message records and a persisted FIFO queue.
- Added typed message envelope and controlled message/queue state enums; unknown message types are rejected by Python and SQLite.
- Added MessageRouter with enabled-participant validation, explicit recipient routing, correlation preservation and project/run-scoped idempotency.
- Added deterministic MockAdapter and verified the complete A в†’ B в†’ A exchange without manual transfer.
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


## C6.1 Minimal Local Control API/UI status

- Replaced the initial project-only FastAPI surface with an authenticated local control API covering project listing/creation, participant creation/listing, run creation/state transitions, workflow configuration and execution, task inputs/evidence/review/rework, stage approvals, human-decision queue, project memory lifecycle/source links, message queue, transcript, activity and audit retrieval.
- Every `/api/*` route requires a bearer token. Tokens shorter than 32 characters are rejected; comparisons use `hmac.compare_digest`. Owner-only actions derive the `human_owner` principal exclusively from the validated server-side token dependency. Request payloads cannot select or impersonate the owner role.
- Added loopback-client enforcement at the ASGI middleware. The API rejects non-loopback client addresses even if the server is accidentally bound beyond localhost. No CORS access is enabled. The static UI shell and health endpoint expose no project data without API authentication.
- Added `scripts/start-local.ps1`: generates an ephemeral cryptographically random token when not configured, prints it in the local terminal, and starts Uvicorn on `127.0.0.1:8000`. The browser UI holds the token in tab memory only and does not persist it to browser storage.
- Added a minimal browser UI for project/participant/run control, JSON workflow configuration, task start/evidence submission/owner review, stage advancement/approval, message enqueue and deterministic mock dispatch, decision resolution, project-memory proposal/approval/rejection, transcript, activity and audit viewing. Dynamic text is HTML-escaped before rendering.
- Added run-scoped mock dispatch to `MessageRouter` and `MessageRepository`; queue selection is filtered by project and run, so a control action cannot accidentally dispatch another project's pending message. The demo MockAdapter produces at most one ANSWER per initial non-ANSWER message, preventing an endless mock reply loop.
- Message enqueue API delegates to `MessageRouter`, retaining enabled-participant validation and idempotent retrieval. Run transitions still pass through `StateManager`; `HUMAN_REQUIRED` cannot be bypassed by the UI/API.
- Added 17 API tests covering auth, weak/missing tokens, loopback rejection, project/participant/run operations, state-gate protection, workflow and owner evidence review, stage approval resolution, decision queue, memory authority, transcript/activity/audit, idempotent enqueue and mock dispatch.
- Windows 10 / Python 3.14.6 verification: **131 pytest tests passed**; `compileall`, `git diff --check`, JavaScript `node --check`, PowerShell script parse and live Uvicorn HTTP smoke test passed.
- Live smoke verified `/health`, authenticated `/api/projects`, static UI HTTP 200 and unauthenticated API rejection HTTP 401.
- Implemented on branch `c6.1-local-control-api-ui`, based on `c5.1-memory-history-audit`; `main` remains unchanged.
- The mock dispatcher is a development/test facility only. It does not connect to ChatGPT, scrape web pages, use provider APIs or represent live adapter authorization.

## C7.1 Adapter Contract & Integration Readiness status

- Added `MessageAdapter` v1 Protocol with `send_message(message, idempotency_key) -> AdapterResult`; moved the protocol definition into the adapter package so Core and adapters share one contract.
- `MessageRouter` passes the persisted queue idempotency key unchanged to the selected adapter.
- `MockAdapter` deduplicates successful/partial submissions by key, rejects key reuse for a different message, and remembers ambiguous outcomes so repeating the same key cannot trigger a second simulated submission. Definite pre-submission failures remain distinguishable.
- Added contract tests for protocol conformance, typed success, duplicate-key behavior, key collision rejection, and ambiguous submission replay protection. Existing router tests cover failure classification, partial response suppression, unknown delivery pause and no blind retry.
- Added `ADAPTER_CONTRACT.md` defining the implemented v1 boundary, responsibilities, error semantics, tests and integration gate. Clarified in `CORE_SPEC.md` that lifecycle/status/response-observation methods remain conceptual and deferred; they are not falsely represented as implemented.
- Windows 10 / Python 3.14.6 verification: **136 pytest tests passed**; `compileall` and `git diff --check` passed.
- No live provider adapter, browser automation, paid API, local LLM or external service was added. `main` remains unchanged.

## Next action

**G1.3 - Supported/authorized integration research:** continue bounded research for a permitted connection method for two ordinary Chat-mode chats. The live integration gate remains closed until explicit authorization is established.


## C7.2.1 Adapter Lifecycle вЂ” implementation prepared

- Added the optional provider-neutral `AdapterLifecycle` protocol separately from the router's `MessageAdapter` send contract.
- Added typed `AdapterConnectionState` and `AdapterHealth` values, plus `AdapterConnectionError`.
- Implemented idempotent `connect()`, `disconnect()` and `health_check()` on `MockAdapter`.
- MockAdapter starts connected to preserve existing v1 dispatch behavior. A send attempted while disconnected fails before submission and does not enter the mock receive ledger.
- Added tests for protocol conformance, health snapshots, idempotent lifecycle calls, disconnected-send rejection and reconnect/send.
- Router lifecycle orchestration is intentionally not included in this increment; existing custom send-only adapters remain compatible.
- Code and documentation are on branch `c7.2-adapter-lifecycle`. Runtime tests have not yet been executed in this environment.

## Next action

**C7.2.1 verification:** run the focused messaging tests and full pytest suite on the Windows development environment. If they pass, record the results and proceed to C7.2.2 response-observation design.

## C7.2.1 Adapter Lifecycle вЂ” verified

- Implemented the optional `AdapterLifecycle` protocol separately from the router's `MessageAdapter` send contract.
- Added typed connection state, health snapshot and connection error; MockAdapter supports idempotent connect/disconnect and rejects sends before submission while disconnected.
- Windows verification on Python 3.13.0 / pytest 8.4.2: focused messaging suite **30 passed**; full suite **140 passed**; `compileall` passed; `git diff --check` passed.
- The initial default pytest temp/cache path failed with Windows WinError 5. Rerunning with a project-local `TEMP/TMP`, `--basetemp` and `-p no:cacheprovider` succeeded. This was an environment-path issue, not a test/code failure.
- Detailed evidence: `C7.2.1_VERIFICATION.md`.
- Implemented on branch `c7.2-adapter-lifecycle`; `main` remains unchanged.

## C7.2.2 Response Observation вЂ” verified

- Added optional `ResponseObserver` protocol with a non-blocking `get_response(message, idempotency_key)` call.
- Added typed response states `PENDING`, `COMPLETE`, `FAILED` and `UNKNOWN`, with validation preventing partial content from being exposed as a complete reply.
- MockAdapter supports deterministic pending-to-complete observation, stable repeated completion snapshots and permanently pending partial-response simulation. Polling does not resubmit the original message.
- MessageRouter polling orchestration remains deferred. Poll cadence, overall timeout, cancellation, persisted response-wait state and restart recovery remain Core responsibilities for a later increment.
- Windows 10 / Python 3.13.0 / pytest 8.4.2 verification: focused `tests/test_messaging.py` **36 passed**; full suite **146 passed**; `compileall src tests` passed; `git diff --check` passed.
- The verification used a project-local temporary directory, `--basetemp` and `-p no:cacheprovider`.
- Detailed command output was supplied by the owner in the project conversation.
- Implemented and verified on branch `c7.2-adapter-lifecycle`; `main` remains unchanged.
- No live provider transport, browser automation, paid API, local LLM, credentials or real chat session used. Live integration authorization gate remains unchanged.

## Next action

**C7.2.3 вЂ” Core response-wait orchestration:** design and implement the smallest bounded Core increment for polling cadence, response timeout, cancellation and persisted/recoverable wait state. Keep this separate from live-provider integration.


## C7.2.3 Core Response-Wait Orchestration вЂ” implementation prepared

- Added migration 009 with persistent `response_waits` records keyed by the original message ID and idempotency key. Records retain WAITING/terminal state, polling cadence/count, next-poll time, response deadline, completion/error and optional reply.
- Added `ResponseWaitManager`: idempotent wait lookup/creation, due-wait listing, one-shot non-blocking polling, deadline handling, cancellation, durable completion and safe run pause on FAILED/UNKNOWN/TIMED_OUT/CANCELLED. Delivery receipt and initial wait record are committed atomically by TurnController.
- Integrated MessageRouter: asynchronously delivered messages create a wait only when the adapter implements the optional `ResponseObserver`; router exposes one-shot polling and a bounded scheduler tick.
- COMPLETE replies are queued once using `reply:<message_id>`; polling never resubmits the original message.
- Restart recovery preserves WAITING records and pauses the run through the existing StateManager recovery path. Polling does not proceed while the run is paused; explicit owner resume is required.
- Added tests for cadence, reply forwarding/idempotency, timeout, cancellation and restart/resume behavior. Migration expectations updated to version 009.
- Runtime verification is pending on the Windows development environment. Do not mark C7.2.3 complete until the focused and full suites pass.
- MockAdapter only. Live integration authorization gate remains unchanged.

## C7.2.3 Core Response-Wait Orchestration вЂ” Windows verified

### Verification
- Windows 10 / Python 3.13.0 / pytest 8.4.2.
- Focused response-wait, messaging, migration and persistence tests: **52 passed** in 3.59 seconds.
- Full Windows test suite: **152 passed** in 7.20 seconds.
- `python -m compileall -q src tests`: passed.
- `git diff --check`: passed with no output.
- Pytest used a project-local temporary directory, `--basetemp` and `-p no:cacheprovider`.

### Conclusion
- C7.2.3 is implemented and verified on the Windows development environment.
- Persisted response waits, bounded polling, reply forwarding/idempotency, timeout, cancellation and restart/resume behavior pass the focused and full regression suites.
- No live provider transport or real ChatGPT session was used. The live integration authorization gate remains unchanged.
- `main` remains unchanged; work stays on `c7.2-adapter-lifecycle`.

## C7.3 Core Adapter Manager вЂ” Windows verified

- Added `AdapterManager` as a Core-level registry facade over participant adapter mappings.
- Lifecycle-aware adapters receive typed health checks; disconnected adapters are reconnected and verified before message submission or response observation.
- Explicit manager operations support connect, disconnect, single-adapter health checks and aggregate health snapshots.
- Connection/health failures raise `AdapterConnectionError`, classified as a definite pre-submission failure. Router records FAILED and pauses the run without calling `send_message()`.
- Send-only adapters remain compatible; the manager reports lifecycle support as false and does not invent a health state or invoke lifecycle methods.
- Integrated manager preparation into dispatch and response observation. No background scheduler, durable adapter registry, provider transport or live integration was added.
- Added focused tests for lifecycle health snapshots, reconnect, failed connection, invalid health data and send-only compatibility.
- Windows 10 / Python 3.13.0 / pytest 8.4.2 verification: focused adapter-manager/messaging/response-wait suite **48 passed**; full suite **158 passed**; `python -m compileall -q src tests` passed; `git diff --check` passed with no output.
- Tests ran with a project-local temporary directory, `--basetemp` and `-p no:cacheprovider` to avoid the previously observed Windows temp/cache permission issue.
- No live provider transport, browser automation, paid API, local LLM, credentials or real ChatGPT session used. Live integration gate remains unchanged.
- `main` remains unchanged; implementation and verification are on `c7.3-adapter-manager`.

### Conclusion
C7.3 is implemented and verified on the Windows development environment. Lifecycle-aware adapters are prepared safely before send/observation, failed pre-submit connection attempts do not submit messages, and legacy send-only adapters remain compatible.

### Next action
**G1.3 вЂ” bounded research for a supported/authorized integration path** for two ordinary Chat-mode chats. Keep the live integration gate closed unless explicit authorization and a supported send/receive mechanism are established.


## G1.3 вЂ” Supported/authorized integration research вЂ” blocker reaffirmed

### Research findings (2026-12-10)
- Reviewed the current EEA Terms of Use applicable to consumer ChatGPT use. They expressly prohibit automatically or programmatically extracting data or Output. This blocks DOM-based relay extensions and equivalent automated response extraction absent explicit authorization.
- Reviewed current custom MCP server availability. OpenAI documents custom MCP connections with write/modify tools for ChatGPT Business and Enterprise/Edu workspaces. This does not provide an eligible path for the current personal ChatGPT endpoint baseline, and the Work/Business route remains rejected by D-012.
- Reviewed event-triggered Scheduled Tasks. Current documented triggers are supported Gmail, Slack and GitHub events, and the tasks run in Work. They do not expose a general event bus between two ordinary ChatGPT conversations; Go accounts are not eligible to create event-triggered tasks.
- Shared conversation links are sharing/viewing mechanisms, not a documented programmatic send/receive interface for a live conversation.
- OpenAI API and API-hosted agent workflows are separate developer services, not a supported bridge into existing ordinary ChatGPT conversation sessions; adopting them would also violate the no-paid-model-provider-API constraint.
- The previously reviewed Two Chat Relay extension remains technically close but relies on DOM extraction and page-composer automation. No installation or live test was performed; technical feasibility is not authorization.

### Conclusion
- **No currently documented and authorized mechanism was identified** that can both send messages to and retrieve completed responses from two existing ordinary ChatGPT conversations while preserving the project's no-manual-copy and no-paid-model-API requirements.
- G1.3 is closed with the blocker reaffirmed, not with a working live integration.
- Do not install or run DOM-based relay extensions, inspect hidden endpoints, harvest credentials/session data, or automate ChatGPT UI extraction without explicit written authorization and a supported technical contract.
- The live integration gate remains closed. MockAdapter remains the only verified transport. C7.3 verification is unaffected.

### Next owner decision
- If desired, request written clarification/authorization from OpenAI Support for a narrowly scoped relay between two user-owned ordinary ChatGPT conversations, explicitly asking for a supported send method and a supported completed-response retrieval method. No request has been sent.
- Until a positive answer or a newly documented first-party capability appears, continue only mock-based Core work or pause integration work.


## C7.4 Transport Adapter Foundation вЂ” in progress

- Created feature branch `c7.4-transport-foundation` from `c7.3-adapter-manager`; `main` is unchanged.
- Added a typed in-memory `AdapterRegistry` with participant-scoped registration, lookup, unregister and structural capability discovery.
- Added explicit capability and requirement models for send, lifecycle and response observation.
- Integrated registry-backed capability inspection and fail-closed requirement validation into `AdapterManager`; the existing lifecycle orchestration contract remains intact.
- Added tests for two independent mock endpoint registrations, send-only compatibility, capability discovery, requirement rejection and unregister behavior.
- Not yet implemented: persisted non-secret endpoint configuration, adapter factory/creation lifecycle, and pre-run validation wiring from persisted participant settings.
- No live provider adapter, credentials, browser automation, model API, local LLM or manual-copy workflow was added.
- Runtime verification for C7.4 has not yet been performed; Windows pytest, compileall and `git diff --check` remain required before completion.


## C7.4 Transport Adapter Foundation вЂ” implementation status

- Added participant-scoped typed adapter registry and structural capability validation.
- Added migration 010 and persistence for non-secret participant adapter configuration; sensitive-looking fields and invalid JSON values are rejected.
- Added mock-only AdapterFactory with explicit builder registration and strict configuration validation. `mock` remains the only available persisted adapter type.
- Added `prepare_project_adapters` to load enabled participants, construct runtime adapters and validate declared capabilities before dispatch. Invalid or unmet requirements fail closed.
- Runtime adapter instances and connection state remain in memory; no credentials or session data are persisted.
- Final Windows verification after the factory/service increment: **194 passed**; `compileall` and `git diff --check` passed. One non-failing pytest cache permission warning remains.
- Implemented on `c7.4-transport-foundation`; `main` remains unchanged. G1.3 live ChatGPT integration remains blocked.


## C7.4 completion вЂ” Windows verified

- Adapter registry, non-secret participant configuration persistence, mock-only factory, and project-level capability preflight are implemented.
- Windows verification: **194 tests passed**, `compileall` passed, `git diff --check` passed. One non-failing `.pytest_cache` permission warning was reported.
- Completed on `c7.4-transport-foundation`; `main` remains unchanged.
- Proposed next increment: C7.5 Runtime Adapter Wiring вЂ” connect factory-built registry instances to MessageRouter and application lifecycle. This does not change the live integration blocker or add a live provider.


## C7.5 Runtime Adapter Wiring вЂ” COMPLETE, Windows verified

- Created branch `c7.5-runtime-adapter-wiring` from the verified C7.4 baseline; `main` remains unchanged.
- `AdapterManager` accepts and retains a shared `AdapterRegistry`, while preserving the legacy mapping constructor.
- `MessageRouter` retains a project registry and uses it for dispatch and response polling without per-call adapter mappings; legacy mapping calls remain supported.
- Local API caches one router/registry per project and rebuilds it lazily from persisted participant configuration after process restart. Participant creation invalidates the affected project cache.
- Factory-built MockAdapters preserve the deterministic mock reply used by the local UI. No live provider transport or ChatGPT UI automation was added.
- Added runtime-wiring tests for shared-registry dispatch, fail-closed missing registry, and reconstruction from persisted config.
- Windows verification: **197 pytest tests passed** in 14.90 seconds (Python 3.14.6 / pytest 8.4.2).
- `python -m compileall -q src tests`: passed. `git diff --check`: passed with no output.
- The only untracked item on the Windows checkout was the local test log `pytest_errors.txt`; it was not added to the repository.
- **Conclusion:** C7.5 is implemented and verified on Windows against MockAdapter. No live ChatGPT adapter, paid model API, browser automation, or external provider integration was added. The live integration authorization gate remains unchanged.


## C7.6 Response Polling Runtime Consistency вЂ” in progress

- Baseline review found that `MessageRouter.poll_due_responses()` constructed `AdapterManager(adapters)` inside the polling loop instead of using the router's retained manager. When called without a per-call mapping, this bypassed the C7.5 project-scoped runtime wiring and failed because `adapters` was `None`.
- Updated the method to resolve the manager once through `self._manager(adapters)` and reuse that manager across all due waits. This aligns batch polling with dispatch and single-wait polling while preserving explicit per-call mappings.
- Added a runtime integration test that dispatches through the persisted project registry, polls a due response twice without supplying a per-call mapping, confirms completion and one-time reply forwarding, and verifies the original send call count does not increase.
- Implementation is on `c7.6-response-polling-runtime`; Windows verification is pending.
- MockAdapter only. No live provider transport, browser automation, paid API or external service added. `main` remains unchanged.


## C7.6 Response Polling Runtime Consistency вЂ” Windows verification

- Fixed `MessageRouter.poll_due_responses()` to resolve the retained project-scoped `AdapterManager` once before processing due waits and reuse it for the bounded batch.
- Preserved compatibility with explicit per-call adapter mappings.
- Added a regression test covering polling through the retained project registry, PENDING-to-COMPLETE progression, exactly-once reply forwarding and no resubmission of the original message.
- Windows 10 / Python 3.14.6 / pytest 8.4.2: focused runtime-wiring and response-wait suite **10 passed**; full regression suite **198 passed** in 15.24 seconds.
- The supplied verification log confirms the test runs. `compileall`, `git diff --check`, branch name and working-tree status were not included in the supplied output and remain to be confirmed locally.
- MockAdapter only. No live ChatGPT adapter, browser automation, paid model API, local LLM, credentials or real ChatGPT session used. The live integration authorization gate remains unchanged; `main` remains unchanged.


## C7.7 Response Polling Scheduler вЂ” COMPLETE, Windows verified

- Added `ResponsePollingScheduler` with a single asyncio background task, a configurable positive interval, synchronous tick execution via `asyncio.to_thread`, exception isolation and clean asynchronous shutdown that waits for an active tick.
- Integrated the scheduler into the FastAPI application lifespan: startup recovery runs first, the scheduler starts before serving, and shutdown stops and awaits it.
- Added `poll_all_projects()`: project IDs are processed sequentially using the cached project routers; each scheduler tick processes at most 100 due responses across all projects. A failure in one project is logged and does not prevent processing the others.
- Added scheduler tests for repeated ticks, continued operation after a tick exception, shutdown waiting for an active tick, and invalid interval rejection. Added an API lifecycle test confirming the scheduler is running during application lifespan.
- The retry test was made deterministic with a `threading.Event` rather than a fixed short sleep; remote branch commit `33841c5` contains this correction.
- Windows 10 / Python 3.14.6 / pytest 8.4.2 verification on the synchronized branch `c7.7-response-polling-scheduler`: focused scheduler/API suite **7 passed**; full regression suite **206 passed** in 15.19 seconds; `python -m compileall -q src tests` passed; `git diff --check` passed.
- Full suite was run with `-p no:cacheprovider`; no test failures. A separate focused run reported a non-failing Windows `.pytest_cache` WinError 183 warning. This is a local cache-directory issue, not a test failure.
- Local branch synchronized to remote commit `33841c5`; fetch/pull reported `Already up to date`.
- MockAdapter only. No live ChatGPT adapter, browser automation, paid model API, local LLM, credentials or real ChatGPT session used. The live integration authorization gate remains unchanged.
- `main` remains unchanged; implementation and verification are on `c7.7-response-polling-scheduler`.

### Conclusion
C7.7 is implemented and verified on Windows. The application now runs a bounded background response-polling scheduler during its lifespan and shuts it down cleanly. Mock-based scheduler success does not establish live ChatGPT integration compatibility or authorization.

### Next action
Review and define the next bounded Core increment. Keep the live integration authorization gate closed unless both a supported technical mechanism and explicit authorization are established.


## C7.8 Startup Recovery Wiring вЂ” Windows verified

- Integrated StateManager.recover() into FastAPI startup after database migrations and before the response polling scheduler starts.
- Startup recovery converts in-flight SENDING messages to DELIVERY_UNKNOWN and pauses runs left in INITIALIZING or RUNNING. It does not replay uncertain sends.
- HUMAN_REQUIRED remains gated. Persisted response waits remain dormant while their run is paused and become eligible for polling only after explicit owner resume.
- Recovery is idempotent: a repeated call makes no further state changes and emits no duplicate recovery events.
- Added a lifespan-order test proving migrations в†’ recovery в†’ scheduler startup, plus coverage for INITIALIZING recovery and idempotence. Existing tests cover SENDING recovery, RUNNING pause, preservation of HUMAN_REQUIRED, and owner-resume polling behavior.
- Windows 10 / Python 3.14.6 / pytest 8.4.2 verification: focused suite **42 passed** in 5.63 seconds; full regression suite **208 passed** in 14.90 seconds.
- `python -m compileall -q src tests` and `git diff --check`: passed.
- Verification uses MockAdapter only. No live ChatGPT adapter, browser automation, paid model API, local LLM, credentials or real ChatGPT session was used. The live integration authorization gate remains unchanged.
- Implemented and verified on branch `c7.8-startup-recovery-wiring`; `main` remains unchanged.


## C7.9 Atomic Response Completion вЂ” COMPLETE, Windows verified

- Made terminal response-wait completion and reply forwarding one SQLite transaction. The transaction now includes the WAITING в†’ COMPLETE transition, response timer reset, RESPONSE_COMPLETED event, and insertion of the idempotent `reply:<message_id>` message and queue row.
- Added `MessageRepository.enqueue_in_transaction()` for callers that already own a transaction; the existing `enqueue()` API remains compatible and delegates to it.
- Added a rollback regression test that injects a SQLite trigger failure on reply queue insertion and verifies the wait remains WAITING, the run timer remains active, no completion event is written, and no reply message is persisted.
- Windows 10 / Python 3.14.6 / pytest 8.4.2: focused response-wait and messaging suite **43 passed** in 5.58 seconds; full regression suite **209 passed** in 15.78 seconds.
- `python -m compileall -q src tests` and `git diff --check`: passed.
- A first local test attempt exposed a missing source-message field reference in the new atomic enqueue path; corrected to use the original joined message context and reran both focused and full suites successfully.
- Tests used MockAdapter only. No live ChatGPT adapter, browser automation, paid model API, local LLM, credentials or real ChatGPT session was used. The live integration authorization gate remains unchanged.
- Implemented and verified on branch `c7.9-atomic-response-completion`; `main` remains unchanged.


## C7.10 Response Polling Concurrency Safety ? implementation and Windows verification

- Added migration `011_response_poll_claims.sql` with persisted `poll_claim_token` and `poll_claimed_at` fields plus a claim lookup index.
- `ResponseWaitManager.poll_once()` now acquires a per-wait claim in a short `BEGIN IMMEDIATE` transaction before calling the adapter. A concurrent poller returns the current wait without invoking the observer while another claim is active.
- Observer calls remain outside SQLite transactions. Final PENDING, COMPLETE, FAILED/UNKNOWN and exception handling paths are fenced by the claim token so stale results cannot overwrite cancellation or a newer state.
- PENDING increments the poll count and writes one pending event only when the caller still owns the claim. COMPLETE clears the claim in the same atomic transaction as the terminal state, run timer reset, completion event and reply enqueue.
- Owner cancellation clears the claim. Startup recovery clears persisted claims while pausing active runs; WAITING records remain available for polling only after explicit owner resume. This is crash recovery, not an expiring distributed lease; the current local application remains a single-process runtime.
- Added regression coverage for simultaneous pollers, exactly-once pending accounting, cancellation while an observer is in flight, late completion suppression, and startup claim cleanup. Updated migration-version expectations.
- Windows 10 / Python 3.14.6 / pytest 8.4.2: focused response-wait/state/API/scheduler suite **47 passed** in 5.68 seconds; full regression suite **213 passed** in 15.71 seconds.
- `python -m compileall -q src tests` and `git diff --check`: passed.
- Verification uses MockAdapter/test observers only. No live ChatGPT adapter, browser automation, paid model API, local LLM, credentials or real ChatGPT session was used. The live integration authorization gate remains unchanged.
- Implementation is on `c7.10-response-polling-concurrency-safety`; `main` remains unchanged. Pre-existing untracked `pytest_errors.txt` was left untouched.

### Conclusion
C7.10 implementation and Windows verification are complete. One active response-observation claim now owns each wait, and late results cannot overwrite a cancellation or terminal state. Mock-based concurrency tests do not establish live provider compatibility or authorization.


## C7.11 Response Deadline Concurrency Safety - implementation and Windows verification

- Added a deterministic regression test that blocks an in-flight COMPLETE observer, advances the test clock to the response deadline, and invokes a competing poller.
- Verified the deadline poll transitions the wait to TIMED_OUT while the original observer is still blocked.
- Verified the late COMPLETE result is ignored: no reply is persisted, the timeout event is written exactly once, the claim is cleared, and the run is PAUSED with its response timer cleared.
- No production-code change was necessary; the existing C7.10 timeout path already enforces the required ordering.
- Windows 10 / Python 3.14.6 / pytest 8.4.2: focused response-wait suite **12 passed**; full regression suite **214 passed** in 15.73 seconds. `python -m compileall -q src tests` and `git diff --check`: passed.
- Test uses only a deterministic in-process observer. No live adapter, browser automation, paid API, local LLM, credentials or real ChatGPT session was used. Live integration gate unchanged.
- Implemented on `c7.11-response-deadline-concurrency-safety`; `main` remains unchanged. Pre-existing untracked `pytest_errors.txt` remains untouched.


## C7.12 Polling Fairness and Scheduling - COMPLETE, Windows verification

- Replaced fixed project-order draining with rotating project order. The first project changes on each scheduler tick, preventing a permanent ordering advantage.
- Each round allocates a batch quota across the projects still to be visited in that round. If a project has fewer due waits or fails, unused capacity is redistributed in subsequent rounds while the total tick limit remains 100 completed observations.
- Kept polling batched rather than issuing one database/adapter-manager call per response. This preserves the existing bounded project-level polling interface while improving fairness.
- Added API-level regression tests proving balanced distribution across continuously busy projects, rotation of the first project between ticks, and redistribution of capacity when other projects are idle.
- Windows verification: API-focused suite **21 passed**. Full regression suite: **216 passed** in 15.97 seconds; `python -m compileall -q src tests` and `git diff --check` passed.
- Mock/test pollers only. No live adapter, browser automation, paid API, local LLM, credentials or real ChatGPT session was used. Live integration gate unchanged; `main` remains untouched.


## C7.13 Polling Migration Overhead - implementation and Windows verification

- Added an explicit `migrations_managed` mode to `MessageRouter` and `ResponseWaitManager`. The default remains `False`, preserving self-contained migration behavior for standalone callers and existing tests.
- The application runtime constructs project routers with `migrations_managed=True` only after the FastAPI lifespan has applied migrations and completed startup recovery.
- Managed adapter-registry preparation, router operations, and response-wait operations skip repeated `apply_migrations()` calls. This removes migration-table checks from first-time project runtime construction and from scheduler polling, due-wait lookup, message lookup, claim acquisition, and observer-result persistence.
- Removed the redundant `apply_migrations()` call from `poll_all_projects()`; startup migration remains authoritative. Request-scoped API database dependencies and non-runtime service entry points retain their existing migration behavior.
- Added regression assertions that fail if scheduler ticks or managed response polling invoke migrations, while preserving the existing standalone default behavior.
- No transaction, claim, deadline, recovery, fairness, adapter, or delivery semantics were changed. No migration file or schema version was added.
- Windows 10 / Python 3.14.6 / pytest 8.4.2: focused API/runtime/response-wait suite **38 passed**; full regression suite **217 passed** in 15.89 seconds.
- `python -m compileall -q src tests` and `git diff --check`: passed.
- Live integration remains blocked; verification uses MockAdapter only. `main` remains unchanged.


## C7.14 Participant Instructions UI - implementation and Windows verification

- Added authenticated owner API operation `PUT /api/projects/{project_id}/participants/{participant_id}/instructions` with a strict request model, a 10,000-character limit, project-scoped participant lookup, and fail-closed handling for participants outside the selected project.
- Added repository persistence for instruction updates, including `updated_at` refresh. New participant creation now accepts role instructions from the local UI.
- Updated the participant UI to display each participant's current instructions, edit them, save changes, and supply instructions during participant creation.
- Owner edits append `PARTICIPANT_INSTRUCTIONS_UPDATED` audit events. The participant-scoped runtime router cache is invalidated after changes; no permission or role capability is inferred from prompt text.
- Added API/UI regression tests for create/update/reload persistence, audit recording, project isolation, request validation, authentication and visible editing controls.
- Focused Windows API suite: **24 passed**. Full regression suite: **220 passed** in 18.20 seconds; `python -m compileall -q src tests` and `git diff --check` passed.
- Work is isolated on `c7.14-participant-instructions-ui`; `main` remains unchanged. Pre-existing untracked `pytest_errors.txt` remains untouched.


## C7.15 permission management API/UI status

- Implementation is in progress on `c7.15-permission-management-api-ui`; `main` remains unchanged.
- Added authenticated owner API routes to read the delegatable action catalog, list active grants for a project participant, issue exact action/scope grants, and revoke a grant only within its owning project.
- Grant requests reject extra fields, blank values, and overlength action/scope keys; the service continues to enforce the closed `DELEGATABLE_SENSITIVE_ACTIONS` catalog and human-owner-only boundary.
- Duplicate active grants return the existing grant without recording a duplicate `PERMISSION_GRANTED` event.
- Participant cards now expose controls to list, issue, and revoke active scoped grants using the authenticated API.
- Windows verification: focused permission + API suite **37 passed**; full regression suite **225 passed** in 27.50 seconds. `python -m compileall -q src tests` and `git diff --check` passed. Automated acceptance checks are complete; interactive browser smoke test remains.


## C8.1 Unified Conversation Interface - implementation in progress

- Created branch `c8.1-unified-conversation-ui` from the verified C7.15 baseline. `main` remains untouched.
- Replaced the crowded control dashboard with a single chronological conversation workspace: project/session navigation on the left, shared participant message timeline in the center, and secondary controls on the right.
- Added message composition, participant selection, queue dispatch, run state controls, transcript refresh, and collapsible Workflow/decisions/memory/audit/participant-instruction tools.
- Moved participant instruction editing into secondary settings. Removed permission grant controls from the primary UI; permission API/core remain intact and are frozen as a secondary capability pending a concrete use case.
- Extracted the UI to `src/chatpair/ui.html` and included it in package data.
- Message composition currently enqueues participant-to-participant messages through the existing API and MockAdapter path. It does not yet support an owner-originated message; that requires a dedicated owner message model/path and is tracked as C8.2. No live ChatGPT integration is claimed.
- Windows 10 / Python 3.14.6 / pytest 8.4.2: full suite **225 passed** in 24.27 seconds after updating UI contract tests.
- Manual browser smoke test is still required. Existing untracked `pytest_errors.txt` remains untouched.

## C8.1 - UI visual refinement (2026-12-13)

- Unified conversation UI visual pass implemented on `c8.1-unified-conversation-ui`.
- Added locally served happy-robot hero artwork for empty conversation states and refined the pastel blue/purple visual system, cards, controls, message bubbles, and responsive layout.
- Corrected local authentication bootstrap: persistent per-user token file, server-injected no-store bootstrap token, automatic connection, and connect/disconnect controls. The launcher no longer prints or copies the bearer token.
- Verification: **225 tests passed**; `git diff --check` passed; live HTTP checks for the UI and WebP artwork returned 200.
- Remaining acceptance item: inspect the actual browser rendering after Ctrl+F5 and adjust visual details based on the rendered result. No live external AI transport has been validated.
- Working tree changes are intentionally not committed or pushed yet.

### Visual pass 2 (2026-12-13)
- Desktop grid now uses the viewport more efficiently, with fixed side-panel width ranges and a flexible central conversation area; hero art is capped slightly smaller to keep the conversation dominant.
- Regression: **225 passed**; HTTP UI/image checks **200**; `git diff --check` passed.
- Visual acceptance is pending a fresh browser screenshot after hard refresh.

### Visual pass 3 (2026-12-13)
- Toolbar button labels are kept on one line with responsive font/padding adjustments; empty-state vertical spacing reduced.
- The low-resolution hero artwork remains a known visual defect; replace once a higher-resolution source asset is available.

### Visual pass 4 (2026-12-13)
- Session controls now use a two-column Start/Pause row and a full-width Stop action for improved readability on the left panel.
- Regression and HTTP smoke checks passed. High-resolution hero source still needed.

### Visual pass 5 (2026-12-13)
- Conversation messages now have clearer Engineer/Customer visual distinction, alignment, role tags, metadata hierarchy, and readable body styling.
- No message transport/API behavior changed. JavaScript syntax, full regression suite, and diff whitespace checks passed.
- Validate the rendered message cards using a session containing messages from both roles.

### Visual pass 6 — unified chronological activity (2026-12-13)
- The conversation feed now renders the existing `/projects/{project_id}/activity` endpoint scoped to the selected run. Messages, audit events, and decisions appear in one chronological stream.
- Added date dividers, separate event/decision cards, localized times, status colors, and expanded queue/activity counters.
- Verification: JavaScript syntax check passed; **225 tests passed** using a repository-local pytest temp directory. One non-fatal pytest cache warning remains due to an existing cache path.
- Browser acceptance with a session containing mixed activity is still pending.

### Visual pass 6 acceptance evidence (2026-12-13)
- Full suite: **225 passed**; one non-fatal pytest cache warning (existing `.pytest_cache` path / WinError 183).
- Live local API sample: 9 records (2 messages, 7 events, 0 decisions). UI render-function smoke test against live data plus a synthetic UI-only decision validated expected card counts, status badges, date grouping, and summary counters.
- Local UI HTTP 200. Browser screenshot-level visual acceptance remains pending.

### Visual pass 7 — activity history pagination (2026-12-13)
- Added client-side continuation through the existing cursor-paginated activity API; no backend changes. The feed appends subsequent pages and preserves date grouping/cumulative counters.
- Added "Показать следующие записи" control with loading and retry states.
- API cursor traversal verified: 9/9 records, 3 pages, no duplicates. UI harness verified 10/10 fixture records across 4 pages, date grouping, and summary counters.
- Full suite: **225 passed** (one non-fatal pytest cache warning). JS syntax, diff check, HTTP 200, served pagination code, and hero image HTTP 200 verified.
- Browser visual review remains pending.

### Visual pass 8 — composer layout correction (2026-12-13)
- Fixed missing closing `</div>` on `#feed`: composer is now a sibling of the scrollable activity feed, not nested inside it.
- Authenticated API checks for project/participants/runs/activity/decisions/memory returned HTTP 200; bootstrap token is injected (length checked without exposing value).
- Regression: **225 passed**; one non-fatal existing pytest cache warning. JS syntax and diff check passed.
- Browser screenshot showed top status `Ошибка`; API and token checks are healthy, but browser-side cause still needs confirmation after hard refresh.

### Visual pass 9 — DOM diagnostic guard (2026-12-13)
- Added explicit null checking to the DOM lookup helper so missing UI elements report their ID. This is diagnostic hardening; the exact absent element still needs to be identified from a fresh browser reproduction.
- JS syntax and diff checks passed; regression: **225 passed**.


## Visual pass 10 ? activity pager DOM fix (2026-12-13)
- Browser reproduction identified the exact missing node: `#loadMoreActivityBtn`. Root cause: `updateActivityPager()` used the strict required-element helper `$()` to look up an optional, dynamically created button before the first button existed. The diagnostic guard correctly exposed this misuse.
- Fixed the lookup to use `document.getElementById()`; the pager remains optional and is still removed/recreated as the API cursor requires.
- Validation on DESKTOP: full suite **225 passed** (one pre-existing Windows pytest cache warning); extracted inline JavaScript passed `node --check`; `git diff --check` passed.
- Next: restart local server, reload browser, select project `Test`, verify project/session loads without alert and pager appears only when more history exists.


## Visual pass 11 ? activity event status semantics (2026-12-13)
- Browser verification after the activity-pager fix: project `Test` and its paused session load successfully; chronological feed shows participant messages and system events.
- Screenshot review exposed misleading repeated `???????????` badges on `HANDOFF_STARTED` and `RESPONSE_COMPLETED`. The event `outcome` field records the run state, not the event's own completion state.
- UI now displays outcome badges only for decision records and `RUN_STATE_CHANGED` events; other system events retain their event name, description, actor, and timestamp without a misleading run-state badge. Added Russian label for `INITIALIZING`.
- Validation: full pytest suite, inline JavaScript syntax check, and `git diff --check`.
- Next: verify the rendered feed in the browser, then continue with visual hierarchy and responsive layout of activity cards.


## C8.2 - Owner-to-participant message path (COMPLETE - 2026-12-13)
- Added migration 012_owner_message_identity.sql and explicit sender_type to persisted message/handoff records. Existing participant rows are migrated as participant; owner rows use human_owner with sender_id=NULL.
- Added authenticated owner-message API and queue dispatch path. The owner can target any enabled participant; sender identity is not client-supplied. Existing participant-to-participant relay remains covered.
- Unified composer now selects an enabled recipient and submits an owner-originated TASK. Activity feed labels owner messages and replies distinctly.
- Regression verification: **229 passed**; focused authenticated API test passed; inline JavaScript syntax check and `git diff --check` passed.
- Windows 10 browser acceptance completed for both Owner -> Engineer A -> Owner and Owner -> Customer B -> Owner. Both paths showed owner message delivery, `HANDOFF_STARTED`, `RESPONSE_COMPLETED`, and `OWNER_REPLY_RECEIVED` with the correct participant identity.
- Run lifecycle UI now performs the required `CREATED -> INITIALIZING -> RUNNING` sequence; run list defaults to the newest run and owner messages are rejected unless the run is RUNNING.
- MockAdapter only. No live ChatGPT transport, paid API, browser extraction, or provider credentials were used. C8.2 is complete; next focus is automatic multi-agent orchestration rather than manual dispatch.


## C8.3 - Automated agent orchestration (implementation in progress)

### C8.3.1 - Automatic queue dispatch foundation
- Added a bounded background dispatch pass to the existing single-process response scheduler. Each tick observes due response completions first, then dispatches newly queued messages.
- Dispatch is limited to RUNNING runs through the existing router and turn controller; failed or ambiguous deliveries stop further dispatch for that run through existing fail-closed behavior.
- Work is capped at 100 dispatches per tick and project order rotates between ticks to avoid a single project's queue monopolizing the worker.
- The manual dispatch API/UI remains available for diagnostics and compatibility, but normal queued work no longer depends on a manual button press.
- Automated test verifies scheduler wiring and that an owner message is delivered with OWNER_REPLY_RECEIVED generated by the mock adapter.
- Windows regression suite: **229 passed**. MockAdapter only. No live ChatGPT transport, paid API, browser extraction, or provider credentials.
- Remaining C8.3 scope: role-aware orchestration protocol, automatic Engineer -> Customer review handoff, bounded rework routing, evidence/acceptance handling, and browser verification.


### C8.3.2 ? First-class orchestration system actor
- Added forward-only SQLite migration 013. Existing participant and owner messages/handoffs retain their identities; new system messages use sender_type=system and sender_id=NULL.
- Added MessageRouter.enqueue_system() with the same project/run validation, enabled-recipient check, idempotency and queue path as other senders.
- Synchronous and delayed adapter replies to system messages are recorded as SYSTEM_REPLY_RECEIVED events instead of being forwarded to a fabricated sender.
- Turn accounting and message models accept the explicit system actor; owner-only workflow permissions remain unchanged.
- Added regression coverage for system-originated delivery, handoff identity and reply capture.
- Windows full suite: 230 passed. MockAdapter only. The system actor is infrastructure, not an AI model and not semantic review.
- Next: connect Workflow task lifecycle to system messages, then implement bounded Engineer/Customer review and rework routing.

### C8.3.3 ? Workflow task dispatch bridge
- Implemented scheduler-driven conversion of assigned READY/REWORK workflow tasks into idempotent system-originated TASK messages.
- Dispatch is limited to enabled assignees, ACTIVE stages, RUNNING runs, and stages whose required inputs are present. Unassigned tasks remain untouched pending an explicit routing policy.
- Instructions include task/stage context and acceptance criteria. System reply audit payloads retain task/stage references for traceability, for both immediate and delayed responses.
- The bridge does not change task lifecycle state or treat a reply as evidence; evidence submission and owner verification remain separate gates.
- Focused tests: 53 passed. Full suite: 232 passed; compileall and diff check passed. One non-fatal pytest cache warning on Windows.
- Browser acceptance and a real semantic AI agent are not part of this substage. MockAdapter only.
