# ChatPair â€” Build Log

## 2026-12-07 â€” G0 initiation

### Repository inspection
- Confirmed repository `newenergy86/ChatPair` exists, is private, and was empty before initialization.
- Confirmed the connected GitHub integration has administrative/push access.

### Workflow sources inspected
- Engineering-Workflow-Skill and canonical Engineering-Workflow were inspected; both reported version 0.1.0-draft at that time.

### Work performed
- Prepared initial project records: README, AGENTS, PROJECT_SPEC, ARCHITECTURE, ROADMAP, RESEARCH, DECISIONS, BUILD_LOG, PROJECT_STATUS.
- No code, dependencies, browser automation, candidate installation, or runtime tests performed.

## 2026-12-07 â€” G1 hosted-chat bridge and policy research

### Candidates inspected
- R-01: OLmatter/chatgpt-bridge.
- R-02: jeffrey-nz/browser-ai-bridge.

### Findings
- Both candidates technically bridge browser chats but programmatically extract ChatGPT Output.
- Current published OpenAI terms prohibit automatic/programmatic extraction of data or Output.
- Initial Qwen and DeepSeek terms screening also found explicit automation/extraction restrictions. Third-party Gemini automation permission was not established.
- Reviewed first-party ChatGPT group chats, Projects, Scheduled Tasks, and Workspace Agents/Team Tasks; no supported personal consumer autonomous two-chat relay was identified.

### Decision / work not performed
- Rejected R-01 and R-02 for unattended ChatGPT response extraction absent explicit authorization.
- No repositories cloned or installed; no code executed; no browser session opened; no credentials or tokens inspected; no Windows runtime tests performed.
- Manual copy/paste was not accepted as an MVP solution.

## 2026-12-07 â€” Owner confirms autonomous local/self-hosted direction

### Owner clarification
- The owner explicitly confirmed that manual copying is unacceptable because it defeats ChatPair's purpose.
- The project direction is autonomy-first: preserve autonomous message exchange and no paid model-provider API.

### Documentation updates
- Updated PROJECT_STATUS, PROJECT_SPEC, ROADMAP, DECISIONS, and ARCHITECTURE to make local/self-hosted autonomous agents the primary research path.
- Added D-006 (no manual handoff) and D-007 (local/self-hosted primary direction).
- Set the next task to ready-made local agent platform discovery and hardware feasibility evaluation.

### Not performed
- No local runtime, model, agent framework, or UI has been selected, installed, or benchmarked.
- No custom code has been written.
- No paid model API has been used.

### Next task
- G1.2: discover ready-made local/self-hosted platforms for two autonomous role-configured agents. Evaluate against Windows 10 and the known target PC (Xeon E5-2670 v3, 16 GB RAM, Radeon RX 6600).

## 2026-12-07 â€” G1 local orchestration platform discovery

### Candidates reviewed
- n8n: self-hosted Agent Builder, Message an Agent node/tool, Ollama integration, Sustainable Use License.
- AgentLoop: local multi-agent web application with Ollama support.
- Open Multi-Agent (OMA): self-hosted TypeScript multi-agent runtime supporting Ollama-compatible local endpoints.
- Open WebUI: local model UI with parent-to-subagent delegation.
- Flowise Agentflow V2: supervisor/worker multi-agent workflows and Ollama integration.

### Findings
- n8n is the strongest first candidate based on explicit agent-to-agent messaging and persistent sessions. Its new Agents feature is in Preview; self-hosted support is documented from v2.32.3.
- AgentLoop is a direct local-first candidate but has low public adoption signals at inspection (0 stars, 0 forks).
- OMA is a framework with a scaffolded dashboard, not yet proven as a drop-in platform for ChatPair.
- Open WebUI's sub-agent mechanism is parent/child delegation, not reciprocal peer-agent exchange.
- Flowise's upstream repository was archived 2026-08-13 and is excluded despite strong feature fit.
- Ollama officially supports Windows 10 22H2+; official Windows ROCm support does not list RX 6600. Vulkan is the likely first acceleration path, with CPU fallback to be measured.

### Not performed
- No candidate was cloned, installed, or executed.
- No local model downloaded or benchmarked.
- No Windows build/version or GPU backend was checked on the actual PC.
- No candidate has been adopted.

### Next task
- Verify n8n's local Ollama path and agent-to-agent semantics; compare with AgentLoop install/security/maturity. Select one candidate for a bounded smoke test.

## 2026-12-08 â€” Client hardware independence constraint

### Owner clarification
- The owner rejected reliance on the current PC's resources for Ollama/model inference because ChatPair must also be usable from another, potentially weak PC.

### Project impact
- Added D-008: client hardware independence.
- Clarified that the client must be lightweight and that model inference/coordinator services must be separated from the client.
- The current workstation is optional development/benchmark hardware, not a required production host.
- n8n remains a candidate component; Ollama is not approved as a client-local dependency. A dedicated/remote inference host may be researched, but hosting and recurring costs are not approved.

### Not performed
- No hosting provider selected or provisioned.
- No model runtime installed or benchmarked.
- No architecture baseline beyond the client/compute separation constraint has been selected.


## 2026-12-08 â€” Correction: restore original ChatGPT-chat product scope

### Owner clarification
- The owner pointed out that ChatPair was intended to use two ordinary ChatGPT chats, not generic local/self-hosted agents.
- The previous local-agent direction (n8n + Ollama, AgentLoop, OMA) was an unauthorized product-scope drift. The owner did not approve replacing ChatGPT chats with local models.

### Correction performed
- Restored the two ordinary ChatGPT conversations as the explicit MVP endpoints in README, PROJECT_SPEC, ARCHITECTURE, ROADMAP, and PROJECT_STATUS.
- Added D-010 to DECISIONS.md to preserve the original product premise.
- Updated AGENTS.md to prohibit silent substitution with local/self-hosted model agents.
- Reclassified the local-agent platform scan as historical/out-of-scope research, not the active implementation direction.
- The client/compute separation remains relevant only to ChatPair's own coordinator/UI; it does not imply hosting model inference.

### Current blocker
- No supported/authorized method for automatic message exchange between two ordinary consumer ChatGPT chats has yet been identified under the no-paid-model-API constraint.
- No unauthorized browser extraction test will be run. The next task is to verify first-party or explicitly authorized integration possibilities.

### Verification
- Updated repository files were fetched again after writing. No code or runtime tests were performed.

## 2026-12-08 â€” G1.3 follow-up: exact-fit relay candidate

### Candidate reviewed
- R-13: https://github.com/yunyizhang2202/two-chat-relay

### Findings
- Purpose-built Chrome extension for autonomous relay between two selected existing ChatGPT conversations; no model API key or third-party relay server.
- Source inspection confirms assistant-output extraction from ChatGPT DOM and message submission through the ChatGPT page composer.
- README reports 63 logical regression tests passed, but explicitly cautions that simulated tests do not establish long-term live ChatGPT compatibility. No Windows 10 or live ChatGPT test was performed.
- README itself warns that automatic extraction may conflict with OpenAI terms.
- Current OpenAI Terms prohibit automatic/programmatic extraction of data or Output.

### Disposition
- R-13 is the closest technical match found, but rejected for current use absent explicit authorization.
- Clarified that R-01 and R-02 are not known to be nonfunctional; neither was installed or run on the owner's Windows 10 environment. Their rejection is about the extraction method, not a demonstrated runtime failure.
- No candidate installed or executed; no credentials, tokens, or browser sessions accessed.
- No product scope or acceptance criteria changed.


## 2026-12-09 â€” Consolidated audits and recorded ChatPair Core specification

### Work performed
- Reviewed the existing product baseline, architecture, roadmap, decision log, build log, and status before editing.
- Added `CORE_SPEC.md` as the detailed technical specification for ChatPair Core.
- Consolidated Two-Chat Relay findings: sequential queue, message identity/correlation, delivery confirmation, bounded handoffs, diagnostics, and fail-closed handling of ambiguous delivery.
- Consolidated Project Relay findings: SQLite-backed state, state machine, event history, role-separated conversations, structured protocol, project memory, watchdog/recovery patterns.
- Explicitly excluded DOM extraction without authorization, Bash Runner, Shell Guard, arbitrary OS command execution, local LLMs, Work-chat migration, and paid model-provider APIs.
- Updated ARCHITECTURE.md, ROADMAP.md, PROJECT_STATUS.md, and README.md to reference the Core specification and establish mock-adapter development as the next implementation path.
- Added D-013 to record that mock-based Core implementation may proceed without changing the product endpoint baseline or authorizing live integration.

### Verification / not performed
- Confirmed the repository's default branch is `main` and that the connected GitHub integration has push permission.
- Read existing project records and their current blob SHAs before updates.
- Documentation changes were committed through GitHub contents operations.
- No code was written, built, or executed.
- No tests were run.
- No browser bridge was installed or run; no live ChatGPT session, credentials, or tokens were accessed.
- No paid model-provider API or local model runtime was used.

### Next task
- C1.1 â€” create the minimal Python Core skeleton, configuration, SQLite connection, migration baseline, logging, and pytest setup. Acceptance: application starts, creates a project record, reloads it after restart, and passes focused tests.


## 2026-12-09 â€” C1.1 Core foundation implementation

### Implemented
- Added a Python package layout under `src/chatpair` and project/development configuration in `pyproject.toml`.
- Added environment-based settings for data directory, SQLite path, log level, and API bearer token.
- Added standard-library logging configuration.
- Added SQLite connection setup with foreign-key enforcement, busy timeout, and WAL journal mode.
- Added numbered SQL migration runner and initial `projects` schema.
- Added a small ProjectRepository and service operations to create/reload projects.
- Added a minimal FastAPI application with health and project endpoints; state-changing project creation requires `CHATPAIR_API_TOKEN`.
- Added focused pytest coverage and Windows 10 setup instructions.
- Kept the implementation independent of provider/browser transport; no real chat adapter or automation was added.

### Verification
- Local isolated test run: **3 passed**.
- Python bytecode compilation: passed.
- Create â†’ close/reopen database â†’ reload project smoke test: passed.
- Migration idempotency test: passed.
- Windows verification on `DESKTOP-7DTJF0N` (Python 3.14.6): editable install succeeded; `pytest` reported **3 passed**; `compileall` passed; create/close/reopen/reload smoke test passed; Uvicorn startup and FastAPI lifespan initialization passed.
- Built a wheel successfully and verified that `chatpair/db/migrations/001_initial.sql` is packaged.

