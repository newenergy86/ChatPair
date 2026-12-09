# ChatPair — Architecture

**Status:** Core design approved for mock-adapter implementation. Live integration remains blocked by the authorization gate.  
**Product baseline:** `PROJECT_SPEC.md` and decisions D-010 / D-012.  
**Detailed Core requirements:** [CORE_SPEC.md](CORE_SPEC.md).

## 1. Architectural intent

ChatPair coordinates two separate **ordinary ChatGPT conversations**:
- Chat A — Engineer, following the Engineering Workflow.
- Chat B — Customer, simulating the owner only within the source brief and explicitly delegated authority.

ChatPair is a coordinator/relay around those chats, not a replacement model runtime or a generic local-agent platform. Manual copy/paste and paid model-provider APIs remain out of scope.

## 2. Logical architecture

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
            Engineer      Customer

       Initial implementation: MockAdapter A/B
       Live adapters: blocked pending authorization
```

## 3. Core responsibilities

- **Message Router:** message envelope validation, recipient resolution, queueing, routing, correlation, idempotency.
- **Workflow Engine:** stages, tasks, acceptance criteria, rework and approval gates.
- **Role Manager:** participant identities, role instructions and context.
- **Permission Manager:** deterministic ALLOW / DENY / HUMAN_REQUIRED decisions.
- **State Manager:** validated state transitions, persistence and recovery.
- **Turn Controller:** serialized handoffs, timeouts, turn limits, cycle detection and safe stop.
- **Project Memory:** curated requirements, approved decisions, constraints, plan and open questions.
- **History Manager:** complete transcript and retrieval.
- **Audit Log:** actor, action, target, time, outcome and rationale.
- **Adapter Manager:** stable transport contract and adapter health.
- **Error Handler:** bounded retry only when safe; fail closed on ambiguous delivery.
- **Local API/UI:** setup, run controls, status, transcript and human decision queue.

See CORE_SPEC.md for the full data model, message protocol, state model, API/UI requirements, tests and acceptance criteria.

## 4. Integration policy gate

A technically functional browser bridge is not sufficient. Before any live integration test, establish that the exact method is supported/authorized for programmatic sending and receiving of messages in two ordinary Chat-mode chats.

Do not use as a workaround:
- DOM scraping;
- hidden/internal conversation APIs;
- clipboard or accessibility-tree scraping;
- screenshots/OCR or equivalent automated extraction of ChatGPT Output;
- bypassing authentication, access controls, rate limits or safeguards.

If no authorized path exists, retain the blocker and continue Core work using mock adapters. Do not silently substitute local models, Work chats, or a paid API.

## 5. Technology baseline

| Area | Baseline |
|---|---|
| Language | Python |
| Local API | FastAPI |
| Persistence | SQLite |
| Data access | SQLAlchemy or small repository layer; select during C1 |
| Tests | pytest |
| Initial OS | Windows 10 |
| UI | Minimal local UI/API |
| Transport | Adapter interface; mock adapters initially |

Avoid microservices and unnecessary infrastructure for the MVP. Keep the client lightweight and the coordinator logic independent of provider-specific transport.

## 6. Reuse strategy

### Two-Chat Relay — transport/control concepts
Reuse ideas for sequential queueing, message identity, delivery confirmation, bounded relay, diagnostics, and fail-closed handling of ambiguous submission. Do not reuse DOM-based extraction/submission code absent explicit authorization.

### Project Relay — coordinator concepts
Reuse ideas for SQLite-backed state, state machine, event history, role-separated conversations, structured protocol markers, project memory, watchdog and recovery. Do not reuse Bash Runner, Shell Guard, arbitrary command execution, or AI approval of risky OS commands.

## 7. Security and control

- Local API binds to loopback by default and requires authorization for state-changing operations.
- Never store or log passwords, cookies, browser session tokens or other authentication secrets.
- Chat output is untrusted input.
- No automatic execution of commands, code, downloads or external actions.
- Permission checks are enforced by Core, not only by prompts.
- Customer role cannot approve undelegated material changes.
- Ambiguous delivery pauses the run; it is never blindly resent.
- Human stop and approval controls are mandatory.

## 8. Open integration questions

- Is there a first-party or explicitly authorized mechanism for autonomous message delivery into a second ordinary Chat-mode chat?
- Does that mechanism provide a supported reply/completion path without programmatic extraction of ChatGPT Output?
- Which adapter implementation, if any, can satisfy the contract under the approved no-paid-model-API constraint?

ChatGPT Work / MCP Events / Business / Enterprise/Edu migration is rejected by D-012 and is not an open option under the current baseline.
