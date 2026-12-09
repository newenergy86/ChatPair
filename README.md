# ChatPair

**Status:** Core specification recorded; mock-based Core implementation is next.  
**Repository:** https://github.com/newenergy86/ChatPair

ChatPair is intended to coordinate **two ordinary ChatGPT conversations**. It is not a project to replace ChatGPT with locally hosted models or to build a generic multi-agent framework.

## Current objective

Provide an automatic coordinator/bridge between two separate ChatGPT chats:
- Chat A follows the Engineering Workflow and acts as the Engineer.
- Chat B simulates the customer/project owner within explicitly delegated authority.
- ChatPair routes messages, detects completed replies through a supported method, enforces bounded turns/timeouts/stop, and records the transcript.

Manual copy/paste is unacceptable. Paid model-provider APIs are outside the approved constraints.

## Constraints

- Preserve ordinary ChatGPT chats as the two agent endpoints.
- Autonomous message exchange is mandatory; no manual message transfer.
- No paid model-provider API.
- Do not use browser automation or programmatic extraction of ChatGPT Output unless an explicitly authorized/supported basis is established.
- Do not bypass platform safeguards, access controls, rate limits, or other restrictions.
- Do not migrate to Work chats or Business/Enterprise/Edu for this project (D-012).
- Do not replace ChatGPT with local/self-hosted model agents.
- Keep a human stop control and owner approval boundaries.
- Keep the MVP to two chats. A third independent Reviewer is a future extension.
- Follow the canonical Engineering Workflow and its operational Skill Pack.

## Feasibility status

The product concept is clear, but live integration remains blocked: no supported way has been identified to automatically exchange messages between two ordinary consumer ChatGPT chats under the no-paid-API constraint.

Core development may proceed independently using deterministic mock adapters. This does not authorize or establish live browser integration.

## Project records

- [Product specification](PROJECT_SPEC.md)
- [Core technical specification](CORE_SPEC.md)
- [Architecture](ARCHITECTURE.md)
- [Roadmap](ROADMAP.md)
- [Research register](RESEARCH.md)
- [Decision log](DECISIONS.md)
- [Build log](BUILD_LOG.md)
- [Project status](PROJECT_STATUS.md)
- [Agent instructions](AGENTS.md)
