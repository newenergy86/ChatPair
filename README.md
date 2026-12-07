# ChatPair

**Status:** Initiation (G0)  
**Repository:** https://github.com/newenergy86/ChatPair

ChatPair coordinates two or more existing AI chat sessions through their normal web interfaces, without using a paid model API. The initial MVP focuses on reliable unattended message handoff between two separate ChatGPT conversations. The design should permit a later independent reviewer agent without requiring a redesign.

## Current objective

Prove that two normal ChatGPT browser sessions can exchange messages automatically and safely, with bounded dialogue, observable state, and recoverable progress.

## Constraints

- No model-provider API is required or assumed.
- Use existing, maintained projects wherever practical; prefer adopt/configure/adapt/combine over new development.
- Initial target environment: the user's Windows 10 desktop. Do not make the architecture Windows-only.
- Browser automation must use the user's existing authenticated sessions and must not extract credentials or bypass access controls.
- Preserve clear human stop/approval controls.
- Keep the first implementation to two agents. Additional agents are a future extension.
- Follow the canonical Engineering Workflow and its operational Skill Pack rather than defining a competing process.

## Project records

- [Project specification](PROJECT_SPEC.md)
- [Architecture](ARCHITECTURE.md)
- [Roadmap](ROADMAP.md)
- [Research register](RESEARCH.md)
- [Decision log](DECISIONS.md)
- [Build log](BUILD_LOG.md)
- [Project status](PROJECT_STATUS.md)
- [Agent instructions](AGENTS.md)

## Current state

G0 initiation documents are being established. No implementation has been selected or started. Candidate repositories must be inspected and tested before adoption.
