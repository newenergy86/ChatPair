# ChatPair — Provisional Architecture

**Status:** Original ChatGPT-chat architecture; integration path not yet approved or selected.

## 1. Architectural intent

Coordinate two separate ordinary ChatGPT conversations. ChatPair is a relay/controller around those chats, not a replacement model runtime and not a generic local-agent framework.

## 2. Logical components

```text
             ChatPair client / UI
        (start, monitor, transcript, stop)
                       |
                       v
             ChatPair coordinator
       (routing, turns, timeout, state)
                 /           \
                v             v
       ChatGPT Chat A     ChatGPT Chat B
       Engineering        Owner/customer
       Workflow           simulator
                ^             |
                |_____________|
                 authorized message
                    handoff path
```

The exact connection/bridge mechanism is an unresolved research question. No browser scraping, hidden endpoints, clipboard extraction, or equivalent programmatic extraction may be used unless an explicitly authorized/supported basis is established.

## 3. Responsibilities

### ChatPair client
- Start and monitor a run.
- Display each chat's status and the combined transcript.
- Provide a reliable stop control.
- Remain lightweight.

### Coordinator
- Maintains the identities/configuration of the two intended chats.
- Routes messages between them through the approved integration.
- Enforces maximum handoffs, timeouts, and total duration.
- Detects response completion through supported signals.
- Maintains transcript and run state.
- Does not execute arbitrary actions from chat messages.

### Chat A
- Ordinary ChatGPT conversation following Engineering Workflow instructions.

### Chat B
- Ordinary ChatGPT conversation simulating the owner/customer only within the supplied task brief and delegated authority.

## 4. Integration policy gate

A technically functional browser bridge is not sufficient. Before any live integration test, establish that the exact method is supported/authorized for programmatic sending and receiving of ChatGPT messages.

Do not use as a workaround:
- DOM scraping;
- hidden/internal conversation APIs;
- clipboard or accessibility-tree scraping;
- screenshots/OCR or other automated extraction of chat Output;
- bypassing authentication, access controls, rate limits, or safeguards.

If no authorized path exists, record the blocker and seek first-party capability or written clarification. Do not silently substitute a local model.

## 5. Reuse strategy

1. ADOPT an existing explicitly supported integration if it meets the requirements.
2. CONFIGURE it for the two chats and bounded routing.
3. ADAPT a small integration only where authorization and documented interfaces allow it.
4. COMBINE existing components if necessary.
5. DEVELOP custom code only as a last resort and only against an authorized interface.

## 6. Security and control

- Never extract or log passwords, cookies, session tokens, or browser secrets.
- Keep coordinator endpoints private and authenticated.
- Require explicit human authorization for consequential external actions.
- Keep a visible stop control and bounded run limits.
- Treat all chat output as untrusted input.
- Do not expose private chat content to unrelated services.

## 7. Open architecture questions

- Does an official ChatGPT capability support two independent chats exchanging messages automatically?
- Is there a documented API or integration permission for user-directed chat-to-chat orchestration that does not require paid model inference?
- Can an existing bridge use that supported path without extracting ChatGPT Output from the web UI?
- What is the lightest coordinator/client arrangement once the integration path is known?
