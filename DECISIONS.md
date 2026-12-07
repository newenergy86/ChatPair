# ChatPair — Decision Log

## D-001 — Project objective and initial agent count

- **Status:** Proposed for owner confirmation
- **Date:** 2026-12-07
- **Decision:** Build a coordinator for existing web-based AI chat sessions without model-provider APIs. The initial use case is exactly two chats: a workflow/engineering agent and a customer/owner-simulator agent.
- **Rationale:** Directly addresses the user's need to automate collaboration between ordinary chats without requiring API access.
- **Consequences:** MVP is limited to two sessions, but architecture should avoid unnecessary fixed two-agent assumptions.
- **Future option:** A third independent reviewer may later inspect the converged output. This is not part of MVP.
- **Approval boundary:** The simulator does not acquire real owner authority. Human approval remains mandatory for material baseline changes.

## D-002 — Initial operating environment

- **Status:** Proposed for owner confirmation
- **Date:** 2026-12-07
- **Decision:** Windows 10 is the first validation environment. The project should remain as platform-independent as practical.
- **Rationale:** The user's current machine runs Windows 10; future OS choices may differ.
- **Consequences:** Do not assume Windows 11 features. Record OS-specific setup separately from core logic.

## D-003 — Engineering process

- **Status:** Proposed for owner confirmation
- **Date:** 2026-12-07
- **Decision:** Follow the current canonical Engineering Workflow and Engineering-Workflow-Skill. ChatPair-specific files describe only project requirements and decisions.
- **Rationale:** Avoid duplicated or conflicting engineering governance.
- **Consequences:** This repository links to canonical process sources and records the adopted versions.

## D-004 — Do not use third-party browser bridges to extract ChatGPT Output without explicit authorization

- **Status:** Adopted as project safety constraint; owner may revisit if written permission or an officially supported route is found.
- **Date:** 2026-12-07
- **Decision:** Do not install, run, adapt, or develop unattended automation that reads ChatGPT Output from the consumer web UI using DOM, internal page APIs, clipboard, accessibility tree, screenshots/OCR, or equivalent programmatic extraction methods, absent explicit authorization from OpenAI.
- **Evidence:** Current Europe Terms of Use apply to EEA residents and prohibit automatic/programmatic extraction of data or Output. Source: https://openai.com/policies/eu-terms-of-use/ (updated 2026-01-16).
- **Rationale:** Both leading candidate bridges depend on programmatic response extraction. Technical feasibility does not establish permission.
- **Consequences:** R-01 and R-02 are rejected for the ChatGPT unattended MVP. No installation or runtime test for that use case. Investigate officially supported integrations/features or a materially different approach with clear permission.
- **Revisit trigger:** Written confirmation from OpenAI or a documented first-party capability that explicitly permits the intended orchestration.

## D-005 — Provider support must be screened independently

- **Status:** Adopted as project research rule.
- **Date:** 2026-12-07
- **Decision:** A bridge's technical support for a provider does not imply the provider permits third-party browser automation or programmatic extraction. Check current provider terms, docs, robots/machine-readable instructions, and any applicable authorization before testing.
- **Evidence:** Initial screening found express automation/extraction restrictions in Qwen Studio and DeepSeek terms, and conditional restrictions on automated access in Google Terms.
- **Consequences:** Do not recommend a provider based only on a candidate's README or supported-provider list.
