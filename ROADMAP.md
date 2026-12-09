# ChatPair — Roadmap

**Status:** Core specification recorded; Core implementation may proceed on mock adapters. Live ChatGPT integration remains blocked by the authorization gate.

## Product direction

ChatPair coordinates two ordinary ChatGPT conversations:
- Chat A — Engineer, following Engineering Workflow.
- Chat B — Customer/owner simulator with explicitly delegated authority.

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
| C1.1 | P1 | Create Core project skeleton, configuration, SQLite connection, migration baseline, logging and pytest setup | Project starts; create/load project tests pass |
| C1.2 | P1 | Define initial persistence models and repositories | Project, participant, run and event records persist and reload |
| C2.1 | P1 | Implement message envelope, queue and Message Router | Deterministic A → B → A mock relay passes |
| C2.2 | P1 | Implement MockAdapter contract and fault simulation | Success, delay, timeout, failure and ambiguous-delivery tests pass |
| C3.1 | P1 | Implement Role Manager and Permission Manager | Role and delegated-authority tests pass |
| C3.2 | P1 | Implement HUMAN_REQUIRED decision queue | Out-of-authority requests pause safely and become visible |
| C4.1 | P1 | Implement State Manager and Turn Controller | Limits, timeout, cycle detection, stop and recovery tests pass |
| C4.2 | P1 | Implement configurable Workflow Engine | Stage progression is controlled by acceptance criteria |
| C5.1 | P1 | Implement Project Memory, History Manager and Audit Log | Provenance, transcript and restart tests pass |
| C6.1 | P2 | Add minimal local control API/UI | User can configure and operate a mock run |
| C7.1 | P0 | Verify adapter contract and integration readiness | Contract tests pass; no live provider integration until policy gate clears |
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

**C1.1 — Foundation:** create the minimal Python project skeleton, configuration, SQLite connection, migration baseline, logging and test harness. Keep the first increment small and verify project creation/reload before adding messaging logic.

In parallel, G1.3 may continue as a separate, bounded research task. It must not block mock-based Core development and must not lead to unauthorized live browser automation.