### Scope notes
- Code and packaging fixes committed on branch `c1.1-foundation`; `main` was not modified.
- C1.1 acceptance criteria are met on the connected Windows machine. End-to-end HTTP endpoint/auth checks remain a separate verification item.
- No live provider integration, paid model API, local LLM, browser automation, or manual-copy workflow was introduced.


## 2026-12-09 â€” C1.2 persistence models and repositories

### Implemented
- Added additive SQLite migration `002_participants_runs_events.sql`; the original `001_initial.sql` migration remains unchanged.
- Added immutable dataclass models for Participant, Run and Event.
- Added ParticipantRepository with project-scoped participant keys, role/instruction persistence, enabled flag and mock-only adapter type.
- Added RunRepository with initial `CREATED` state and persisted handoff/response/run-duration limits.
- Added EventRepository with JSON payloads, actor/target/outcome/reason/correlation fields and chronological project/run queries.
- Enforced append-only events with SQLite update/delete triggers.
- Added database foreign-key constraints, including project/run consistency for run-scoped events.
- Exposed create/get/list operations through the application service layer.
- No role permission engine, message queue, live adapter or browser integration was introduced; those remain in later phases.

### Verification
- Windows 10 / Python 3.14.6: **12 pytest tests passed**.
- Python bytecode compilation: passed.
- Verified migration idempotency and forward upgrade from an existing version-001 database without loss of project records.
- Verified participant uniqueness, run limits, event JSON/correlation persistence, append-only enforcement, and rejection of cross-project run/event links.
- Local working tree clean after pulling the final branch commits.

### Scope / branch
- Implemented on branch `c1.2-persistence`, based on `c1.1-foundation`.
- `main` remains unchanged.
- No paid model-provider API, local LLM, browser automation, provider credentials or real chat sessions used.

### Next task
- C2.1 â€” define the message envelope, queue and Message Router; establish deterministic A â†’ B â†’ A routing over MockAdapters.

## 2026-12-09 — C2.1 messaging foundation

### Implemented
- Added additive SQLite migration 003_messaging.sql; migrations 001 and 002 remain unchanged.
- Added typed MessageEnvelope, explicit message-type and queue-state enums, and persisted messages / message_queue tables.
- Added FIFO queue sequencing, project/run-scoped idempotency keys, message correlation, JSON metadata, and project/run/participant foreign-key constraints.
- Added MessageRepository and MessageRouter; routing requires an explicit enabled sender and recipient in the same project and a run belonging to that project.
- Added deterministic MockAdapter / MockReply; an Engineer-to-Customer TASK and Customer-to-Engineer ANSWER complete the A > B > A test flow.
- Ambiguous delivery is persisted as DELIVERY_UNKNOWN; it is not automatically retried. Missing adapter and definite adapter failures are persisted as FAILED.
- Reserved Reviewer message types remain outside the active MVP message enum; unknown types are rejected.

### Verification
- Windows 10 / Python 3.14.6: 19 pytest tests passed.
- compileall passed.
- Verified A > B > A routing, correlation and reply linkage, FIFO order, idempotency, cross-project rejection, SQLite message-type constraint, and no retry after ambiguous delivery.
- Existing project/participant/run/event persistence tests continue to pass.

### Scope / branch
- Implemented on branch c2.1-messaging, based on c1.2-persistence.
- main remains unchanged.
- Mock transport only; no provider credentials, browser automation, live chat access, paid API, or local LLM used.

### Next task
- C2.2 — formalize the MockAdapter contract and fault simulation (success, delay, timeout, failure, partial response and ambiguous delivery).


## 2026-12-09 ? C2.2 MockAdapter contract and fault simulation

### Implemented
- Added a provider-neutral adapter protocol: typed AdapterResult, AdapterReply and DeliveryOutcome.
- Added explicit AdapterDeliveryError (proven pre-submission failure), DeliveryUnknownError and AdapterTimeoutError.
- MockAdapter now supports deterministic success, injected delay, timeout, definite failure, partial response and ambiguous delivery.
- Router treats unexpected exceptions and invalid adapter results as DELIVERY_UNKNOWN; it does not blindly retry potentially submitted messages.
- Router forwards only complete responses. A partial response does not become a queued ANSWER.

### Verification
- Windows 10 / Python 3.14.6: **28 pytest tests passed**.
- Python compileall passed; git diff --check passed.
- Verified success, deterministic delay without wall-clock sleep, timeout, definite failure, partial response suppression, ambiguous delivery, invalid adapter result and conservative handling of unexpected exceptions.
- Existing C1.1, C1.2 and C2.1 tests continue to pass.

### Scope / branch
- Implemented on branch `c2.2-mock-adapter`, based on `c2.1-messaging`.
- No live provider integration, browser automation, paid API, local LLM or real chat session used.
- Wheel build was not verified: setuptools is not installed in the current virtual environment; no network install was attempted.

### Next task
- C3.1 ? implement Role Manager and Permission Manager with explicit ALLOW, DENY and HUMAN_REQUIRED outcomes.


## 2026-12-09 - C3.1 Role Manager and Permission Manager

### Implemented
- Added closed role catalog for Engineer, Customer and Human Owner. Reviewer remains out of MVP implementation.
- Added deterministic role capability sets; unknown roles receive no implicit authority.
- Added permission outcomes `ALLOW`, `DENY` and `HUMAN_REQUIRED`.
- Added migration `004_permissions.sql` for project/participant-scoped, exact-action/exact-scope permission grants. Grants are revocable and persist across restart.
- Added PermissionGrantRepository, RoleManager and PermissionManager.
- Customer can answer from the source brief and clarify existing requirements; it cannot execute engineering tasks or infer approvals. Engineer can analyze, propose and execute in approved scope.
- Material actions require an exact owner-issued delegation; project objective/scope, acceptance criteria, permission changes and external actions remain human-owner-only.
- Every permission check is written to the existing append-only event log with actor, action, scope, outcome, rationale and correlation ID. Grant and revoke operations are also audited.
- Grant/revoke entry points require the authenticated human-owner role from the trusted application context; C6 must bind this to actual local owner authentication, not a client-supplied field.

### Verification
- Windows 10 / Python 3.14.6: **36 pytest tests passed**.
- `compileall` passed; `git diff --check` passed.
- Tests cover role resolution, normal capabilities, denied actions, human approval gates, exact-scope delegation, grant/revoke authority, disabled participants and audit records.
- Existing migration tests updated to expect migration 004; migrations remain idempotent and prior project data is preserved.

### Scope / branch
- Implemented on branch `c3.1-roles-permissions`, based on `c2.2-mock-adapter`.
- `main` remains unchanged.
- No live provider integration, browser automation, paid API, local LLM or real chat session used.

### Next task
- C3.2 - implement the HUMAN_REQUIRED decision queue and safe pause/visibility behavior.


## 2026-12-09 - C3.2 HUMAN_REQUIRED decision queue

### Implemented
- Added migration `005_human_decisions.sql` and the `human_decision_requests` table.
- Added `HumanDecisionRequest`, `HumanDecisionRepository`, and `HumanDecisionQueue`.
- Requests preserve requester, exact action/scope, reason, structured context, idempotency key, status, resolution metadata and one-time consumption state.
- Submitting a request gates the associated RUNNING/PAUSED run as `HUMAN_REQUIRED`. Multiple pending requests keep the run gated.
- Owner approval restores the prior run state only after all requests are resolved and none was rejected. Any rejection leaves the run PAUSED. A run that was already PAUSED remains PAUSED after approval.
- Approval is a single-use authorization bound to the exact project, run, participant, action and scope. PermissionManager consumes it on the next matching check when the run ID is provided. It does not create a broad/persistent permission grant.
- Duplicate submissions are idempotent and do not create duplicate request audit events. Conflicting reuse of an idempotency key is rejected.
- Requests and resolutions are recorded in the append-only event log.
- Only the trusted human-owner principal may resolve requests; actual local authentication remains a C6 integration requirement.

### Verification
- Windows 10 / Python 3.14.6: **56 pytest tests passed**.
- `compileall` and `git diff --check` passed.
- Tests cover request persistence, pause/gate behavior, approve/reject paths, multi-request gating, one-time exact-scope authorization, idempotency, audit, run-state gating and restart persistence.

### Scope / branch
- Implemented on branch `c3.2-human-required-queue`, based on `c3.1-roles-permissions`.
- `main` remains unchanged.
- No live provider integration, browser automation, paid API, local LLM or real chat session used.

### Next task
- C4.1 - implement State Manager and Turn Controller with bounded transitions, timeouts, stop and recovery.


## 2026-12-09 - C4.1 State Manager and Turn Controller

### Implemented
- Added migration `006_run_control.sql`: persistent handoff counter, response-wait timestamps and `run_handoffs` ledger.
- Added `StateManager` with explicit run transition matrix, conditional state updates, transactional state/audit writes, and pause/resume/stop operations. Terminal states cannot be reopened.
- Generic state transitions cannot release `HUMAN_REQUIRED`; C3.2 remains the only gate-resolution path.
- Added `TurnController` with atomic handoff reservation, maximum handoff enforcement, response timeout, maximum run duration and correlation-scoped directed-cycle detection.
- Integrated turn control into `MessageRouter`: dispatch requires `RUNNING`, limit/cycle checks happen before send, and definite/unknown delivery failures pause the run.
- Restart recovery converts `SENDING` to `DELIVERY_UNKNOWN`, pauses active runs and leaves queued messages untouched. `HUMAN_REQUIRED` remains gated. No blind resend.
- Added tests for valid/invalid/terminal transitions, transactional audit consistency, owner gate protection, handoff limits, response timeout, run-duration timeout, cycle detection, dispatch gating and restart recovery.

### Verification
- Windows 10 / Python 3.14.6: **70 pytest tests passed**.
- `compileall` passed; `git diff --check` passed.
- Existing C1-C3 tests continue to pass.

### Scope / branch
- Implemented on branch `c4.1-state-turn-controller`, based on `c3.2-human-required-queue`.
- `main` remains unchanged.
- Mock adapters only; no live provider integration, browser automation, paid API or local LLM used.

