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


## 8. Conditional first-party integration candidate — MCP Events

This is a research candidate only; it does not change the D-010 baseline.

OpenAI documents MCP Events for ChatGPT Work chats. A custom MCP server can expose message-routing tools and publish signed webhook events to separately subscribed Work chats. A possible arrangement is:

```text
ChatGPT Work A  <---- MCP Events / MCP tools ---->  ChatPair MCP server
                                                    |
ChatGPT Work B  <---- MCP Events / MCP tools -------+
```

Potential server operations:
- `send_message(run_id, target_chat, message, correlation_id)`
- `read_next_message(run_id, chat_id)`
- `acknowledge_message(message_id)`
- `get_run_state(run_id)`
- `stop_run(run_id)`

Each Work chat would subscribe to its own inbound-message event. The coordinator would enforce run limits, ordering/idempotency, timeouts, transcript persistence, and stop state. ChatGPT's event subscription would deliver a message to the subscribed Work chat; the chat would then use the MCP tools to process and reply.

**Eligibility and scope gates**
- MCP Events is documented for Work chats, not ordinary Chat-mode chats.
- Full custom MCP write access is currently documented for Business and Enterprise/Edu; Pro is read/fetch only, and Go is not listed.
- The current ChatGPT Go plan therefore does not meet the published requirements for this route.
- The owner must explicitly approve both Work chats as endpoints and access to an eligible workspace before implementation.
- No paid model-provider API is required by the proposed relay design, but workspace-plan cost and hosting costs are separate and not approved.

**Status:** Conditional lead only. Do not implement, deploy, or modify the ordinary Chat endpoint baseline until the owner approves the two gates and the intended-use boundary is confirmed.


## 9. Disposition of the MCP Events candidate

The Work-chat MCP Events architecture in Section 8 is **rejected for this project by owner decision D-012**.

- Do not implement or deploy it.
- Do not migrate endpoints to Work chats.
- Do not obtain Business or Enterprise/Edu access for this route.
- The active architecture remains two ordinary Chat-mode conversations.
- Any future integration proposal must preserve this endpoint mode and must demonstrate both autonomous inbound delivery to the second ordinary chat and a supported reply path, without extracting ChatGPT Output.
