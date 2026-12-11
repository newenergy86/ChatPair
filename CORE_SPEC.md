# ChatPair Core — Technical Specification

**Document:** CORE_SPEC.md  
**Version:** 0.1  
**Status:** Approved for Core design and mock-adapter implementation  
**Product baseline:** `PROJECT_SPEC.md` and decisions D-010 / D-012  
**Target environment:** Windows 10 first; portable Python implementation where practical

## 1. Purpose

Define the implementation requirements for ChatPair's local coordination core.

ChatPair Core coordinates the two ordinary ChatGPT conversations defined in `PROJECT_SPEC.md`:

- **Chat A — Engineer:** follows the Engineering Workflow and performs bounded engineering work.
- **Chat B — Customer:** simulates the project owner/customer only within the source brief and explicitly delegated authority.

A third independent Reviewer is a future extension and is not part of the MVP.

This document specifies the coordinator, not a replacement model runtime. It does not change the product endpoints, the no-paid-model-API constraint, or the requirement for autonomous message exchange without manual copy/paste.

## 2. Scope and hard constraints

### 2.1 In scope

- A Python coordinator with a clear internal module boundary.
- Persistent project/run/message state in SQLite.
- Bounded message routing and turn control.
- Role configuration and explicit delegated permissions.
- Workflow stage/task tracking.
- Project memory, transcript, and audit history.
- Failure handling, safe stop, and restart recovery.
- A provider-neutral adapter contract, initially exercised only with deterministic test adapters.
- A lightweight local control interface/API.

### 2.2 Out of scope

- Local LLMs, Ollama, model hosting, or model inference.
- Paid model-provider APIs.
- Manual copy/paste as an operating mode.
- ChatGPT Work, Business, Enterprise/Edu, or MCP Events migration (rejected by D-012).
- Browser DOM scraping, hidden endpoints, clipboard/accessibility extraction, screenshots/OCR, or equivalent programmatic extraction of ChatGPT Output without explicit authorization.
- CAPTCHA, authentication, rate-limit, access-control, or platform-safeguard bypass.
- Shell Runner, arbitrary OS command execution, autonomous downloads, or other external actions from chat output.
- A general-purpose visual workflow builder.
- Third participant in the MVP.

**Integration gate:** Core development and testing must use mock/test adapters until an integration method for ordinary Chat-mode chats is explicitly supported or authorized. Technical feasibility is not permission. Passing mock tests does not establish live ChatGPT compatibility or authorization.

## 3. Architecture

### 3.1 Logical architecture

```text
             Local Control UI / API
                       |
                       v
                ChatPair Core
       +--------------------------------+
       | Workflow Engine                |
       | Role & Permission Manager      |
       | Turn Controller                |
       | Message Router / Queue         |
       | State Manager                  |
       | Project Memory                 |
       | History & Audit                |
       | Adapter Manager                |
       +--------------------------------+
                 |             |
           Adapter A      Adapter B
                 |             |
           ChatGPT A      ChatGPT B
          Engineer role  Customer role

     Initial implementation: deterministic mock adapters
     Live provider adapters: blocked by integration gate
```

### 3.2 Technology baseline

| Area | Baseline |
|---|---|
| Language | Python |
| Local service/API | FastAPI |
| Persistence | SQLite |
| Data access | SQLAlchemy or a small repository layer; choose one during C1 |
| Browser extension | Not part of Core MVP implementation until integration is authorized |
| UI | Minimal local web UI/API; avoid elaborate GUI |
| Message envelope | JSON |
| Tests | pytest |
| Initial OS | Windows 10; avoid unnecessary OS-specific coupling |

Use existing maintained libraries where they reduce work. Do not introduce a dependency without a concrete requirement.

### 3.3 Module responsibilities

1. **Message Router** — validates message envelopes, resolves recipient, enqueues and routes messages, correlates replies.
2. **Workflow Engine** — owns project stages, tasks, acceptance conditions, and allowed transitions.
3. **Role Manager** — defines participant identity, role prompt/instructions, and role-specific context.
4. **Permission Manager** — evaluates whether a participant may make a decision or perform a workflow action.
5. **State Manager** — validates state transitions and coordinates persistence/recovery.
6. **Turn Controller** — serializes handoffs, enforces turn/run limits, response deadlines, and cycle prevention.
7. **Project Memory** — stores durable requirements, decisions, constraints, open questions, and current plan separately from raw transcript.
8. **History Manager** — stores and queries messages and run history.
9. **Audit Log** — records consequential operations and their causes.
10. **Adapter Manager** — registers and selects adapters through a stable contract.
11. **Error Handler** — classifies errors and selects retry, pause, or stop behavior.
12. **Local API / UI** — project setup, run controls, status, transcript, and human decision queue.