### Next task
- C4.2 - implement the configurable Workflow Engine with stage/task tracking and acceptance-criteria-controlled progression.


## 2026-12-09 - C4.2 Configurable Workflow Engine

### Implemented
- Added migration `007_workflow_engine.sql` with per-run workflow stages, tasks, acceptance criteria, required stage inputs and evidence records. Composite foreign keys enforce project/run/task scope.
- Added workflow models, repository and `WorkflowEngine` service. Workflow definitions are configured once before run execution and persist per run.
- Stages define objective, required inputs, ordered tasks, an optional owner-approval gate and the allowed next-stage key. MVP progression is sequential; branching and parallel execution remain deferred.
- Tasks support optional Engineer assignment. Runtime task execution and evidence submission use the existing PermissionManager capability check; Customer cannot execute engineering tasks.
- Required stage inputs must be supplied before tasks start. Every task must define at least one required acceptance criterion.
- Evidence is persisted with submitter, type, content, verification status, reviewer and timestamps. Only the trusted human-owner context may verify evidence. A task completes only when all required criteria have verified evidence.
- Rejected evidence returns a task to REWORK. Owner-requested rework supersedes prior verified evidence without deleting its history.
- Stage progression is blocked until every task is complete. Optional stage approval uses the C3.2 HUMAN_REQUIRED queue; rejection pauses the run and supports a later rework/reapproval attempt. Approval waits if another decision gate or pause remains active.
- Final stage completion transitions the run to COMPLETED. Workflow state changes and audit events are committed transactionally.
- Added tests for workflow persistence, required inputs, role enforcement, evidence verification, missing criteria, rework, approval/rejection, idempotency, multi-decision gating, paused-run behavior, final run completion, migration and audit rollback.

### Verification
- Windows 10 / Python 3.14.6: **94 pytest tests passed**.
- `compileall` passed; `git diff --check` passed.
- Existing C1-C4.1 tests continue to pass.

### Scope / branch
- Implemented on branch `c4.2-workflow-engine`, based on `c4.1-state-turn-controller`.
- `main` remains unchanged.
- Mock adapters only; no live provider integration, browser automation, paid API or local LLM used.
- Human-owner identity remains a trusted-principal placeholder; local authentication binding is deferred to C6.

### Next task
- C5.1 - implement Project Memory, History Manager and Audit Log with provenance and restart-safe retrieval.


## 2026-12-09 - C5.1 Project Memory, History Manager and Audit Log

### Implemented
- Added migration `008_memory_history.sql` with curated project memory entries and provenance links. Memory content/provenance is immutable; records are retained and lifecycle transitions are database-enforced.
- Added `ProjectMemoryService` and repository. Proposed memory is not part of approved context. Only the trusted owner principal can approve/reject. A partial unique index enforces one approved value per project/category/key; replacing it requires an explicit exact supersession reference.
- Approval, rejection, supersession and source-link events are recorded atomically with the memory write. Superseded entries retain the original approval actor and timestamp.
- Memory sources support messages, events, human-decision requests and manual owner input. Source references are validated within project scope; additional provenance links are supported.
- Added `HistoryManager` and `HistoryRepository`: cursor-paginated immutable run transcript, and unified project/run activity over messages, events and decision records.
- Added `AuditLog` facade for append-only event recording and cursor-paginated filtering by run, event type, actor and correlation ID.
- Migration 008 protects message envelopes from update/delete while keeping queue delivery state mutable in the separate queue table.
- Added tests for memory lifecycle, authority boundary, source validation, explicit supersession, transactional audit rollback, persistence after reopen, transcript pagination, unified activity, audit filters/pagination, project isolation and message immutability.

### Verification
- Windows 10 / Python 3.14.6: **114 pytest tests passed**.
- `compileall` passed; `git diff --check` passed.
- Existing C1-C4.2 tests continue to pass.

### Scope / branch
- Implemented on branch `c5.1-memory-history-audit`, based on `c4.2-workflow-engine`.
- `main` remains unchanged.
- No live provider integration, browser automation, paid API or local LLM used.
- Owner authentication remains a trusted-principal placeholder and must be bound in C6 before enabling owner-only operations through the UI.

### Next task
- C6.1 - expose the core through a minimal loopback-only local control API/UI.


## 2026-12-09 - C6.1 Minimal Local Control API/UI

### Implemented
- Expanded FastAPI into an authenticated loopback control API for projects, participants, runs, workflow, task inputs/evidence/review/rework, stage approval, human decisions, project memory, message queue, transcript, activity and audit.
- Added a minimum 32-character bearer token requirement and constant-time comparison. Every `/api/*` endpoint requires authentication. The owner principal is derived from the verified server-side token; request payloads cannot claim the owner role.
- Added ASGI loopback-client enforcement and documented loopback-only Uvicorn startup. Added `scripts/start-local.ps1` to generate and print an ephemeral strong token when no token is configured.
- Added a minimal same-origin browser UI for project/participant/run management, workflow configuration and execution, task/evidence review, decision resolution, memory management, message enqueue/mock dispatch and history/audit inspection. Token remains in tab memory only; dynamic HTML values are escaped.
- Added project/run-scoped mock dispatch filtering in MessageRepository/MessageRouter. MockAdapter returns one synthetic ANSWER for a non-ANSWER input and does not create an endless response loop.
- Routed workflow-stage decision resolution through WorkflowEngine so the approved stage is finalized and the final run reaches COMPLETED when appropriate.
- Added API tests for authentication, weak/missing token, loopback enforcement, project/participant/run CRUD, state-gate behavior, workflow/evidence/stage approval, decision queue, memory, history/audit, idempotent enqueue and mock dispatch.

### Verification
- Windows 10 / Python 3.14.6: **131 pytest tests passed**.
- `compileall` passed; `git diff --check` passed.
- UI JavaScript `node --check` passed; PowerShell launcher parse passed.
- Live Uvicorn HTTP smoke test passed: `/health` returned 200, authenticated project API succeeded, UI returned 200 and unauthenticated project API returned 401.

### Scope / branch
- Implemented on branch `c6.1-local-control-api-ui`, based on `c5.1-memory-history-audit`.
- `main` remains unchanged.
- Only deterministic MockAdapter is available. No live chat integration, browser automation, paid API or local LLM was used.
- Authentication is a single local owner bearer token, not multi-user authentication. Keep the service bound to loopback.

### Next task
- C7.1 - verify adapter contract and integration readiness without changing the live provider authorization gate.


## 2026-12-09 - C7.1 Adapter Contract & Integration Readiness

### Implemented
- Added the shared `MessageAdapter` v1 Protocol in `chatpair.adapters.protocol` with `send_message(message, idempotency_key) -> AdapterResult`.
- Updated `MessageRouter` to pass the persisted queue idempotency key unchanged to the adapter.
- Updated `MockAdapter` to deduplicate repeated successful/partial submissions, reject reuse of one key for a different message, and remember ambiguous outcomes so the same key cannot trigger another simulated submission.
- Added contract tests for runtime protocol conformance, typed success, repeated-key deduplication, key collision rejection and ambiguous-key replay protection. Existing tests continue to cover failure classification, timeout, partial replies, unknown delivery and run gating.
- Added `ADAPTER_CONTRACT.md`. Clarified that connect/disconnect/status/response/conversation/health operations remain conceptual and deferred to a future Adapter Manager increment; they are not implemented by the current router.
- Updated `CORE_SPEC.md`, `ROADMAP.md` and `PROJECT_STATUS.md`.

### Verification
- Targeted messaging tests: **26 passed**.
- Full Windows 10 / Python 3.14.6 suite: **136 pytest tests passed**.
- `compileall` passed; `git diff --check` passed.

### Scope / branch
- Implemented on branch `c7.1-adapter-contract-readiness`, based on `c6.1-local-control-api-ui`.
- `main` remains unchanged.
- No live provider adapter, browser automation, paid API, local LLM or external service used. Live integration remains blocked by the authorization gate.

### Next task
- G1.3 - bounded research for a supported/authorized integration path for two ordinary Chat-mode chats.


## 2026-12-10 — C7.2.1 Adapter Lifecycle

### Implemented
- Added a separate optional `AdapterLifecycle` protocol with `connect()`, `disconnect()` and typed `health_check()`; kept it separate from `MessageAdapter` so existing send-only router adapters remain compatible.
- Added `AdapterConnectionState`, `AdapterHealth` and `AdapterConnectionError`.
- Implemented idempotent connect/disconnect and health snapshots in MockAdapter.
- Kept MockAdapter initially connected to preserve the established v1 test/dispatch behavior. A send while disconnected raises a definite pre-submission error and does not append to the received-message ledger.
- Added focused tests for lifecycle protocol conformance, health reporting, repeated connect/disconnect, disconnected-send rejection and reconnect/send.
- Updated ADAPTER_CONTRACT.md, ROADMAP.md and PROJECT_STATUS.md.

### Verification
- Tests were added but have **not yet been executed** in this environment.
- No claim is made that the focused or full test suite passes until it is run on the Windows development environment.
- No live provider transport, browser automation, paid API, local LLM, credentials or real chat session used.

### Scope / branch
- Implemented on branch `c7.2-adapter-lifecycle`, based on `c7.1-adapter-contract-readiness`.
- `main` remains unchanged.
- Router lifecycle orchestration and response observation remain out of scope for this increment.

### Next task
- Verify C7.2.1 on Windows (focused messaging tests, full pytest suite, compileall and git diff --check).
- Then proceed to C7.2.2: define response-observation/status semantics and the asynchronous waiting boundary without implementing a live provider transport.


## 2026-12-10 — C7.2.1 Windows verification

### Verification
- Windows full suite: **140 pytest tests passed** in 6.81 seconds.
- Focused `tests/test_messaging.py`: **30 passed** in 3.48 seconds.
- `python -m compileall src tests`: passed.
- `git diff --check`: passed with no output.
- Pytest's default Windows temp/cache path initially raised WinError 5. The successful runs used a project-local temporary directory, `--basetemp` and `-p no:cacheprovider`; no source-code workaround was needed.
- Detailed evidence recorded in `C7.2.1_VERIFICATION.md`.

### Conclusion
- C7.2.1 is implemented and locally verified on Windows.
- No live provider transport or authorization status changed.

## 2026-12-10 — C7.2.2 Response Observation contract and MockAdapter

