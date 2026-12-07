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