Modules should remain small. Avoid introducing distributed services or microservices for this local MVP.

## 4. Roles and authority

### 4.1 Engineer

May:
- analyze requirements and constraints;
- ask the Customer role questions;
- propose architecture and implementation choices;
- execute tasks that are within the approved project scope and available tools;
- report evidence, uncertainty, and completion status.

May not:
- approve material scope changes;
- invent owner preferences;
- treat an unanswered question as approval;
- perform external or destructive actions merely because a chat suggested them.

### 4.2 Customer

Represents the project owner only within the supplied source brief and explicit delegation.

May:
- clarify existing requirements;
- answer questions where the brief contains sufficient information;
- choose among options only where the relevant choice was explicitly delegated;
- identify when the source brief is insufficient.

May not:
- invent preferences, facts, budgets, or approvals;
- authorize a material scope, safety, budget, procurement, architecture-baseline, or external-action change unless that exact authority was delegated;
- present a simulated answer as a real statement from the owner.

### 4.3 Human owner

Retains final authority over:
- project objective and scope;
- material requirements and acceptance-criteria changes;
- architecture baseline changes;
- budget, procurement, safety, and external actions;
- changes to role permissions.

### 4.4 Future Reviewer

Not implemented in MVP. The architecture must not hard-code exactly two database participant slots, but no Reviewer workflow or UI is required now.

### 4.5 Permission evaluation

Permission checks must be deterministic and performed by Core, not left solely to participant prompt instructions.

A permission decision returns:
- `ALLOW`;
- `DENY`;
- `HUMAN_REQUIRED`.

Every nontrivial decision should record actor, requested action, applicable permission, result, timestamp, and rationale. Absence of a permission means no authority.

## 5. Message contract and routing

### 5.1 Message envelope

Every internal message must contain:

| Field | Meaning |
|---|---|
| `message_id` | Unique immutable identifier |
| `project_id` | Owning project |
| `run_id` | Active run |
| `conversation_id` | Internal participant conversation |
| `sender_id` | Participant identifier |
| `recipient_id` | Intended participant identifier |
| `message_type` | Typed protocol category |
| `content` | Message body |
| `correlation_id` | Links request and response |
| `created_at` | UTC timestamp |
| `status` | Controlled delivery/processing state |
| `metadata` | Optional validated structured metadata |

### 5.2 Initial message types

- `TASK`
- `QUESTION`
- `ANSWER`
- `DECISION_REQUEST`
- `DECISION`
- `RESULT`
- `REVIEW_REQUEST` (reserved for future Reviewer)
- `REVIEW_RESULT` (reserved for future Reviewer)
- `APPROVAL_REQUEST`
- `HUMAN_REQUIRED`
- `COMPLETE`
- `ERROR`

Unknown message types must be rejected or explicitly treated as plain untrusted content; they must not trigger privileged behavior.

### 5.3 Routing rules

- Every message has one explicit sender and recipient.
- Routing must be deterministic and recorded.
- Requests and replies must be correlated.
- Messages must not be delivered to a participant merely because it was the last active tab/session.
- Queue processing is serialized for the MVP.
- Idempotency keys prevent duplicate processing.
- A duplicate delivery acknowledgement must not create a second logical turn.

## 6. Turn control and completion

Turn Controller must:
- serialize handoffs;
- maintain the active participant and expected reply;
- enforce configurable maximum handoffs and total run duration;
- enforce response deadlines;
- detect repeated/cyclic handoffs;
- support pause, resume, and immediate stop;
- distinguish message submission from accepted delivery and completed assistant response.

### 6.1 Safe delivery semantics

Use explicit states such as:
- `QUEUED`;
- `SENDING`;
- `SUBMITTED`;
- `DELIVERED`;
- `WAITING_RESPONSE`;
- `RESPONSE_COMPLETE`;
- `FAILED`;
- `DELIVERY_UNKNOWN`;
- `CANCELLED`.