### Implemented
- Added optional `ResponseObserver` protocol with `get_response(message, idempotency_key) -> AdapterResponse`.
- Added typed `AdapterResponseState` values: `PENDING`, `COMPLETE`, `FAILED`, and `UNKNOWN`.
- Added validation rules: only COMPLETE may carry a reply; FAILED/UNKNOWN require an error; PENDING cannot expose partial content or an error.
- Kept response observation separate from `MessageAdapter.send_message` and optional, preserving compatibility with send-only adapters.
- Implemented MockAdapter response snapshots. The PENDING_RESPONSE fault deterministically transitions from pending to complete after a configurable number of polls; repeated completed reads are stable.
- Partial responses remain PENDING and are never exposed by the observer as complete reply content.
- Observation is non-blocking and does not resubmit the original message or increment send calls.
- Exported the new protocol/types and documented the boundary in `ADAPTER_CONTRACT.md`, `ROADMAP.md` and `PROJECT_STATUS.md`.

### Verification status
- Added tests for observer protocol conformance, pending-to-complete transition, stable repeated reads, partial-response suppression, message/key mismatch rejection and response-state validation.
- Windows runtime verification for these new tests is pending; do not mark C7.2.2 complete yet.

### Deliberately deferred
- MessageRouter polling orchestration, polling cadence, cancellation, persisted response-wait handles and restart-safe wait recovery.
- These require a separate Core/TurnController integration increment; no synchronous blocking loop was added to the adapter.

### Scope
- MockAdapter only. No live provider transport, browser automation, paid API, local LLM, credentials or real chat session used.
- Live integration authorization gate remains unchanged.

### Next task
- Run focused messaging tests and the full Windows suite for C7.2.2. If green, design the smallest Core polling/wait integration as a separately bounded increment.


## 2026-12-10 — C7.2.2 Response Observation Windows verification

### Verification
- Updated branch `c7.2-adapter-lifecycle` from origin with a fast-forward to commit `8339766`.
- Focused Windows messaging suite: **36 pytest tests passed** in 2.63 seconds.
- Full Windows suite: **146 pytest tests passed** in 6.75 seconds.
- `python -m compileall src tests`: passed.
- `git diff --check`: passed with no output.
- Environment: Windows 10, Python 3.13.0, pytest 8.4.2. Tests used a project-local temporary directory, `--basetemp` and `-p no:cacheprovider`.

### Conclusion
- C7.2.2 response-observation contract and MockAdapter behavior are implemented and verified.
- Pending observation does not resubmit the original message; partial responses remain pending and are not forwarded as complete replies.
- MessageRouter polling orchestration, cancellation and persisted/restart-safe wait recovery remain deferred to C7.2.3.
- Live integration authorization gate is unchanged; no live provider, browser automation, paid API, local LLM or real chat session was used.

### Next task
- C7.2.3 — implement the bounded Core response-wait orchestration and persistence/recovery boundary.


## 2026-12-10 — C7.2.3 Core Response-Wait Orchestration

### Implemented
- Added migration `009_response_waits.sql` for durable wait records with message/run/project identity, original idempotency key, WAITING/terminal state, polling interval/count, next poll timestamp, deadline, completion/error and optional reply.
- Added `ResponseWaitManager` for idempotent wait lookup/creation, due-wait listing, one-shot polling, timeout, cancellation, terminal-state persistence and run pause/audit events. TurnController creates the initial wait record in the same transaction as the DELIVERED receipt, closing the crash gap between delivery confirmation and wait persistence.
- Integrated MessageRouter so a delivered but incomplete response starts a persisted wait only if the selected adapter implements `ResponseObserver`.
- Added `poll_response_wait` and `poll_due_responses` entry points. They perform bounded one-shot snapshots; they do not sleep or resubmit the original message.
- COMPLETE replies are enqueued once with `reply:<message_id>` idempotency. PENDING updates the next poll time. FAILED/UNKNOWN/TIMED_OUT/CANCELLED pause the run for owner review.
- Existing restart recovery pauses active runs while leaving WAITING records intact. The wait is dormant while paused and can continue after explicit owner resume.
- Added tests for polling cadence, completion/reply forwarding, timeout, cancellation and restart/resume. Updated migration tests for version 009.

### Verification status
- Implementation and tests are committed to the feature branch.
- Windows runtime verification has **not yet been executed**. Focused and full test results remain pending.
- No live provider transport, browser automation, paid API, local LLM, credentials or real chat session used.

### Scope / branch
- Branch: `c7.2-adapter-lifecycle`; `main` remains unchanged.
- Live integration authorization gate remains unchanged.

### Next task
- Run focused response-wait/messaging tests, full pytest suite, `compileall src tests` and `git diff --check` on the Windows development environment.


## 2026-12-10 — C7.2.3 Windows verification

### Verification
- Environment: Windows 10, Python 3.13.0, pytest 8.4.2.
- Focused response-wait/messaging/migration/persistence tests: **52 passed** in 3.59 seconds.
- Full regression suite: **152 passed** in 7.20 seconds.
- `python -m compileall -q src tests`: passed.
- `git diff --check`: passed with no output.
- Test runs used a project-local temporary directory, `--basetemp` and `-p no:cacheprovider`.

### Conclusion
- C7.2.3 Core Response-Wait Orchestration is implemented and verified on Windows.
- Durable waits, bounded non-blocking polling, one-time reply forwarding, timeout, cancellation and restart/resume behavior are covered by passing tests.
- No live provider transport, browser automation, paid model API, local LLM, credentials or real ChatGPT session was used.
- Live integration authorization gate remains unchanged; `main` remains unchanged.

### Next task
- C7.3 — define the smallest Core-level Adapter Manager increment for lifecycle and health orchestration, preserving compatibility with send-only adapters.


## 2026-12-10 — C7.3 Core Adapter Manager

### Implemented
- Added `AdapterManager` as a Core-level facade over the participant adapter registry supplied to router operations.
- Added explicit connect, disconnect, health-check and aggregate health-snapshot operations for adapters implementing the optional `AdapterLifecycle` protocol.
- Before send or response observation, the manager checks lifecycle health, reconnects a DISCONNECTED adapter, and verifies CONNECTED before allowing use.
- Classified `AdapterConnectionError` as a definite pre-submission `AdapterDeliveryError`. A failed health check or connection therefore cannot be mistaken for an ambiguous submission; the router marks the message FAILED and pauses the run without calling `send_message()`.
- Preserved compatibility with send-only adapters. Their health is reported as unavailable rather than inferred.
- Integrated manager preparation into MessageRouter dispatch and response observation.
- Added tests for lifecycle status reporting, connect/disconnect, automatic reconnect, failed connection with zero submissions, invalid health snapshots and legacy send-only behavior.
- Documented the C7.3 lifecycle and failure boundary in `ADAPTER_CONTRACT.md`.

### Scope / verification
- Implemented on branch `c7.3-adapter-manager`, based on verified `c7.2-adapter-lifecycle`.
- Windows runtime verification is pending.
- No live provider transport, browser automation, paid API, local LLM, credentials or real ChatGPT session used. Live integration gate remains unchanged.
- `main` remains unchanged.

### Next task
- Run focused adapter-manager/messaging/response-wait tests, full Windows suite, `compileall` and `git diff --check`.


## 2026-12-10 — C7.3 Core Adapter Manager Windows verification

### Verification
- Environment: Windows 10, Python 3.13.0, pytest 8.4.2.
- Focused adapter-manager/messaging/response-wait suite: **48 passed** in 3.57 seconds.
- Full regression suite: **158 passed** in 7.43 seconds.
- `python -m compileall -q src tests`: passed with no output.
- `git diff --check`: passed with no output.
- Pytest used a project-local temporary directory, `--basetemp` and `-p no:cacheprovider`.

### Conclusion
- C7.3 Core Adapter Manager is implemented and verified on the Windows development environment.
- Lifecycle-aware adapters are health-checked and reconnected before send/response observation; definite connection failures do not submit messages; send-only adapters remain compatible.
- No live provider transport, browser automation, paid API, local LLM, credentials or real ChatGPT session was used. The live integration authorization gate remains unchanged.
- `main` remains unchanged; work stays on `c7.3-adapter-manager`.

### Next task
- G1.3 — bounded research for a supported and explicitly authorized send/receive path for two ordinary Chat-mode chats. Do not implement live integration without both authorization and a supported technical mechanism.


## 2026-12-10 — G1.3 Supported/authorized integration research

### Scope reviewed
- Rechecked the current EEA consumer Terms of Use, custom MCP server availability, event-triggered Scheduled Tasks, shared conversation links, and the developer API distinction.
- Reconciled the findings with D-004, D-010, D-011 and D-012. The rejected Work/Business route was not reopened.

### Findings
- The current EEA Terms of Use expressly prohibit automatically or programmatically extracting data or Output. This blocks DOM-based relay extensions and equivalent automated response extraction absent explicit authorization.
- Current custom MCP server documentation describes write/modify access for ChatGPT Business and Enterprise/Edu workspaces. This is not a viable route under the personal ordinary-chat baseline and D-012.
- Event-triggered Scheduled Tasks run in Work and currently support specified Gmail, Slack and GitHub events; they are not a general message bus between ordinary ChatGPT conversations. Go accounts are not eligible to create event-triggered tasks.
- Shared conversation links provide sharing/viewing, not a documented live send/receive interface.
- OpenAI API conversations/agents are separate developer services, not existing consumer ChatGPT chat sessions, and would violate the no-paid-model-provider-API constraint.
- The previously reviewed Two Chat Relay extension remains technically close but relies on DOM extraction and page-composer automation. It was not installed or run; no live ChatGPT session or credentials were accessed.

### Disposition
- **G1.3 COMPLETE — BLOCKER REAFFIRMED.** No currently documented and authorized mechanism was identified that can both send messages to and retrieve completed responses from two existing ordinary ChatGPT conversations while meeting all project constraints.
- The live integration gate remains closed. MockAdapter remains the only verified transport.
- No code, dependencies, browser automation, candidate installation or runtime tests were performed.
- No support request has been sent.

### Next owner decision
- Optionally request written clarification/authorization from OpenAI Support for a narrowly scoped relay between two user-owned ordinary ChatGPT conversations. The request must ask separately for an approved send method and a supported completed-response retrieval method.
- Until a positive response or newly documented first-party capability appears, continue only mock-based Core work or pause integration work.


