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
| G1.3 | P0 | Continue bounded research for a supported/authorized integration for two ordinary Chat-mode chats | Documented/authorized send and receive path found, or blocker reaffirmed |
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
| C7.1 | P0 | Verify adapter contract and integration readiness | **COMPLETE** - v1 typed send contract, idempotency propagation and mock contract tests pass; lifecycle methods documented as deferred; live gate unchanged |
| G4.1 | P0 | Validate live MVP relay when and only when integration is authorized | At least 10 alternating handoffs, no manual transfer, no paid model API |
| G5.1 | P2 | Evaluate third independent Reviewer | Separate proposal and explicit owner approval |

## Execution rules

- Preserve ordinary ChatGPT chats as the MVP endpoints.
- No manual message transfer and no paid model-provider API.
- No browser/UI automation that programmatically extracts ChatGPT Output absent explicit authorization.
- Do not use Work chats, Business/Enterprise migration, local model agents, or Ollama as substitutes.
- Core may be developed and tested using deterministic mock adapters while G1.3 remains unresolved.
- Mock-adapter success does not prove live provider compatibility or permission.
- No Shell Runner or arbitrary OS command execution.
- Prefer reuse; custom code only where a documented gap exists.
- Each task has a bounded effort and explicit exit criteria.
- Only the owner approves material changes to scope, architecture baseline or acceptance criteria.

## Current next task

**G1.3 - Supported/authorized integration research:** continue only bounded research for a permitted way to connect the two ordinary Chat-mode chats. Core remains mock-only until the authorization gate clears.

G1.3 may continue as a separate, bounded research task. It does not authorize live browser automation and must not block mock-based Core development.


### UI.1 Friendly Workspace
- [x] Rebuild the interface around projects and the primary workflow.
- [x] Remove mandatory JSON configuration from routine use.
- [x] Move logs and low-level controls into diagnostics.
- [x] Clearly label MockAdapter and the absence of live chat connectivity.
- [ ] Verify the complete workflow in a browser.


### UI.2 - Dialogue Center
- [x] Make Dialogue the default and central project view.
- [x] Display the persisted conversation in chronological order with sender, recipient and delivery state.
- [x] Add message composition and queue processing through MockAdapter.
- [x] Verify a full mock request/reply exchange.
- [ ] Browser walkthrough and UX refinement.


### UI.3 - Guided Dialogue
- [x] Simplify message submission to one primary action.
- [x] Automatically process the mock request/reply cycle after submission.
- [x] Retain manual queue processing as a fallback.
- [x] Localize participant role labels.
- [ ] Browser walkthrough and visual polish.


### Runtime reliability
- [x] Fix SQLite thread-affinity failure in FastAPI request handling.
- [x] Add cross-thread regression test for request-scoped connections.


### UI.4 - Dialogue Control
- [x] Add pause and resume controls to the main dialogue view.
- [x] Add explicit finish and stop controls with confirmation.
- [x] Display handoff and timeout limits.
- [x] Preserve HUMAN_REQUIRED approval gate.
- [x] Fix localized participant role labels.
- [ ] Add owner-configurable run limits and deadline status handling in the UI.

### UI.5 - Participant Editor
- [x] Add project-scoped participant update operation.
- [x] Protect updates with the existing owner bearer-token authentication.
- [x] Add UI controls for editing name, role, instructions and enabled state.
- [x] Preserve participant identity and existing references.
- [x] Add API tests for update, authorization, project scope and role validation.
- [x] Verify edit/save persistence and enabled/disabled status indicators in the browser on Windows 10.
