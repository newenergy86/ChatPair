# ChatPair — Roadmap

**Status:** Restored to the original two-ChatGPT-chat product objective.

## Product direction

ChatPair coordinates two ordinary ChatGPT conversations: an Engineering Workflow chat and a bounded customer/owner-simulator chat. Messages must pass automatically. Manual copy/paste is not acceptable, and paid model-provider APIs are outside the approved constraints.

Replacing the ChatGPT chats with local/self-hosted models or generic autonomous agents is a product-scope change and is not authorized.

## Roadmap

| ID | Priority | Task | Effort | Exit criteria |
|---|---|---|---|---|
| G0.1 | P0 | Establish objective, roles, constraints, acceptance criteria | S | Two ordinary ChatGPT chats and autonomous relay are explicit baseline |
| G1.1 | P0 | Review first-party ChatGPT capabilities | S | Supported features and gaps documented |
| G1.2 | P0 | Establish whether an authorized chat-to-chat integration path exists | M | Official documentation or written authorization for send/receive relay, or blocker clearly confirmed |
| G1.3 | P1 | Search for ready-made bridges compatible with the authorized path | S | Candidate and exact integration method documented; no unauthorized extraction |
| G1.4 | P1 | Design bounded message-routing protocol | S | Message envelope, turn accounting, completion, timeout, stop behavior defined |
| G1.5 | P1 | Run a bounded integration smoke test | M | Two separate ChatGPT chats exchange messages autonomously through the authorized path |
| G2.1 | P1 | Select minimum coordinator/client components | S | ADOPT / CONFIGURE / ADAPT / COMBINE / DEVELOP recommendation with evidence |
| G3.1 | P1 | Configure MVP and transcript persistence | M | Separate chat roles, bounded routing, status, stop, and transcript demonstrated |
| G4.1 | P0 | End-to-end MVP validation | M | At least 10 alternating handoffs, no manual transfer, no paid model API |
| G5.1 | P2 | Evaluate third independent reviewer chat | M | Separate proposal and owner approval; no MVP scope creep |

## Execution rules

- Preserve ordinary ChatGPT chats as the endpoints.
- No manual message transfer and no paid model-provider API.
- Do not use browser/UI automation that programmatically extracts ChatGPT Output unless explicitly authorized/supported.
- A technical bridge or provider listing does not establish permission.
- Do not replace ChatGPT with local/self-hosted model agents without explicit owner approval.
- Prefer ready-made supported solutions; custom development is a last resort.
- Each research activity must have a timebox and explicit exit criteria.
- Only the project owner approves material changes to scope, architecture baseline, or acceptance criteria.

## Current next task

G1.2 — determine whether an explicitly authorized integration path exists for automatically sending messages to and receiving replies from two ordinary ChatGPT chats, without paid model-provider API calls. If none exists, preserve the blocker rather than changing the product premise.

## Deployment note

The coordinator/client may be hosted separately from the user's workstation if required, but infrastructure placement is secondary to establishing a permitted ChatGPT integration path. No host or recurring cost is approved.
