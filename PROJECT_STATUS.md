# ChatPair — Project Status

**Last updated:** 2026-12-07  
**Lifecycle:** G0 — Initiation  
**Overall status:** In progress

## Verified state

- Private repository exists and was confirmed empty before initialization.
- Engineering Workflow and Skill Pack sources were accessible through the connected GitHub integration.
- Both source packages reported version 0.1.0-draft.
- Initial objective and acceptance criteria have been drafted.

## Current baseline

- Initial scenario: two ChatGPT web sessions.
- Agent A: follows Engineering Workflow.
- Agent B: simulates the customer/owner only within explicitly delegated requirements and authority.
- No model-provider API.
- Windows 10 is the first test environment; portability is desirable.
- A third independent reviewer is a future extension, not MVP scope.
- Candidate solution and implementation architecture are not yet approved.

## Open items

- Owner review/approval of G0 documents.
- Candidate validation (G1.1–G1.2).
- Exact browser/profile and bridge selection.
- Operational limits for web UI automation.
- Handoff and completion protocol.

## Next action

G1.1 — inspect the candidate repositories and verify their implementation and safety claims. Do not implement custom code before the candidate comparison is complete.

## Verification record

- Repository existence/access: verified via GitHub integration.
- Empty initial contents: verified by contents endpoint returning 404 "repository is empty".
- G0 documentation commit: see repository history after creation.
- Runtime tests: not performed.

## G1 preliminary findings (2026-12-07)

- R-01 (OLmatter/chatgpt-bridge) is verified as a public MIT/Python project with a narrow multiple-ChatGPT-tab bridge, Tampermonkey userscript, and local monitor. It is the most direct technical candidate for a two-ChatGPT-tab pilot.
- R-02 (jeffrey-nz/browser-ai-bridge) is verified as a public MIT/Node.js project with recent activity, Playwright/CDP browser control, and multiple providers. Its ability to maintain and route two distinct ChatGPT conversations still requires source validation.
- Neither candidate has been installed or runtime-tested.
- Critical policy risk identified: OpenAI Terms of Use effective 2026-01-01 prohibit automatic/programmatic extraction of service data/output and circumvention of restrictions. This may block the exact ChatGPT response-reading design. Do not proceed to unattended extraction without a sound permission/policy assessment.
- Next: review relevant source files and terms/policy implications, then decide whether a limited compliant smoke test is permissible. If not, stop/redirect rather than building around disallowed extraction.