## 2026-12-10 — C7.4 Transport Adapter Foundation initiated

### Baseline inspection
- Created feature branch `c7.4-transport-foundation` from `c7.3-adapter-manager`; `main` remains unchanged.
- Confirmed that C7.2 already provides typed send, optional lifecycle and response-observation contracts; C7.3 provides the in-memory AdapterManager facade and safe lifecycle preparation.
- Confirmed remaining gaps: adapter registrations are supplied transiently to each router operation; participant persistence permits only the `mock` adapter type and has no structured non-secret transport configuration; no explicit capability/requirement validation or adapter factory/registry lifecycle exists.
- Existing mock transport remains the only permitted implementation. No live provider adapter or access method is being introduced.

### C7.4 proposed implementation boundary
- Add an explicit, typed adapter capability description and validate endpoint requirements before a run can dispatch.
- Introduce a provider-neutral adapter registration/factory boundary, keeping participant identity separate from adapter implementation details.
- Add validated, versioned, non-secret adapter configuration for the two participant endpoints; do not persist passwords, cookies, browser sessions, access tokens or provider credentials.
- Preserve the existing MessageAdapter, AdapterLifecycle and ResponseObserver contracts and Router behavior. No live adapter, browser automation, model API, local LLM or manual-copy workflow.
- Verify with two independent mock adapter registrations and contract/configuration tests on Windows before marking C7.4 complete.

### Current status
- C7.4 is IN PROGRESS — baseline inspection complete; implementation scope identified.
- No runtime tests have been run for this phase yet.


## 2026-12-10 — C7.4 adapter factory and project preflight

### Implemented
- Added `AdapterFactory` with explicit adapter-type builder registration. Only `mock` is registered by default; persisted participant configuration is validated and mapped through a strict mock-option allowlist.
- Added participant-scoped registry construction from enabled project participants. Duplicate identities, unknown adapter types, unsupported config fields, invalid values and unmet declared capabilities fail closed.
- Added `prepare_project_adapters` application service to load persisted participants and build/preflight the runtime registry before dispatch.
- Added factory and service tests for configuration construction, participant isolation, invalid settings, disabled/unknown adapter types and preflight input validation.
- Updated C7.4 progress and roadmap records. No live provider transport or authorization scope changed.

### Verification status
- The owner reported **179 passed** on Windows for the persisted-configuration increment immediately before this factory work.
- The factory/service increment has not yet been run on the Windows checkout. Final C7.4 acceptance remains pending that regression run.
- `main` remains unchanged; all work remains on `c7.4-transport-foundation`.


## 2026-12-10 — C7.5 Runtime Adapter Wiring (in progress)

### Work performed
- Created feature branch `c7.5-runtime-adapter-wiring` from `c7.4-transport-foundation`; `main` was not modified.
- Extended AdapterManager to share a supplied AdapterRegistry rather than copying its adapter instances.
- Extended MessageRouter to retain a project-scoped adapter manager and use it across dispatch and response observation; per-call mappings remain supported for compatibility.
- Updated the local API to lazily build and cache one project router from persisted participant adapter configuration. Participant creation invalidates that project's cached runtime.
- Updated the mock factory builder to preserve the UI's deterministic mock-answer behavior.
- Added focused runtime wiring tests, including reconstruction of fresh adapter instances from persisted configuration.

### Verification / not performed
- No local checkout is available to this session; no pytest, compileall or Windows runtime verification has been claimed.
- No live ChatGPT adapter, paid model API, browser automation, or external provider integration was added.
- C7.5 remains in progress pending owner-side Windows verification.


## 2026-12-10 — C7.5 Runtime Adapter Wiring — Windows verification

### Verification
- Environment: Windows 10 / Python 3.14.6 / pytest 8.4.2.
- Full regression suite: **197 passed** in 14.90 seconds.
- The three runtime wiring tests passed: shared project registry dispatch without per-call mapping, fail-closed behavior when the runtime registry is missing, and runtime registry reconstruction from persisted participant configuration.
- `python -m compileall -q src tests`: passed with no output.
- `git diff --check`: passed with no output.
- Pytest used `--basetemp=C:\\Temp\\ChatPairPytest\\basetemp` and `-p no:cacheprovider` to avoid the Windows temp/cache permission issue encountered on the earlier run.
- The only untracked file reported by `git status --short` was the local `pytest_errors.txt` log; it was not added to the repository.

### Conclusion
- C7.5 Runtime Adapter Wiring is implemented and verified on the Windows development environment.
- One project-scoped runtime registry is retained across dispatch and response observation; runtime instances can be reconstructed from persisted participant configuration after restart.
- Verification covers MockAdapter only. No live ChatGPT adapter, browser automation, paid model API, local LLM, credentials or real ChatGPT session was used. The live integration authorization gate remains unchanged.
- `main` remains unchanged; implementation and verification are on `c7.5-runtime-adapter-wiring`.

### Next task
- Review the next bounded Core increment before implementation. Preserve the live integration gate and do not treat mock success as proof of live provider compatibility.


## 2026-12-10 — C7.6 Response Polling Runtime Consistency (in progress)

### Baseline finding
- C7.5 review identified an inconsistency in `MessageRouter.poll_due_responses()`: the method rebuilt `AdapterManager` from its optional per-call argument inside the loop rather than resolving the retained project manager. The default call path therefore failed when the router had been constructed with a project-scoped registry and polling was invoked without an explicit mapping.

### Implemented
- Resolve the adapter manager once via `self._manager(adapters)` before iterating due waits.
- Reuse the same manager/registry for every response observer in the bounded polling batch.
- Preserve explicit per-call adapter mappings for backward compatibility.
- Added an integration test covering retained-registry dispatch, due polling without a per-call mapping, PENDING-to-COMPLETE progression, exactly-once reply forwarding and no second send.

### Verification status
- Implementation and focused test are committed on `c7.6-response-polling-runtime`.
- Windows pytest, compileall and `git diff --check` are pending.
- No local test execution is claimed in this environment.
- MockAdapter only; live ChatGPT integration authorization gate remains unchanged. `main` remains unchanged.


## 2026-12-10 — C7.6 Response Polling Runtime Consistency — Windows verification

### Verification
- Environment: Windows / Python 3.14.6 / pytest 8.4.2.
- Focused `tests/test_runtime_adapter_wiring.py tests/test_response_waits.py`: **10 passed** in 1.54 seconds.
- Full regression suite: **198 passed** in 15.24 seconds.
- The regression test confirms `poll_due_responses()` reuses the retained project registry without a per-call adapter mapping, transitions PENDING to COMPLETE, forwards exactly one reply and does not resubmit the original message.
- `compileall`, `git diff --check`, branch name and working-tree status were not included in the supplied log; these checks remain to be confirmed on the Windows checkout.

### Conclusion
- C7.6 Response Polling Runtime Consistency is implemented and its focused and full pytest suites are verified on Windows.
- MockAdapter only. No live ChatGPT adapter, browser automation, paid API, local LLM, credentials or real ChatGPT session was used.
- Live integration authorization gate remains unchanged; `main` remains unchanged.

### Next task
- Review and define the next bounded Core increment (C7.7) before implementation.


## 2026-12-10 — C7.7 Response Polling Scheduler — Windows verified

### Implemented
- Added `ResponsePollingScheduler(tick, interval_seconds=1.0)`. It owns one asyncio task, validates a positive numeric interval, runs the synchronous polling tick through `asyncio.to_thread`, isolates tick exceptions, and waits between ticks without overlapping executions.
- Shutdown signals the stop event and awaits the active tick before clearing the scheduler task.
- Integrated scheduler startup and shutdown with FastAPI lifespan. Startup recovery completes before the scheduler starts; lifespan shutdown stops and awaits the scheduler.
- Added `poll_all_projects()` to load project IDs in deterministic order, reuse cached project routers, poll projects sequentially, and cap the total processed responses at 100 per tick. Per-project exceptions are logged and do not stop the remaining projects.
- Added scheduler unit tests and an application-lifespan API test.
- Corrected the retry test to synchronize on a `threading.Event` instead of relying on a fixed sleep. The deterministic test correction is in commit `33841c5`.

### Verification
- Environment: Windows 10 / Python 3.14.6 / pytest 8.4.2.
- Focused scheduler/API suite: **7 passed**.
- Full regression suite: **206 passed** in 15.19 seconds.
- `python -m compileall -q src tests`: passed.
- `git diff --check`: passed.
- Full suite used `python -m pytest -p no:cacheprovider` and completed without test failures.
- A separate focused pytest run emitted a non-failing `.pytest_cache` WinError 183 warning. The warning concerns local cache-directory creation only.
- The owner synchronized the local branch with `origin/c7.7-response-polling-scheduler`; HEAD is `33841c5` and fetch/pull reported `Already up to date`.

### Conclusion
- **C7.7 COMPLETE — Windows verified.**
- The response polling scheduler is started and stopped with the application lifespan, processes bounded batches sequentially, and remains alive after an individual tick failure.
- Verification covers MockAdapter only. No live ChatGPT adapter, browser automation, paid model API, local LLM, credentials or real ChatGPT session was used.
- The live integration authorization gate remains unchanged.
- `main` remains unchanged; all C7.7 work remains on `c7.7-response-polling-scheduler`.

### Next task
- Review and define the next bounded Core increment. Do not treat mock success as proof of live provider compatibility or permission.


## 2026-12-10 — C7.8 Startup Recovery Wiring — Windows verification

### Implemented
- Connected StateManager.recover() to the FastAPI lifespan startup sequence after database migrations and before ResponsePollingScheduler.start().
- Startup recovery moves in-flight SENDING messages to DELIVERY_UNKNOWN and pauses runs left in INITIALIZING or RUNNING. No uncertain message is automatically resubmitted.
- HUMAN_REQUIRED runs remain gated. WAITING response records are retained but are not due for polling while their run is PAUSED; explicit owner resume is required.
- Startup logs the number of paused runs and unknown-delivery messages returned by recovery.
- Added a test asserting the exact startup order: migrations → recovery → scheduler start.
- Added an INITIALIZING recovery test proving a repeated recovery call creates no additional state transition/event. Existing tests cover SENDING → DELIVERY_UNKNOWN, RUNNING → PAUSED, HUMAN_REQUIRED preservation, and response polling only after owner resume.