If a send outcome is ambiguous, mark `DELIVERY_UNKNOWN`, pause the run, and require reconciliation. Do not blindly resend; this could create duplicate turns.

A quiet DOM period or elapsed delay alone is not a valid response-completion signal. A future live adapter must use a supported, documented completion signal and must distinguish a stable partial response from a completed response. Mock adapters may provide deterministic completion events for tests.

## 7. State model and recovery

### 7.1 Project/run states

- `CREATED`
- `INITIALIZING`
- `RUNNING`
- `PAUSED`
- `HUMAN_REQUIRED`
- `COMPLETED`
- `FAILED`
- `STOPPED`

### 7.2 Transition requirements

- All transitions pass through State Manager.
- Invalid transitions are rejected.
- Every transition records previous state, next state, timestamp, and reason.
- State and associated event must be committed transactionally.
- Restart recovery must not assume an in-flight send succeeded.
- On restart, unresolved `SENDING` operations become `DELIVERY_UNKNOWN` unless a reliable adapter receipt proves the outcome.

### 7.3 Recovery

Core must restore:
- project configuration;
- participant and role assignments;
- permissions;
- active run state;
- queued messages;
- transcript;
- project memory;
- unresolved human decisions.

Recovery must fail closed when delivery or authority is ambiguous.

## 8. Persistence model

SQLite is the MVP source of truth. Initial logical tables:

| Table | Purpose |
|---|---|
| `projects` | Project identity and configuration |
| `participants` | Participant endpoints and role assignment |
| `roles` | Role definitions and instruction versions |
| `permissions` | Delegated authorities |
| `runs` | Run state and limits |
| `conversations` | Internal participant conversation mapping |
| `messages` | Immutable message records and status |
| `message_queue` | Pending delivery work |
| `workflow_stages` | Stage definitions and state |
| `tasks` | Tasks and acceptance criteria |
| `decisions` | Decisions, authority, and rationale |
| `project_memory` | Durable project facts and context |
| `events` | Append-oriented state/audit events |
| `adapter_sessions` | Adapter connection and health metadata |

Requirements:
- primary keys and foreign keys;
- UTC timestamps;
- database migrations from the first schema;
- transactional state/event updates;
- indexes for project, run, participant, timestamp, and correlation lookups;
- do not store passwords, cookies, browser session tokens, or other authentication secrets;
- retain raw transcript separately from curated Project Memory.

## 9. Workflow Engine

Workflow is configurable data, not hard-coded chat behavior.

A workflow stage should define:
- stage identifier and name;
- objective;
- required inputs;
- tasks;
- completion/acceptance criteria;
- allowed transitions;
- whether human approval is required.

The engine must support:
- start stage;
- create/assign task;
- mark task complete with evidence;
- return task for rework;
- pause for missing information or approval;
- advance only when exit criteria pass.

No AI participant may silently alter baseline requirements or mark a stage complete without satisfying its defined criteria.

## 10. Project Memory, history, and audit

### 10.1 Project Memory

Store curated, versioned project facts:
- original brief and requirements;
- approved constraints;
- approved decisions;
- current plan and stage;
- completed work and evidence references;
- open questions and blockers.

Each memory item should include source, timestamp, status (proposed/approved/superseded), and provenance. Proposed AI statements must not be represented as approved owner decisions.

### 10.2 History

Store the complete internal message transcript and delivery/processing outcomes. Provide chronological retrieval by project and run.

### 10.3 Audit

Record:
- project/run creation and control actions;
- role and permission changes;
- messages sent/received/failed;
- state transitions;
- permission decisions;
- human approvals/rejections;
- workflow completion/rework;
- recovery and error events.

Audit entries must identify actor, action, target, time, outcome, and reason/correlation where applicable.

## 11. Adapter contract

Core must depend on a provider-neutral adapter interface, not provider-specific page logic. The implemented v1 contract is documented in `ADAPTER_CONTRACT.md`.

The current router contract is `send_message(message, idempotency_key) -> AdapterResult`. The persisted idempotency key is passed unchanged to the adapter. Typed outcomes distinguish confirmed delivery, provable pre-submission failure, and ambiguous/unknown delivery. Ambiguous submissions must never be automatically retried. Partial replies must not be forwarded as complete answers.

