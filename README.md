# ChatPair

**Status:** G1 — Research into supported ChatGPT chat orchestration  
**Repository:** https://github.com/newenergy86/ChatPair

ChatPair is intended to coordinate **two ordinary ChatGPT conversations**. It is not a project to replace ChatGPT with locally hosted models or to build a generic multi-agent framework.

## Current objective

Provide an automatic bridge/coordinator between two separate ChatGPT chats:
- Chat A follows the Engineering Workflow and acts as the engineering executor.
- Chat B simulates the customer/project owner within explicitly delegated authority.
- ChatPair routes messages between the chats, detects completed replies, enforces bounded turns/timeouts/stop, and records the transcript.

Manual copy/paste is unacceptable. Paid model-provider APIs are outside the approved constraints.

## Constraints

- Preserve ordinary ChatGPT chats as the two agent endpoints.
- Autonomous message exchange is mandatory; no manual message transfer.
- No paid model-provider API.
- Do not use browser automation or programmatic extraction of ChatGPT Output unless an explicitly authorized/supported basis is established.
- Do not bypass platform safeguards, access controls, rate limits, or other restrictions.
- Prefer an existing supported integration or ready-made bridge; custom development is a last resort.
- Keep a human stop control and owner approval boundaries.
- Keep the MVP to two chats. A third independent reviewer is a future extension.
- Follow the canonical Engineering Workflow and its operational Skill Pack.

## Important feasibility status

The intended product concept is clear, but the implementation path is currently blocked: research has not identified a supported way for a third-party coordinator to automatically read and relay replies between two ordinary consumer ChatGPT chats under the no-paid-API constraint. This must be resolved through an explicitly supported/authorized integration or a first-party product capability. Do not silently substitute local/self-hosted model agents.

## Project records

- [Project specification](PROJECT_SPEC.md)
- [Architecture](ARCHITECTURE.md)
- [Roadmap](ROADMAP.md)
- [Research register](RESEARCH.md)
- [Decision log](DECISIONS.md)
- [Build log](BUILD_LOG.md)
- [Project status](PROJECT_STATUS.md)
- [Agent instructions](AGENTS.md)
