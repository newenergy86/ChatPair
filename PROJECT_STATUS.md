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


## G1 source-level decision (2026-12-07)

- Source inspection confirmed R-01 reads ChatGPT messages from DOM and returns them via local HTTP API.
- Source inspection confirmed R-02 reads ChatGPT Output through a page-context conversation API, clipboard/Copy button, and DOM fallback; it also exposes session HTML and arbitrary page-evaluation routes.
- Current OpenAI Terms of Use effective 2026-01-01 prohibit automatically or programmatically extracting data or Output. The official page states EEA users are governed by the linked regional terms; the EEA terms surfaced by the official source contain the same restriction.
- **Decision:** Do not install or run either candidate for unattended ChatGPT response extraction absent explicit authorization. A local bridge does not remove the terms restriction. Do not try alternative extraction mechanisms such as clipboard, screenshots/OCR, or accessibility tree as a workaround.
- R-01 and R-02 are rejected for the ChatGPT MVP under the current published terms. No runtime tests will be conducted for that use case.
- Next: investigate an explicitly authorized integration or alternative provider whose terms permit automated chat interaction. Human-mediated transfer is a fallback for testing dialogue protocol only, not the unattended MVP.


## Provider screening update (2026-12-07)

- Confirmed the Europe Terms of Use apply to EEA residents and expressly prohibit automatic/programmatic extraction of data or Output. Source: https://openai.com/policies/eu-terms-of-use/ (updated 2026-01-16).
- Initial alternative-provider screening also found material restrictions: Qwen Studio prohibits automated interaction/extraction; DeepSeek prohibits copying content through automatic setups; Google restricts automated access where it violates page machine-readable instructions. Gemini first-party browser tasks do not automatically authorize third-party browser bridges.
- Therefore, switching the provider inside Browser AI Bridge is not an adequate solution by itself.
- Current research direction: investigate officially supported first-party agent/task workflows and explicitly authorized integrations. A local/self-hosted chat UI is a possible alternative only if the owner agrees to changing the premise from hosted ChatGPT chats.


## First-party capability review (2026-12-07)

- New ChatGPT group chats were retired for new creation/joining on 2026-07-09.
- Shared Projects support separate chats and branching, not synchronous co-authoring in one chat.
- Scheduled Tasks do not provide a trigger on another ChatGPT chat's response; event triggers are limited to supported connected apps.
- Workspace Agents and Team Tasks are documented for Business/Enterprise workspaces and are not a confirmed personal consumer chat-pair capability.
- Current first-party consumer features reviewed do not provide the requested autonomous relay between two separate ChatGPT chats.
- Combined with the Terms of Use restriction on programmatic Output extraction, the original ChatGPT-only, no-model-API autonomous MVP has no confirmed permitted implementation path at this time.
- **Owner decision required before changing project premise:** (A) retain ChatGPT chats and accept a human-mediated handoff (not autonomous MVP), or (B) retain autonomy/no paid model API and evaluate local/self-hosted chat agents, or (C) obtain an explicitly authorized integration/exception.