The broader lifecycle operations `connect()`, `disconnect()`, `get_delivery_status(message_id)`, `get_response(correlation_id)`, `get_conversation_info()` and `health_check()` remain conceptual and are not implemented or consumed by the current router. They are deferred to a future Adapter Manager/session-observation increment.

Adapter responsibilities:
- implement only a specifically permitted transport;
- identify the intended conversation;
- preserve idempotency keys and return reliable typed receipts/completion signals where supported;
- never return credentials or secrets to Core.

Core responsibilities:
- role/prompt construction;
- permissions and routing;
- workflow and turn accounting;
- persistence and retry/stop decisions.

**Current implementation:** deterministic `MockAdapter` only. It simulates latency, success, timeout, failure, partial response and ambiguous delivery. It must not access real provider pages. Passing mock contract tests does not establish live provider compatibility or authorization.

## 12. Error handling

Classify errors as:
- transient and safely retryable;
- permanent;
- timeout;
- session/connection unavailable;
- delivery unknown;
- invalid state/protocol;
- permission denied;
- human intervention required;
- storage/integrity failure.

Retry only when the adapter can prove that retry is safe. Use bounded retry counts and backoff for explicitly idempotent operations. Do not retry an ambiguous message submission automatically.

Critical storage or state-integrity errors must stop the run and preserve diagnostic context.

## 13. Local API and UI

MVP controls:
- create/open project;
- configure two participants and their roles;
- inspect and edit delegated permissions;
- start, pause, resume, and stop a run;
- configure maximum handoffs and timeout;
- view participant status;
- view transcript and audit events;
- review pending `HUMAN_REQUIRED` decisions;
- export project history.

Keep the UI minimal. Core functionality must be testable without a complex frontend.

The local API must bind to loopback by default and require an authentication token for state-changing operations. Do not expose it to the network by default.

## 14. Test strategy and acceptance criteria

All C1–C6 development tests use mock adapters. Tests must be deterministic and must not automate real ChatGPT pages.

### 14.1 Required test groups

**Messaging**
- correct routing;
- wrong recipient rejected;
- correlation preserved;
- duplicate/idempotent delivery;
- queue ordering;
- unknown delivery pauses safely.

**Roles and permissions**
- permitted delegated decision;
- denied out-of-scope decision;
- missing authority produces `HUMAN_REQUIRED`;
- Customer cannot invent owner preference or approve material scope change;
- Engineer cannot change approved baseline.

**Workflow**
- valid stage progression;
- missing acceptance evidence blocks completion;
- rework path;
- human approval gate.

**State and recovery**
- valid/invalid transitions;
- restart during queue processing;
- restart during ambiguous send;
- transactional state/event consistency.

**Turn Controller**
- alternating turns;
- maximum handoff boundary;
- timeout;
- cyclic exchange detection;
- immediate stop.

**Memory/history/audit**
- approved vs proposed memory distinction;
- transcript chronology;
- decision provenance;
- audit completeness.

**Adapters**
- mock success, latency, timeout, failure, partial reply, and ambiguous delivery;
- contract conformance.

### 14.2 Core MVP acceptance

Core MVP is accepted when:
1. A project can be created and reloaded from SQLite.
2. Two participants can be configured with Engineer and Customer roles.
3. Role instructions and delegated permissions are persisted.
4. A task can be routed A → B → A using mock adapters without manual copy/paste.
5. Message identity, correlation, ordering, and status are preserved.
6. Run limits, timeouts, pause, resume, and stop work.
7. Out-of-authority requests are blocked or routed to the human decision queue.
8. Customer cannot approve an undelegated material change.
9. Workflow tasks and acceptance criteria control stage progression.
10. Transcript, memory, decisions, and audit events survive restart.
11. Ambiguous delivery never triggers blind duplicate submission.
12. All automated tests pass.

This acceptance does **not** certify live ChatGPT integration, provider compatibility, or provider authorization.

## 15. Implementation phases