### Windows verification
- Environment: Windows 10 / Python 3.14.6 / pytest 8.4.2.
- Focused command covering state, response waits, API lifespan and scheduler: **42 passed** in 5.63 seconds.
- Full regression suite: **208 passed** in 14.90 seconds.
- `python -m compileall -q src tests`: passed.
- `git diff --check`: passed.
- `git status --short` reported only the pre-existing local untracked `pytest_errors.txt`; it was not added to the repository.
- Local HEAD: `96b329e` (`test: assert startup migration recovery order`).

### Conclusion
- **C7.8 COMPLETE — Windows verified.** Startup recovery now runs before background response polling, preserving fail-closed restart semantics and avoiding replay of uncertain deliveries.
- Verification uses MockAdapter only. No live ChatGPT adapter, browser automation, paid model API, local LLM, credentials or real ChatGPT session was used. The live integration authorization gate remains unchanged.
- All C7.8 changes and documentation are on `c7.8-startup-recovery-wiring`; `main` remains unchanged.

### Next task
- Review and define the next bounded Core increment (candidate C7.9: atomic response-wait completion and reply enqueue). Keep this separate from C7.8 and do not treat mock success as proof of live provider compatibility or permission.


## 2026-12-10 — C7.9 Atomic Response Completion — Windows verified

### Implemented
- Added `MessageRepository.enqueue_in_transaction()`, which inserts a message and its queue row without committing the caller's transaction. The public `enqueue()` method retains its previous behavior and delegates to the new method.
- Updated `ResponseWaitManager.poll_once()` so a COMPLETE snapshot atomically persists the response-wait terminal state, clears the run response timer, writes the completion event, and enqueues the reply under idempotency key `reply:<message_id>`.
- Added a rollback regression test using a SQLite trigger that rejects reply queue insertion. It asserts the entire completion operation rolls back and leaves the wait eligible for a later poll.
- Windows execution exposed a source-context lookup defect in the initial implementation; corrected the reply enqueue arguments to use the message fields loaded by the initial joined query.

### Verification
- Environment: Windows 10 / Python 3.14.6 / pytest 8.4.2.
- Focused response-wait and messaging suite: **43 passed** in 5.58 seconds.
- Full regression suite: **209 passed** in 15.78 seconds.
- `python -m compileall -q src tests`: passed.
- `git diff --check`: passed.
- Pytest used a project-local temporary directory because the default Windows pytest temp directory returned WinError 5. The generated temporary directory was removed after testing.
- Existing local untracked `pytest_errors.txt` was left untouched and not committed.

### Conclusion
- **C7.9 COMPLETE — Windows verified.** Response completion and reply enqueue now share one durable SQLite transaction, preventing a committed COMPLETE wait without its forwarded reply.
- Verification covers MockAdapter only. No live ChatGPT adapter, browser automation, paid model API, local LLM, credentials or real ChatGPT session was used. The live integration authorization gate remains unchanged.
- All C7.9 changes and documentation are on `c7.9-atomic-response-completion`; `main` remains unchanged.

### Next task
- Define the next bounded Core increment. Do not treat mock success as proof of live provider compatibility or permission.


## 2026-12-11 ? C7.10 Response Polling Concurrency Safety ? Windows verification

### Implemented
- Added migration 011 with persisted response-poll claim token and timestamp fields.
- Added atomic per-wait claim acquisition using `BEGIN IMMEDIATE`; observer calls remain outside database transactions.
- Fenced observer outcomes with the claim token. PENDING accounting/event creation, terminal completion, and reply enqueue occur only for the current claim owner.
- Cancellation clears the claim and wins over any later observer result. Startup recovery clears abandoned claims while pausing active runs; owner resume is still required before polling.
- Added tests for concurrent pollers, exactly-once pending accounting, cancellation/late completion race, and restart claim cleanup. Updated migration-version assertions.

### Verification
- Environment: Windows 10 / Python 3.14.6 / pytest 8.4.2.
- Focused response-wait/state/API/scheduler suite: **47 passed** in 5.68 seconds.
- Full regression suite: **213 passed** in 15.71 seconds.
- `python -m compileall -q src tests`: passed.
- `git diff --check`: passed.
- Project-local pytest temporary directory was used and removed. Existing untracked `pytest_errors.txt` was not modified or committed.

### Conclusion
- **C7.10 implementation and Windows verification complete.** Claims serialize concurrent response observation within the local single-process runtime. Restart recovery releases abandoned claims while keeping affected runs paused pending owner resume.
- No live provider transport, browser automation, paid API, local LLM, credentials or real ChatGPT session was used. Live integration gate unchanged; `main` unchanged.


## 2026-12-11 - C7.11 Response Deadline Concurrency Safety

### Implemented
- Added a deterministic race test: an observer begins and blocks; the test clock advances to the response deadline; a second poller processes the timeout before the observer is released.
- Asserted TIMED_OUT remains terminal after the observer returns COMPLETE, with no reply enqueue, one timeout event, cleared poll claim, cleared run response timer, and PAUSED run state.
- No production-code changes were required. The C7.10 implementation already correctly lets timeout terminalization win and fences the late observer result.

### Verification
- Windows 10 / Python 3.14.6 / pytest 8.4.2: focused `tests/test_response_waits.py` **12 passed**.
- Full regression suite: **214 passed** in 15.73 seconds. `python -m compileall -q src tests` and `git diff --check`: passed.
- Mock/test observer only; live integration authorization gate unchanged. `main` remains untouched.


## 2026-12-11 - C7.12 Polling Fairness and Scheduling

### Implemented
- Changed the application polling tick from draining projects in fixed creation order to a rotating round-robin project order. The starting project advances by one position on every tick.
- Each round calculates a fair batch quota from the remaining 100-observation budget and the number of projects still to be visited in that round. A project with fewer due waits or a polling exception leaves capacity available for later rounds, where the remaining projects can use it.
- Preserved the global maximum of 100 completed response observations per scheduler tick and retained bounded batch calls to `poll_due_responses()`.
- Added regression tests for balanced allocation across three continuously busy projects, rotation of the first project between ticks, and capacity redistribution when two projects are idle.
- Replaced a fixed-sleep assertion in the existing scheduler repeat-tick test with a `threading.Event` wait, eliminating a Windows timing flake exposed during the full run; scheduler behavior is unchanged.

### Verification
- Windows 10 / Python 3.14.6 / pytest 8.4.2.
- Focused API suite: **21 passed**.
- Full regression suite: **216 passed** in 15.97 seconds; `python -m compileall -q src tests` and `git diff --check` passed.
- Verification uses test pollers/MockAdapter only. Live ChatGPT integration authorization gate unchanged; `main` remains unchanged.

### Conclusion
- **C7.12 COMPLETE - Windows verified.** Implementation, focused/full regression tests and static checks passed. Ready for commit/push on `c7.12-polling-fairness`.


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


## 2026-12-11 - C7.14 Participant Instructions UI

### Implemented
- Added `ParticipantRepository.update_instructions()` with project-scoped update semantics and `updated_at` refresh.
- Added an authenticated owner-only API endpoint for updating one participant's role instructions. The request model rejects extra fields and caps instructions at 10,000 characters.
- Recorded each successful owner instruction edit as `PARTICIPANT_INSTRUCTIONS_UPDATED` in the append-only audit log.
- Updated the local participant UI to accept instructions on creation and to show/edit/save instructions for existing participants.
- The UI escapes participant-controlled values before inserting them into HTML. Updating instructions invalidates the cached project router.
- Added regression tests for instruction creation, update, reload, audit event, project isolation, length validation, authentication and UI controls.

### Verification
- Windows 10 / Python 3.14.6 / pytest 8.4.2.
- Focused `tests/test_api.py`: **24 passed**.
- Full regression suite: **220 passed** in 18.20 seconds. `python -m compileall -q src tests` and `git diff --check` passed.
- Existing untracked `pytest_errors.txt` remains untouched. `main` remains unchanged.


## 2026-12-11 - C7.15 Permission Management API/UI (implementation in progress)

### Scope confirmed
- Owner-only API/UI to list active participant grants, issue an exact catalogued action + scope grant, and revoke a grant within its owning project.
- No wildcard grants, no new permission model, no role-policy changes, and no change to the live integration gate.

### Implementation
- Added authenticated permission catalog, participant grant-list, grant-create, and project-scoped grant-revoke endpoints.
- Added request validation for extra fields, blank keys, and bounded key lengths.
- Added participant-card UI controls for grant listing, issue, and revoke.
- Prevented duplicate `PERMISSION_GRANTED` audit events when an identical active grant already exists.
- Added API, project-isolation, authentication, validation, UI, and duplicate-audit regression tests.

### Verification so far
- Windows 10 / Python 3.14.6 / pytest 8.4.2 focused permission + API tests: **36 passed**.
- Full suite: **224 passed**; `python -m compileall -q src tests` and `git diff --check` passed after final UI localization/markup correction.
- Extended API regression coverage for unauthenticated catalog/list/revoke access, unknown action keys, forbidden request fields, and action/scope length boundaries.
- Audit found no change to PermissionManager authorization semantics: exact action + exact scope remains required; revoked grants cease authorizing. The owner bearer principal is server-derived, and project-boundary lookups fail closed.
- Windows 10 / Python 3.14.6 / pytest 8.4.2: focused permission + API suite **37 passed**; full regression suite **225 passed** in 27.50 seconds. `python -m compileall -q src tests` and `git diff --check` passed.
- Automated verification complete. Interactive browser smoke test and final commit review remain before declaring C7.15 complete.


## 2026-12-12 - C8.1 Unified Conversation Interface (first implementation)

### Implemented
- Created isolated branch `c8.1-unified-conversation-ui` from C7.15; `main` was not changed.
- Replaced the single-page administrative dashboard with a unified conversation workspace: left project/session navigation, central chronological message feed and composer, right secondary tools.
- Added shared timeline rendering for queued messages from both participants, participant selection, message enqueue, dispatch-next, run start/pause/stop, transcript refresh, and project/session selection.
- Moved Workflow, decisions, memory, audit and participant instruction editing into collapsible secondary sections.
- Removed Permission Management controls from the primary UI; the API/core remain unchanged and preserved.
- Extracted HTML into `src/chatpair/ui.html`; added it to setuptools package data and loaded it as UTF-8 from the application package.

