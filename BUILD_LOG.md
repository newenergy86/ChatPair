# ChatPair — Build Log

## 2026-12-07 — G0 initiation

### Repository inspection
- Confirmed repository `newenergy86/ChatPair` exists, is private, and was empty before initialization.
- Confirmed the connected GitHub integration has administrative/push access.

### Workflow sources inspected
- Engineering-Workflow-Skill and canonical Engineering-Workflow were inspected; both reported version 0.1.0-draft at that time.

### Work performed
- Prepared initial project records: README, AGENTS, PROJECT_SPEC, ARCHITECTURE, ROADMAP, RESEARCH, DECISIONS, BUILD_LOG, PROJECT_STATUS.
- No code, dependencies, browser automation, candidate installation, or runtime tests performed.

## 2026-12-07 — G1 hosted-chat bridge and policy research

### Candidates inspected
- R-01: OLmatter/chatgpt-bridge.
- R-02: jeffrey-nz/browser-ai-bridge.

### Findings
- Both candidates technically bridge browser chats but programmatically extract ChatGPT Output.
- Current published OpenAI terms prohibit automatic/programmatic extraction of data or Output.
- Initial Qwen and DeepSeek terms screening also found explicit automation/extraction restrictions. Third-party Gemini automation permission was not established.
- Reviewed first-party ChatGPT group chats, Projects, Scheduled Tasks, and Workspace Agents/Team Tasks; no supported personal consumer autonomous two-chat relay was identified.

### Decision / work not performed
- Rejected R-01 and R-02 for unattended ChatGPT response extraction absent explicit authorization.
- No repositories cloned or installed; no code executed; no browser session opened; no credentials or tokens inspected; no Windows runtime tests performed.
- Manual copy/paste was not accepted as an MVP solution.

## 2026-12-07 — Owner confirms autonomous local/self-hosted direction

### Owner clarification
- The owner explicitly confirmed that manual copying is unacceptable because it defeats ChatPair's purpose.
- The project direction is autonomy-first: preserve autonomous message exchange and no paid model-provider API.

### Documentation updates
- Updated PROJECT_STATUS, PROJECT_SPEC, ROADMAP, DECISIONS, and ARCHITECTURE to make local/self-hosted autonomous agents the primary research path.
- Added D-006 (no manual handoff) and D-007 (local/self-hosted primary direction).
- Set the next task to ready-made local agent platform discovery and hardware feasibility evaluation.

### Not performed
- No local runtime, model, agent framework, or UI has been selected, installed, or benchmarked.
- No custom code has been written.
- No paid model API has been used.

### Next task
- G1.2: discover ready-made local/self-hosted platforms for two autonomous role-configured agents. Evaluate against Windows 10 and the known target PC (Xeon E5-2670 v3, 16 GB RAM, Radeon RX 6600).