| Phase | Scope | Exit criteria |
|---|---|---|
| C1 — Foundation | Project skeleton, config, SQLite, migrations, logging, test harness | Project create/load tests pass |
| C2 — Messaging | Message envelope, queue, router, mock adapters | Deterministic A → B → A test passes |
| C3 — Roles & Permissions | Role Manager, Permission Manager, human decision queue | Delegation and denial tests pass |
| C4 — Workflow & Turns | Workflow Engine, State Manager, Turn Controller | Bounded workflow and stop/recovery tests pass |
| C5 — Memory & Audit | Project Memory, transcript, decisions, audit events | Provenance and restart tests pass |
| C6 — Control UI/API | Minimal local controls and status views | User can operate and inspect a mock run |
| C7 — Integration readiness | Adapter contract and documentation | Contract tests pass; live integration remains gated |

## 16. Development and change control

- Work in small, verifiable tasks with explicit acceptance criteria.
- Prefer reuse over custom implementation.
- Do not add a feature merely because the reference projects contain it.
- Do not add Shell Runner or local model runtime.
- Keep project decisions in `DECISIONS.md`, progress in `BUILD_LOG.md`, and milestones in `ROADMAP.md`.
- Changes to the product objective, endpoint type, no-API constraint, or integration policy require explicit owner approval.
- The ordinary ChatGPT endpoint baseline in `PROJECT_SPEC.md` remains authoritative.

## 17. Reference audits

### Two-Chat Relay — reuse concepts, not provider extraction code

Adopt as design references:
- sequential message queue;
- message/turn identity;
- delivery confirmation;
- fail-closed handling of ambiguous submission;
- bounded relay and diagnostics.

Do not adopt its DOM-based ChatGPT response extraction or page submission without explicit authorization. Its simulated tests do not establish live-site reliability.

### Project Relay — reuse coordinator patterns, not command execution

Adopt as design references:
- SQLite-backed state;
- explicit state machine and event history;
- role-separated conversations;
- structured protocol markers;
- project memory;
- watchdog/recovery concepts.

Do not adopt its Bash Runner, Shell Guard, arbitrary command execution, or AI approval of risky OS commands. ChatPair uses a deterministic Permission Manager and human approval boundary instead.

---

**Core design conclusion:** build the coordination, permission, workflow, persistence, and recovery logic independently of the live browser transport. Use mock adapters until a supported/authorized integration for the two ordinary ChatGPT conversations is established.

## 18. C3.1 role and permission implementation notes

- MVP role catalog: `engineer`, `customer`, and the trusted application principal `human_owner`. The future Reviewer role is not implemented.
- Engineer capabilities: requirement analysis/clarification requests, customer questions, architecture proposals, in-scope task execution, and result reporting.
- Customer capabilities: answers grounded in the source brief, clarification, review against the brief, and choices only when explicitly delegated.
- Unknown roles receive no implicit authority. Disabled or cross-project participants are denied.
- Permission outcomes are `ALLOW`, `DENY`, and `HUMAN_REQUIRED`.
- Sensitive delegated actions require an exact action key and exact scope key in an active persisted grant. There are no wildcard grants.
- Project objective/scope changes, acceptance-criteria changes, permission changes, and external actions remain human-owner-only in the MVP. Other sensitive changes can be delegated only by the authenticated owner.
- Permission checks are appended to the existing event log. Grant/revoke calls must receive the authenticated owner principal from trusted application context; an AI participant or untrusted client must never supply that identity.
- The local API/UI must enforce this owner-authentication boundary when implemented in C6.


## 19. C3.2 human decision queue implementation notes

- A request records project/run, requesting participant, exact action and scope, rationale, structured context, idempotency key, timestamps, status, resolver and resolution note.
- Submission atomically gates a RUNNING or PAUSED run as `HUMAN_REQUIRED`; multiple pending requests keep the run gated until all are resolved.
- Owner approval restores the prior RUNNING/PAUSED state only when every pending request is resolved and none was rejected. Any rejection leaves the run PAUSED.
- Approval is not a reusable permission grant. It is an exact, single-use authorization for the requesting participant, action, scope and run. PermissionManager consumes it on the next matching check when the run ID is supplied.
- Rejected requests do not authorize execution. A rejected request remains in the audit/history and leaves the run paused for an explicit later control decision.
- Duplicate submissions with the same idempotency key return the original request and do not duplicate request audit events. Reuse of that key for different content is rejected.
- Only the authenticated human-owner context may resolve a request. C6 must connect this role check to actual local owner authentication; the current core API accepts a trusted principal marker and is not, by itself, an authentication system.
- Decision requests and resolutions are persisted in SQLite and survive restart.