### Verification
- Windows 10 / Python 3.14.6 / pytest 8.4.2: full suite **225 passed** in 24.27 seconds.
- `git diff --check`: passed.
- Verification uses existing API and MockAdapter only. No live ChatGPT endpoint, browser automation, paid API, credentials, or real ChatGPT session was used.
- Manual browser smoke test remains outstanding. The current composer creates participant-to-participant queue messages; owner-originated message support is explicitly deferred to C8.2 rather than misrepresenting the sender identity.
- Existing untracked `pytest_errors.txt` was left untouched.


## 2026-12-12 - C8.1 UI text encoding correction

- Browser smoke test exposed that the first UI extraction had question marks in Russian labels. The HTML source had already been corrupted during PowerShell-to-Python source transfer; HTTP headers and UTF-8 delivery were correct.
- Restored the key visible Russian labels with ASCII-safe HTML numeric character references, avoiding dependence on the Windows console code page.
- Updated the UI contract test to assert the encoded Russian heading rather than the corrupted question-mark string.
- Full suite: **225 passed** in 20.91 seconds.
- Browser reload is required to verify the corrected rendering.

## 2026-12-13 - C8.1 UI visual refinement and local authentication correction

### Implemented
- Replaced the empty-conversation placeholder with the new two-robot illustration served locally from `/chatpair-hero.webp`; the same visual is used for empty, loading, and disconnected conversation states.
- Added a dedicated FastAPI image route for the WebP asset. The illustration is stored in the application package directory and does not depend on an external image host.
- Refined the unified workspace styling: pastel blue/purple palette, softer surfaces and shadows, updated spacing, message bubbles, controls, responsive breakpoints, and visual accents for secondary panels.
- Removed manual bearer-token entry from the UI. The local launcher now persists one generated token under the user's local ChatPair configuration directory, and the UI receives it through a no-store bootstrap response and connects automatically. The token is no longer printed or copied to the clipboard by the launcher.
- Added explicit connect/disconnect UI state handling and restored the conversation empty-state illustration after disconnect.

### Verification
- Windows 10 / Python 3.14.6 / pytest 8.4.2: full suite **225 passed** in 18.62 seconds.
- `git diff --check`: passed.
- Live HTTP smoke check: `/` returned **200**; `/chatpair-hero.webp` returned **200** with `image/webp`; the served HTML references the new image and contains no old robot-image references.
- Local server restarted successfully on `http://127.0.0.1:8000/`.
- Browser-level visual review after a hard refresh remains pending. No live ChatGPT integration is claimed.
- Changes remain uncommitted on `c8.1-unified-conversation-ui`; no push was performed.

### 2026-12-13 - C8.1 visual pass 2
- Expanded the desktop workspace to use the available viewport: fixed readable side-panel ranges, a fluid central conversation column, reduced outer gutters, and a slightly more compact hero illustration.
- Preserved the existing tablet/mobile breakpoints and conversation behavior.
- Verification after the CSS change: full suite **225 passed** in 19.20 seconds; `git diff --check` passed.
- Restarted the local server and rechecked `/` and `/chatpair-hero.webp`: both returned **200**; the served page contains the new desktop layout rule and hero reference.
- Awaiting a fresh browser screenshot to validate the actual on-screen proportions. No commit or push.

### Visual pass 3 (2026-12-13)
- Prevented paired toolbar actions from wrapping their labels on desktop; adjusted compact breakpoints and reduced the empty-state vertical padding so the conversation area feels less sparse.
- Full suite and `git diff --check` run after the change; local server restarted and UI HTTP smoke check passed.
- The current robot artwork remains visibly soft due to the low-quality raster asset; source-art replacement is still open and requires a higher-resolution original.

### Visual pass 4 (2026-12-13)
- Reorganized session lifecycle controls into a clear two-column layout for Start/Pause, with Stop spanning the full row. This avoids three cramped controls sharing one narrow line.
- Full suite passed; `git diff --check` passed; server restarted and UI HTTP smoke check returned 200 with the new CSS rule present.
- High-resolution hero replacement remains pending; currently available alternate PNG is only 320x164 and is not suitable as a quality upgrade.

### Visual pass 5 (2026-12-13)
- Refined conversation history into role-oriented message cards: Engineer messages align left in blue, Customer messages align right in green, with distinct role tags, clearer sender/type/time/status metadata, and more legible message body typography.
- Increased feed breathing room and improved composer separation while preserving the existing message API and behavior.
- JavaScript syntax check (`node --check`) passed; full pytest suite passed; `git diff --check` passed.
- Browser visual acceptance for message cards awaits a test conversation with messages from both roles.

### Visual pass 6 (2026-12-13) — unified chronological activity
- Replaced message-only feed retrieval with the existing project activity endpoint, scoped to the selected run. The endpoint already combines messages, immutable audit events, and human decision records; no backend schema/API change was introduced.
- Added date separators, distinct system-event and approval cards, localized time labels, and semantic delivery/processing/decision status colors.
- Queue summary now reports message count, queued count, system events, and decisions.
- Verification: JavaScript syntax check passed; full suite **225 passed**. Pytest was run with a repository-local `--basetemp` because the default Windows temp directory had an access-denied error. Pytest emitted one non-fatal cache warning because an existing `.pytest_cache` path could not be recreated.
- Remaining acceptance: inspect a real session containing messages, audit events, and decisions in the browser; confirm long-history scrolling and mixed activity ordering.
- Working branch: `c8.1-unified-conversation-ui`. Changes are being checkpointed in Git so work can resume from another conversation or PC.

### Visual pass 6 acceptance check (2026-12-13)
- Re-ran the complete suite: **225 passed** in 18.88s. Only warning: pytest could not recreate the pre-existing `.pytest_cache` nodeids path (WinError 183); no test failures.
- Confirmed the live local activity API returns 9 chronological records for the existing `Test` project/run: 2 messages and 7 audit events. No real decision records exist in this local test database.
- Executed the actual UI rendering functions (`loadMessages`, date/status/event renderers) in a Node smoke harness against the live API data, plus one synthetic decision record (UI-only; not written to the database). Result: 2 message cards, 7 system-event cards, 1 decision card, 2 date dividers, 10 status badges; chronological ordering and activity counters verified.
- Server responds HTTP 200. This is a frontend rendering/API smoke test, not a visual browser screenshot review. Browser visual acceptance remains pending.

### Visual pass 7 (2026-12-13) — activity history pagination
- Added cursor-based continuation to the unified activity feed using the existing API `next_cursor`, `cursor_created_at`, and `cursor_id` contract. No backend changes.
- Added a compact "Показать следующие записи" control, loading/disabled state, retry label after failure, append-only rendering, and cumulative activity counters across pages. Date separators continue correctly across page boundaries.
- Verified API cursor traversal with `limit=3`: 3 pages returned all 9 live records exactly once (9 unique IDs).
- Verified actual UI rendering functions in a Node harness with a 10-record, 4-page fixture: first page 3 cards and pager visible; after continuation 10 cards, no pager, 2 date dividers, and counters reflect 2 messages / 7 events / 1 decision.
- Full suite: **225 passed**, one non-fatal pytest cache warning (WinError 183). JavaScript syntax and `git diff --check` passed. Restarted local server; UI HTTP 200, pagination code present in served HTML, hero image HTTP 200.
- Browser screenshot-level acceptance remains pending.

### Visual pass 8 — chat composer layout correction (2026-12-13)
- Screenshot review found the composer (`Отправитель` / message textarea / send button) nested inside `#feed` because the feed container was missing its closing `</div>`.
- Corrected the DOM structure so `#feed` and `.composer` are sibling flex children of `.chat`. This prevents the composer from scrolling/clipping as part of the message history.
- Checked authenticated endpoints for projects, participants, runs, run detail, activity, decisions, and memory: all returned HTTP 200.
- Verified the served UI receives a non-empty bootstrap token (length 43; token value not logged) and the feed closes before the composer.
- Full suite: **225 passed**, one existing non-fatal pytest cache warning (WinError 183). JavaScript syntax and `git diff --check` passed.
- The screenshot's top status showed `Ошибка`; current API and bootstrap checks pass, so the precise browser-side cause is not yet isolated. Confirm status after Ctrl+F5 before considering that issue closed.

### Visual pass 9 — precise DOM diagnostics (2026-12-13)
- The user reproduced a browser alert: `Cannot set properties of null (setting 'innerHTML')` after selecting a project. API requests had previously returned HTTP 200; failure is in client-side DOM access.
- Replaced the silent DOM helper with an explicit missing-element check. If a UI node is absent, the alert now identifies its exact DOM ID (`Элемент интерфейса не найден: #...`) instead of the generic null `innerHTML` exception.
- This is diagnostic hardening, not yet a confirmed root-cause fix. Need user to reload and reproduce once to identify the missing element; then correct the actual markup/selector.
- JavaScript syntax check, `git diff --check`, and full regression suite: **225 passed** (pytest cache warning may occur on Windows).


## Visual pass 10 ? activity pager DOM fix (2026-12-13)
- Browser reproduction identified the exact missing node: `#loadMoreActivityBtn`. Root cause: `updateActivityPager()` used the strict required-element helper `$()` to look up an optional, dynamically created button before the first button existed. The diagnostic guard correctly exposed this misuse.
- Fixed the lookup to use `document.getElementById()`; the pager remains optional and is still removed/recreated as the API cursor requires.
- Validation on DESKTOP: full suite **225 passed** (one pre-existing Windows pytest cache warning); extracted inline JavaScript passed `node --check`; `git diff --check` passed.
- Next: restart local server, reload browser, select project `Test`, verify project/session loads without alert and pager appears only when more history exists.


## Visual pass 11 — activity event status semantics (2026-12-13)
- Browser verification after the activity-pager fix: project `Test` and its paused session load successfully; chronological feed shows participant messages and system events.
- Screenshot review exposed misleading repeated status badges on `HANDOFF_STARTED` and `RESPONSE_COMPLETED`. The event `outcome` field records the run state, not the event's own completion state.
- UI now displays outcome badges only for decision records and `RUN_STATE_CHANGED` events; other system events retain their event name, description, actor, and timestamp without a misleading run-state badge. Added Russian label for `INITIALIZING`.
- Validation: full pytest suite, inline JavaScript syntax check, and `git diff --check`.
- Next: verify the rendered feed in the browser, then continue with visual hierarchy and responsive layout of activity cards.

