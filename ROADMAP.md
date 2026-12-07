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
| G1.2a | P0 | Owner decision on Work/Business migration | XS | Closed — rejected by owner; see D-012 |
| G1.3 | P0 | Research supported integration paths for ordinary Chat-mode chats only | M | Identify a documented/authorized way to deliver and receive messages autonomously without extracting ChatGPT Output; otherwise record blocker |
| G1.6 | P1 | Design bounded message-routing protocol | S | Message envelope, turn accounting, completion, timeout, stop behavior defined |
| G2.1 | P1 | Select minimum coordinator/client components | S | ADOPT / CONFIGURE / ADAPT / COMBINE / DEVELOP recommendation with evidence |
| G3.1 | P1 | Configure MVP and transcript persistence | M | Separate chat roles, bounded routing, status, stop, and transcript demonstrated |
| G4.1 | P0 | End-to-end MVP validation | M | At least 10 alternating handoffs, no manual transfer, no paid model API |
| G5.1 | P2 | Evaluate third independent reviewer chat | M | Separate proposal and owner approval; no MVP scope creep |

## Execution rules

- Preserve ordinary ChatGPT chats as the endpoints. Work chats and Business/Enterprise migration are rejected by D-012.
- No manual message transfer and no paid model-provider API.
- Do not use browser/UI automation that programmatically extracts ChatGPT Output unless explicitly authorized/supported.
- A technical bridge or provider listing does not establish permission.
- Do not replace ChatGPT with local/self-hosted model agents without explicit owner approval.
- Prefer ready-made supported solutions; custom development is a last resort.
- Each research activity must have a timebox and explicit exit criteria.
- Only the project owner approves material changes to scope, architecture baseline, or acceptance criteria.

## Current next task

G1.3 — research only supported/authorized mechanisms that preserve two ordinary Chat-mode conversations. MCP Events / Work chats / Business workspace migration are rejected. Do not implement browser extraction or substitute local agents. Keep the hard requirements intact.

## Deployment note

The coordinator/MCP server may be hosted separately from the user's workstation if required, but infrastructure placement is secondary to establishing plan eligibility and the approved ChatGPT endpoint mode. No host or recurring cost is approved.

## G1.3 follow-up — exact-fit candidate found, authorization gate not cleared

Reviewed `yunyizhang2202/two-chat-relay`, a Chrome extension explicitly designed to relay between two existing ChatGPT conversations. Source inspection confirms automatic DOM extraction of assistant output and DOM-based submission of the next message. Its README also warns about potential terms conflict and limits of simulated tests.

**Outcome:** technically strong fit, not eligible for adoption under the current authorization constraint. The earlier OLmatter and browser-ai-bridge candidates are also not proven broken; they remain rejected for the same extraction-method reason. No live ChatGPT test was performed.

Keep the objective unchanged. Resume implementation research only if a first-party or explicitly authorized mechanism for ordinary Chat-mode chats becomes available.