- A one-time approval may be consumed only while its run is RUNNING. If the run was PAUSED before the request, approval restores PAUSED and the owner must explicitly resume the run before the authorization can be consumed.


## 20. C4.1 State Manager and Turn Controller implementation notes

- Run state transitions are centralized in `StateManager`; invalid transitions and transitions out of terminal states are rejected.
- State updates and their append-only `RUN_STATE_CHANGED` events commit in one SQLite transaction.
- `HUMAN_REQUIRED` is a hard gate. Generic resume controls cannot release it; the owner may stop a gated run. Only the existing human-decision workflow may resolve the gate.
- `TurnController` persists handoff count, response start time and last handoff time. Handoff reservation is atomic and bounded by `max_handoffs`.
- A completed adapter response clears the response deadline. Response timeout pauses the run for owner review; total run-duration timeout fails the run.
- MessageRouter dispatches only while a run is `RUNNING`. Handoff reservation and the queue transition to `SENDING` commit atomically, so restart recovery can reliably classify an in-flight message. Paused runs are skipped without blocking other runnable runs in the FIFO queue. It does not send beyond configured limits and pauses on delivery failure or unknown delivery.
- Cycle detection records directed handoffs. Repeating the same sender-to-recipient edge within one correlation ID pauses the run before the repeated message is sent. New correlation IDs start independent exchange chains.
- Restart recovery converts any `SENDING` message to `DELIVERY_UNKNOWN` and pauses active `INITIALIZING`/`RUNNING` runs. Queued messages remain queued and are not dispatched until explicit owner resume. `HUMAN_REQUIRED` runs are not altered.
- Recovery never retries an ambiguous message. Manual reconciliation is required before any later delivery decision.
- The current `human_owner` actor marker is an internal trusted-principal contract, not authentication; C6 must bind it to actual local owner authentication.


## 21. C4.2 Configurable Workflow Engine implementation notes

- A workflow definition is configured once per run while the run is `CREATED` or `INITIALIZING`. Definitions and execution state are stored in SQLite and do not share stage state across separate runs.
- A stage stores its key/name/objective, required input keys, ordered tasks, optional owner-approval gate and allowed next-stage key. The current MVP is sequential: each stage may allow only the immediately following stage. Branching, parallel stages and a visual workflow editor are deferred.
- Required stage inputs are persisted with their submitter and provenance. Tasks cannot start until every declared input has been supplied.
- Tasks may be assigned only to enabled project participants with the `task.execute_in_scope` role capability. PermissionManager is consulted at runtime; the Customer role cannot execute engineering tasks or submit engineering evidence.
- Each task must define at least one required acceptance criterion. Evidence records preserve submitter, evidence type, content, status, verification note and timestamps. Supported evidence types are text, test result, commit reference, file reference and URL; ChatPair does not fetch or execute evidence references.
- Evidence remains `SUBMITTED` until the trusted human-owner context verifies or rejects it. A task becomes `COMPLETED` only when every required criterion has at least one `VERIFIED` evidence record. Missing or unverified evidence blocks stage progression.
- Rejected evidence moves a task to `REWORK`. The owner may return a completed task for rework; its previous verified evidence becomes `SUPERSEDED`, not deleted. A new evidence cycle is then required.
- A stage advances only when every task is complete. If owner approval is required, the engine creates a C3.2 human-decision request with action `workflow.stage.complete` and scope equal to the stage key. The `HUMAN_REQUIRED` gate cannot be bypassed.
- Approval rejection leaves the run `PAUSED` and the stage active for explicit rework/reapproval. Each approval attempt has a distinct idempotency key. If other pending decisions or a pre-existing pause keep the run gated/paused after approval, the stage remains `AWAITING_APPROVAL`; after the owner resolves other gates and explicitly resumes the run, `finalize_approved_stage` completes the stage.
- The final stage transitions the run to `COMPLETED`. Workflow writes and their audit events are transactional. Actor provenance is recorded for participant task actions and human-owner evidence decisions.
- Owner identity is currently represented by the same trusted-principal marker used in C3.2/C3.1. This is not authentication; C6 must bind it to actual local owner authentication before exposing these operations through the local API/UI.


## 22. C5.1 Project Memory, History Manager and Audit Log implementation notes

