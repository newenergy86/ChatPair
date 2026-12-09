# ChatPair — Project Status

**Last updated:** 2026-12-09  
**Lifecycle:** Core specification / pre-implementation  
**Overall status:** Core design recorded; live ordinary Chat-mode relay remains blocked pending an authorized integration path.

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
- No code, dependencies, runtime, or browser extension have been installed or tested as part of this specification update.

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

## Next action

**C1.1 — Foundation:** create the Python Core skeleton, configuration, SQLite connection, migration baseline, logging and pytest setup. Acceptance: the application starts, creates a project record, reloads it after restart, and passes focused tests.

## Verification record

- GitHub repository records inspected before this update.
- Core specification added and project architecture/roadmap/status prepared for mock-adapter development.
- No runtime code or integration tests performed during this documentation task.
- No browser bridge installed or run; no credentials/session tokens accessed.
- No paid model-provider API used.