## Visual pass 12 — activity pager null-reference hardening (2026-12-13)
- Follow-up browser screenshots showed that the project and session can load and the activity feed renders, but an alert can still occur when the dynamically created `#loadMoreActivityBtn` is absent during a pager action.
- Root cause in current source: `loadMoreActivity()` used the strict `$()` helper for a button that is not part of static HTML and exists only when `next_cursor` is present. Replaced that lookup with optional `document.getElementById()`, added project/run guards, checked the feed container before appending, and made the failure path reacquire the current button safely.
- Static DOM audit: every `$('<id>')` reference now matches an element declared in the HTML; no missing static IDs.
- Validation: **225 passed** using `pytest --basetemp .pytest-tmp` (default Windows temp directory caused a separate `PermissionError` under `C:\Users\Admin\AppData\Local\Temp\pytest-of-Admin`); inline JavaScript `node --check` passed; `git diff --check` passed.
- The current screenshot shows project `Test`, its session, participants, messages and system events rendered with no visible alert. Browser confirmation of pagination with an actual multi-page activity response remains pending.
- No backend behavior changed. No push performed.

## C8.1 acceptance and closeout (2026-12-13)
- Browser verification supplied by the owner confirms the selected project and session load, participant cards render, and the chronological conversation shows participant messages and system activity without the previous null-element alerts.
- Activity pagination was verified through API cursor traversal and UI rendering harnesses; the full regression suite remains at **225 passed**.
- Local authentication bootstrap, project selection, session loading, conversation activity and the empty-state artwork were verified on Windows 10.
- C8.1 is closed. Next task is C8.2: introduce an explicit human-owner message origin and send to either participant without impersonating a participant. Live ChatGPT integration remains out of scope and gated.
- The working branch is `c8.1-unified-conversation-ui`; this closeout is recorded in Git before branching for C8.2.

## C8.2 architecture checkpoint (2026-12-13)
- Created isolated branch `c8.2-owner-message-path` from the pushed C8.1 closeout.
- Confirmed the current sender restriction is structural: `messages.sender_id` and `run_handoffs.sender_id` reference project participants; `MessageEnvelope` requires a UUID sender; `MessageRouter.enqueue()` validates both endpoints as enabled participants; history currently labels every message actor as `participant`.
- The authenticated API already identifies the caller as `human_owner`. The UI composer currently requires a participant sender and automatically chooses the other participant as recipient.
- Adopted D-014: add an explicit `human_owner` sender actor type; never fabricate or reuse an Engineer/Customer identity. Recipient remains a real enabled project participant. Preserve the existing queue/adapter/reply path, make owner-originated handoffs auditable, and retain backward compatibility for existing messages.
- Next implementation slice: schema migration + typed envelope/repository/router changes, with focused tests for owner-to-Engineer, owner-to-Customer, rejection of invalid recipients, and unchanged participant-to-participant delivery.


## C8.2 implementation pass 1 ? owner message path (2026-12-13)
- Added forward-only SQLite migration 012_owner_message_identity.sql: persisted sender_type on messages and handoffs, nullable participant sender only for human_owner, retained project-scoped recipient foreign keys, rebuilt append-only message triggers and preserved legacy participant rows.
- Added explicit MessageEnvelope.sender_type, owner enqueue path with project/run/enabled-recipient validation, and handoff actor identity. Owner messages are dispatched through the existing queue and MockAdapter; immediate and delayed participant replies are recorded as owner-reply activity without creating a fake participant or participant-to-participant turn.
- Added authenticated POST /api/projects/{project_id}/messages/owner; sender identity is server-derived and extra request fields are forbidden.
- Updated the composer to send as the authenticated owner, select any enabled participant as recipient, and render owner messages distinctly in the unified activity feed.
- Added router and API regression coverage for owner dispatch, no fake sender, recipient validation, authenticated endpoint access, and persisted sender identity.
- Verification on DESKTOP / Windows 10 / Python 3.14.6: 228 passed; focused owner API test 1 passed; inline UI JavaScript node --check passed; git diff --check passed after cleanup. Pytest emitted one non-fatal cache warning (WinError 183).
- Remaining acceptance before closeout: interactive browser verification of owner-to-Engineer and owner-to-Customer sends, queue dispatch, and participant replies; inspect final diff and clean generated test artifacts; then commit and push this logical stage.

### C8.2 browser-error diagnostics hardening (2026-12-13)
- Browser screenshot showed a JSON parse exception because the UI unconditionally called `response.json()` even when the server returned a non-JSON Internal Server Error body.
- Replaced unconditional JSON parsing with guarded text parsing. Non-2xx responses now surface the server's actual detail/body (bounded to 600 characters) instead of masking it with `Unexpected token ...`; empty and unexpected successful responses are also reported explicitly.
- Found the running local server was serving an older UI snapshot despite the working tree containing the C8.2 owner composer. Restarted it through `scripts/start-local.ps1`; verified HTTP 200, `ownerRecipient` present, and obsolete sender selector absent. Persistent token and SQLite database were retained.
- Windows regression: **228 passed**; inline JavaScript `node --check` and `git diff --check` passed.
- Browser interaction for owner-to-Engineer/Customer remains pending. The existing Test run is STOPPED and must be explicitly started before dispatch verification. No live provider integration was used.

### C8.2 run selection and stopped-run guard (2026-12-13)
- Browser verification exposed that `RunRepository.list_for_project` returned oldest-first while the UI auto-selected the first run. After creating a new run, the project could reopen the old STOPPED run; owner messages were therefore attached to the stopped run and remained QUEUED.
- Changed run listing to newest-first and made the UI sort by `created_at` descending before selecting the default run.
- Owner-message API now rejects enqueue unless the selected run is RUNNING (HTTP 409), preventing silent creation of undeliverable queued messages on CREATED/PAUSED/STOPPED runs.
- Added regression coverage for owner-message rejection on non-running runs.
- Full Windows test suite: **229 passed** (one non-fatal pytest cache warning due to existing Windows cache path).
- C8.2 browser verification remains open: verify new-run selection, dispatch to Engineer and Customer, and participant reply in the UI.

### C8.2 owner start sequence correction (2026-12-13)
- Browser verification found the UI Start button attempted the forbidden direct transition `CREATED -> RUNNING`. The state machine intentionally requires `CREATED -> INITIALIZING -> RUNNING`; API guard remains unchanged.
- Updated the UI transition handler: when the owner starts a CREATED run, it first requests INITIALIZING, then RUNNING. Other transitions retain their existing behavior.
- Full Windows test suite: **229 passed**; inline JavaScript syntax check passed.
- Browser verification still required after server restart; no message dispatch or live provider action has been performed yet.


### C8.2 browser acceptance and closeout (2026-12-13)
- Owner completed interactive Windows 10 browser checks for both enabled participant routes: Owner -> Engineer A -> Owner and Owner -> Customer B -> Owner.
- Each route visibly completed owner message delivery, `HANDOFF_STARTED`, `RESPONSE_COMPLETED`, and `OWNER_REPLY_RECEIVED`; the reply event identified the correct participant.
- The run lifecycle UI correction and newest-run selection were exercised during acceptance. Owner messages are accepted only while the run is RUNNING.
- Full Windows regression suite: **229 passed**. MockAdapter remains the only transport used; live ChatGPT integration and paid APIs remain outside the authorized scope.
- C8.2 acceptance is complete. The next product-level objective is automated agent-to-agent orchestration with role-aware routing and an execution -> independent review -> correction loop, not merely manual owner dispatch.


### C8.3.1 automatic queue dispatch foundation (2026-12-13)
- Created branch c8.3-automated-agent-orchestration from the published C8.2 closeout.
- Extended the application-lifespan scheduler: each tick polls due response waits first, then automatically dispatches queued messages for RUNNING runs.
- Dispatch is project-rotated and bounded to 100 messages per tick; failed/unknown delivery does not spin and remains governed by existing router/state safety.
- Kept the manual dispatch endpoint as a diagnostic path; it is no longer required for normal queue processing.
- Added regression assertions for scheduler wiring and automatic owner-message dispatch/reply event.
- Windows full suite: **229 passed**; one pre-existing non-fatal pytest cache warning.
- This is the dispatch foundation only. Role-aware review/rework orchestration remains in progress; MockAdapter replies are deterministic echoes, not semantic AI review.


### C8.3.2 explicit orchestration system actor (2026-12-13)
- Added migration 013 to extend immutable message and handoff sender identity with system; prior participant and human-owner rows are copied unchanged.
- Added MessageRouter.enqueue_system() for project-scoped, enabled-recipient, idempotent orchestration messages.
- Captures immediate and delayed replies as SYSTEM_REPLY_RECEIVED audit events; does not invent a participant sender or forward the response to a null sender.
- Updated message envelope and turn-controller identity validation. Owner-only acceptance and approval remain owner-only.
- Added a system-message dispatch/reply regression test and migration version assertions.
- Windows full suite: 230 passed, one non-fatal pytest cache warning.
- No live transport, paid API, browser extraction, or semantic AI review enabled.

### C8.3.3 ? Workflow task dispatch bridge (2026-12-13)
- Added workflow_dispatch.enqueue_ready_workflow_tasks: scheduler discovers assigned READY/REWORK tasks in ACTIVE stages of RUNNING runs and creates deterministic system-originated TASK messages.
- Assignment content includes stage objective, task description and acceptance criteria. The message explicitly distinguishes a status reply from submitted/verified acceptance evidence.
- Required stage inputs and enabled participant status are checked before queueing. Unassigned tasks are intentionally not guessed or auto-routed.
- Integrated workflow task enqueue into the existing bounded, fair per-project queue scheduler; existing queue dispatch and response observation remain the transport path.
- Immediate and delayed SYSTEM_REPLY_RECEIVED audit events now retain workflow task/stage references from message metadata.
- Corrected handoff audit reason so system actor is identified as system, not owner.
- Focused tests: 53 passed. Full Windows suite: 232 passed, one non-fatal existing pytest cache warning. compileall and git diff --check passed.
- MockAdapter only. A queued task and mock reply do not mark a workflow task IN_PROGRESS/COMPLETED or constitute acceptance evidence. Semantic review and automatic rework routing remain future work.