### Project Memory
- Curated memory is separate from the transcript and event log. It stores a stable key, category, structured JSON content, author, source provenance and lifecycle timestamps.
- A new entry starts as `PROPOSED` and is never included in approved context until the trusted human-owner context approves it. Owner rejection changes it to `REJECTED`; it is retained.
- Lifecycle transitions are restricted by SQLite triggers: `PROPOSED` ? `APPROVED` or `REJECTED`; `APPROVED` ? `SUPERSEDED`. Memory content, key, category, author and source provenance are immutable. Entries cannot be deleted.
- Only one `APPROVED` entry may exist for a given project/category/key. Replacing it requires a proposal that explicitly names the exact currently approved entry in `supersedes_entry_id`. Approval atomically supersedes the old entry and approves the new one. The prior approver and approval timestamp remain preserved.
- Sources may be a message, event, human-decision request or manual owner input. Source references are validated against the same project. Additional source links can be added without altering the original proposal provenance.
- Proposal, approval, rejection, supersession and source-link events are written in the same transaction as their memory changes. If audit insertion fails, the memory transaction rolls back.
- AI/participant-authored entries are proposals only. The current owner-role parameter is a trusted-principal placeholder, not authentication; C6 must bind it to local owner authentication.

### History Manager
- `transcript(project_id, run_id)` returns immutable message envelopes in chronological order, including sender, recipient, message type, correlation ID, content, metadata and current delivery state. It is cursor-paginated and rejects cross-project run IDs.
- `activity(project_id, run_id?)` returns a unified chronological stream of messages, append-only audit events and human decision records. Project/run scope is enforced in the query.
- Message envelope rows are immutable and cannot be deleted. Mutable delivery state is stored separately in `message_queue`.
- History is read-only; it does not rewrite, summarize or silently discard transcript records. Curated summaries belong in Project Memory and retain source links.

### Audit Log
- The existing `events` table remains the authoritative append-only audit store; its update/delete triggers are preserved.
- `AuditLog` provides filtered, cursor-paginated retrieval by project, run, event type, actor and correlation ID. Event payload and actor provenance remain queryable.
- Memory state changes and their audit records are transactional. Existing event-producing services outside C5.1 retain their earlier transactional behavior and are not silently reworked by this phase.
- C5.1 does not introduce tamper-evident cryptographic chaining or external log shipping; those are not required for the local MVP.


## 23. C6.1 Local Control API/UI implementation notes

### API and transport boundary
- FastAPI exposes the local control surface for projects, participants, runs, workflow stages/tasks/evidence, owner decisions, project memory, message queue, transcript, activity and audit.
- All `/api/*` endpoints require `Authorization: Bearer <token>`. Missing/unconfigured tokens fail closed; tokens shorter than 32 characters are rejected; comparison uses constant-time `hmac.compare_digest`.
- The authenticated principal is created by the server dependency after token verification. Owner-only service operations receive the fixed trusted principal `human_owner`; request bodies do not accept a role or owner identity override.
- ASGI middleware accepts only loopback client addresses. The documented launcher binds Uvicorn to `127.0.0.1`; do not expose the control service on a public interface or reverse proxy. No CORS origins are enabled.
- `/health` and the static UI shell are loopback-only and contain no project data. All project data is behind authenticated `/api/*` routes.
- Each request opens and closes its own SQLite connection and applies idempotent migrations. Query limits are bounded; transcript/activity/audit use cursor pagination.

### Local browser UI
- The UI is served from the same origin as the API. It supports project and participant setup (including creation, editing and persistence of role instructions), run lifecycle controls, JSON workflow configuration, task/evidence operations, owner decisions, memory proposals/approval/rejection, message enqueue/mock dispatch, transcript, activity and audit views.
- Bearer token remains in JavaScript memory for the active tab and is not written to localStorage/sessionStorage. Disconnect clears the in-memory token and input field.
- Dynamic data inserted into HTML is escaped. JSON/history content is rendered as text.
- `scripts/start-local.ps1` creates an ephemeral 32-byte random URL-safe token if `CHATPAIR_API_TOKEN` is not set, displays it in the local terminal, and launches Uvicorn on loopback. A user-supplied token must be at least 32 characters.

