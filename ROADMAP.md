# ChatPair — Roadmap

**Status:** Original two-ordinary-ChatGPT-chat objective preserved; conditional first-party MCP Events path identified.

## Product direction

ChatPair coordinates two ordinary ChatGPT conversations: an Engineering Workflow chat and a bounded customer/owner-simulator chat. Messages must pass automatically. Manual copy/paste is not acceptable, and paid model-provider APIs are outside the approved constraints.

Replacing the ChatGPT chats with local/self-hosted models or generic autonomous agents is a product-scope change and is not authorized.

## Roadmap

| ID | Priority | Task | Effort | Exit criteria |
|---|---|---|---|---|
| G0.1 | P0 | Establish objective, roles, constraints, acceptance criteria | S | Two ordinary ChatGPT chats and autonomous relay are explicit baseline |
| G1.1 | P0 | Review first-party ChatGPT capabilities | S | Supported features and gaps documented |
| G1.2 | P0 | Establish whether an authorized chat-to-chat integration path exists | M | Conditional MCP Events path documented; current-plan and endpoint-mode gates made explicit |
| G1.2a | P0 | Owner decision: retain ordinary Chat chats or approve Work chats + eligible workspace | XS | Explicit approval or rejection; no assumption or automatic scope change |
| G1.3 | P1 | Validate MCP Events eligibility and intended-use boundary if approved | S | Two Work chats, custom MCP write tools, and MCP Events confirmed available and suitable |
| G1.4 | P1 | Select/adapt minimum supported MCP server and coordinator | S | Smallest viable supported integration selected; no model-provider API |
| G1.5 | P1 | Run a bounded integration smoke test | M | Two separate eligible ChatGPT chats exchange messages autonomously through the supported event/tool path |
| G1.6 | P1 | Design bounded message-routing protocol | S | Message envelope, turn accounting, completion, timeout, stop behavior defined |
| G2.1 | P1 | Select minimum coordinator/client components | S | ADOPT / CONFIGURE / ADAPT / COMBINE / DEVELOP recommendation with evidence |
| G3.1 | P1 | Configure MVP and transcript persistence | M | Separate chat roles, bounded routing, status, stop, and transcript demonstrated |
| G4.1 | P0 | End-to-end MVP validation | M | At least 10 alternating handoffs, no manual transfer, no paid model API |
| G5.1 | P2 | Evaluate third independent reviewer chat | M | Separate proposal and owner approval; no MVP scope creep |

## Execution rules

- Preserve ordinary ChatGPT chats as the current endpoints unless the owner explicitly approves Work chats.
- No manual message transfer and no paid model-provider API.
- Do not use browser/UI automation that programmatically extracts ChatGPT Output unless explicitly authorized/supported.
- A technical bridge or provider listing does not establish permission.
- Do not replace ChatGPT with local/self-hosted model agents without explicit owner approval.
- Prefer ready-made supported solutions; custom development is a last resort.
- Each research activity must have a timebox and explicit exit criteria.
- Only the project owner approves material changes to scope, architecture baseline, or acceptance criteria.

## Current next task

G1.2a — owner decision on the conditional MCP Events path. OpenAI documents event delivery into Work chats through a custom MCP app, but current published eligibility requires a Business or Enterprise/Edu workspace for full custom MCP write access. The current ChatGPT Go plan and ordinary Chat-mode endpoint requirement do not meet that documented path. Do not proceed to implementation unless the owner explicitly approves both Work chats and eligible workspace access.

## Deployment note

The coordinator/MCP server may be hosted separately from the user's workstation if required, but infrastructure placement is secondary to establishing plan eligibility and the approved ChatGPT endpoint mode. No host or recurring cost is approved.
