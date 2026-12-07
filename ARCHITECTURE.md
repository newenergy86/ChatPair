# ChatPair — Provisional Architecture

**Status:** Research-stage proposal; not an approved implementation baseline.

## 1. Architectural intent

Use an existing browser automation/bridge solution wherever it satisfies the MVP. Add only the smallest coordinator logic needed to route messages and enforce run limits.

## 2. Logical components

```text
              Local coordinator
       (turn manager, limits, transcript)
                    |
              Bridge interface
          (adapter to selected solution)
               /          \
        Chat session A   Chat session B
        Workflow agent   Customer simulator

           Local run state / logs
```

The bridge interface is conceptual. The actual candidate may combine browser control, state detection, and transport differently.

## 3. Responsibilities

### Coordinator
- Owns the run state machine.
- Selects the next agent and destination.
- Enforces maximum handoffs, timeouts, and total duration.
- Detects completion markers and explicit handoff format.
- Maintains transcript and minimal recovery metadata.
- Provides a reliable manual stop.

### Browser bridge / adapter
- Identifies the two intended chat sessions.
- Sends text into the correct chat.
- Detects response generation and completion.
- Returns response text and a status/error.
- Does not expose credentials or authentication tokens to the coordinator.

### Chat sessions
- Keep separate identities, instructions, and conversation contexts.
- Produce structured handoff messages, not hidden control instructions.
- Are not trusted to execute commands or change coordinator configuration.

## 4. Run state machine (initial proposal)

```text
IDLE -> READY -> WAITING_A -> ROUTING_TO_B
                    ^               |
                    |               v
                ROUTING_TO_A <- WAITING_B
                    |
                    v
               CHECK_STOP
             /     |      \
        CONTINUE COMPLETE ERROR
```

The final state model must be validated against candidate bridge capabilities.

## 5. Extension strategy

Represent agents as configured endpoints with stable identifiers and roles, even though the MVP configures exactly two. This avoids hardcoding A/B into every component. A future reviewer can be added as a new role and routing policy, not as a new foundational architecture.

Do not implement multi-agent graph orchestration, dynamic agent spawning, or a complex plugin system in the MVP.

## 6. Security boundaries

- Use an existing user-authenticated browser session only through supported, user-controlled browser automation.
- Never read, export, log, or transmit passwords, cookies, session tokens, or local browser secrets.
- Keep coordinator endpoints bound to localhost unless a documented need requires otherwise.
- Do not automatically execute shell commands, code, downloads, or external actions from agent messages.
- Treat agent output as untrusted input.
- Require explicit human authorization for consequential external actions.

## 7. Open architecture questions

- Browser extension/userscript bridge versus Playwright/CDP control.
- Whether candidate projects can safely attach to an existing logged-in profile.
- How to identify response completion robustly.
- What is the least fragile way to target separate conversations.
- Whether the bridge itself already supplies orchestration or only low-level messaging.
- Persistence format and recovery semantics.

## 8. Architecture decision gate

No implementation approach is approved until candidate research records:
- repository identity, license, last activity, maintenance signals;
- supported providers and browsers;
- authentication/session handling model;
- message send/read and completion-detection behavior;
- dependencies and install complexity;
- current Windows 10 smoke-test result;
- security and platform-compatibility limitations;
- adoption recommendation (ADOPT / CONFIGURE / ADAPT / COMBINE / DEVELOP).