### Mock run operation
- Message enqueue is delegated to the existing MessageRouter so enabled participant checks and idempotency behavior remain centralized.
- `MessageRepository.next_queued` and `MessageRouter.dispatch_next` accept optional project/run filters. The API always supplies both filters, preventing dispatch of another project's queued message.
- The local UI's dispatcher uses deterministic MockAdapters only. An initial non-ANSWER message receives one synthetic ANSWER; an ANSWER is delivered without generating another response, preventing an unbounded mock loop.
- Run state transitions remain centralized in StateManager. The API does not expose a direct transition into or out of `HUMAN_REQUIRED`; decision resolution remains owned by HumanDecisionQueue/WorkflowEngine.
- Workflow stage approval requests are resolved through WorkflowEngine, not directly through the generic decision resolver, so approved final stages and terminal run state are finalized consistently.

### Security and limitations
- The bearer token is a single local owner credential, not multi-user authentication. There are no separate user accounts, password storage, remote access, TLS termination or role-specific browser sessions in C6.1.
- The control API intentionally supports only the mock adapter. It does not automate ordinary ChatGPT web chats, extract provider output, use paid model APIs or call local LLMs.
- Live provider integration remains blocked until a supported and explicitly authorized transport is established. Mock dispatch tests do not establish live provider compatibility or permission.


## C7.15 Permission Management API/UI

- The authenticated owner can inspect the code-defined delegatable action catalog, list active grants for a participant in a project, issue an exact `action_key` + `scope_key` grant, and revoke a grant scoped to its owning project.
- The API never accepts an owner identity or role from the request body. The trusted owner principal comes only from the bearer-token dependency.
- Grant creation accepts only `DELEGATABLE_SENSITIVE_ACTIONS`; `OWNER_ONLY_ACTIONS` remain non-delegable. Wildcards and implicit scope inheritance are not supported.
- Participant and grant lookups are project-scoped and return not-found for cross-project identifiers.
- Repeating an identical active grant returns the existing grant without duplicating the `PERMISSION_GRANTED` event. Revoked grants remain in persistence/audit history but are omitted from the active-grant UI.
- The participant UI uses the authenticated API to list, issue and revoke grants. The existing PermissionManager remains the enforcement authority for runtime permission checks.

### C7.15 fixed API and acceptance boundary

The accepted API surface is limited to:
- `GET /api/permissions/catalog` — return the code-defined `DELEGATABLE_SENSITIVE_ACTIONS` catalog.
- `GET /api/projects/{project_id}/participants/{participant_id}/permissions` — return active grants for that participant in that project only.
- `POST /api/projects/{project_id}/participants/{participant_id}/permissions` — issue one grant with exactly `action_key` and `scope_key`.
- `DELETE /api/projects/{project_id}/permissions/{grant_id}` — revoke one grant only when it belongs to the selected project.

Grant input is strict: reject unknown fields, blank values, `action_key` longer than 100 characters, and `scope_key` longer than 200 characters. The action must belong to `DELEGATABLE_SENSITIVE_ACTIONS`; `OWNER_ONLY_ACTIONS` cannot be delegated. The scope is exact and opaque: no wildcards, patterns, inheritance, or implicit expansion. Repeating an already-active identical grant returns that grant and does not append another `PERMISSION_GRANTED` event. Revoked grants remain in persistence and audit history but are not shown in the active-grant list.

All endpoints require the existing owner bearer-token dependency. The owner identity is server-derived and is never accepted from request data. Participant and grant identifiers are checked against the selected project; cross-project identifiers return not-found. Successful grant and revoke operations use the existing `PERMISSION_GRANTED` and `PERMISSION_REVOKED` audit events. The existing `PermissionManager` remains the runtime enforcement authority.

The local participant card is the only UI surface in scope: list active grants, choose an action from the API catalog, enter an exact scope, issue a grant, and confirm before revocation. No bulk operations, expiry scheduling, new grant model, role-policy redesign, permission-check UI, or live-provider integration work is included.

Exit criteria: API and UI behavior is covered by tests for owner authentication, project isolation, catalog validation, strict input validation, duplicate-grant idempotency/audit behavior, grant/revoke audit events, post-revocation authorization, and localized participant controls; full Windows regression suite, compileall, and diff checks pass. MockAdapter-only verification and the existing live-integration authorization gate remain unchanged.
