# ChatPair — Build Log

## 2026-12-07 — G0 initiation

### Repository inspection
- Confirmed repository `newenergy86/ChatPair` exists, is private, and is empty.
- Confirmed the connected GitHub integration has administrative/push access.
- No pre-existing files or user changes were present.

### Workflow sources inspected
- Engineering-Workflow-Skill: VERSION, README.md, AGENTS.md, core/engineering-workflow-core.md, core/authority-and-approval.md, integration/chatgpt-projects.md, procedures/project-navigator.md, procedures/solution-research-design.md.
- Canonical Engineering-Workflow: VERSION, README.md, AGENTS.md, WORKFLOW.md.
- Both source repositories reported version 0.1.0-draft at inspection time.

### Work performed
- Prepared initial project records: README, AGENTS, PROJECT_SPEC, ARCHITECTURE, ROADMAP, RESEARCH, DECISIONS, BUILD_LOG, PROJECT_STATUS.
- No code, dependencies, browser automation, candidate installation, or runtime tests performed.

### Limitations / pending
- Candidate repositories have not yet been verified against current source code.
- Canonical governance/process documents beyond the inspected core files were not fully re-read in this session.
- G0 remains pending owner review; no architecture implementation choice is approved.

### Next task
- G1.1: verify candidate repositories, licenses, maintenance, source implementation, session/security model, and Windows 10 setup effort.

## 2026-12-07 — G1 preliminary candidate inspection

### Sources inspected
- GitHub repository metadata and recursive source trees for OLmatter/chatgpt-bridge and jeffrey-nz/browser-ai-bridge.
- Current README pages for both repositories.
- OpenAI Terms of Use, effective 2026-01-01.

### Evidence established
- R-01 is a public MIT-licensed Python/Tampermonkey bridge specifically designed for multiple logged-in ChatGPT tabs, with local page enumeration, snapshot, send, and send-and-wait API paths documented.
- R-02 is a public MIT-licensed Node.js/Playwright/CDP bridge for multiple AI web providers, with recent repository activity and Node.js >=20 / Chrome requirements documented.
- R-01 appears the quickest direct candidate for two ChatGPT chats; R-02 appears more actively maintained and broader but needs proof of two distinct persistent ChatGPT sessions.
- OpenAI Terms of Use effective 2026-01-01 prohibit automatic/programmatic extraction of Output and circumvention of restrictions. This raises a potentially disqualifying policy issue for reading ChatGPT replies automatically.

### Not performed
- No repository cloned or installed.
- No code executed.
- No browser session opened or inspected.
- No Windows 10 compatibility test.
- No security audit or terms/legal determination.
- No adoption decision.

### Next action
- Read relevant implementation files and examine the exact browser data path and policy risk. Do not perform live automated ChatGPT output extraction unless a permitted path is established.


## 2026-12-07 — G1 source inspection and policy gate

### Source code inspected
- R-01: `userscript/chatgpt_bridge.user.js`, `backend/server.py`, `backend/bridge_state.py`, `backend/supervisor.py`.
- R-02: `src/ai/chatgpt/interaction/prompt/extract.js`, `src/ai/chatgpt/interaction/chat.js`, `src/ai/chatgpt/session.js`, `src/routes/sessions.js`.

### Findings
- R-01 reads ChatGPT user/assistant message DOM and sends snapshots to a local server; its HTTP API returns replies to the caller.
- R-02 extracts ChatGPT replies using an internal page-context conversation API read, then clipboard/Copy button, then DOM fallback. It supports multiple sessions but still programmatically extracts Output.
- Current official OpenAI Terms of Use effective 2026-01-01 prohibit automatically or programmatically extracting data or Output. The terms specify EEA users are governed by linked regional terms; the official EEA terms page also includes the same restriction.

### Decision
- R-01 and R-02 are rejected for unattended ChatGPT response extraction under the currently published terms. No installation or runtime test will be performed for this use case.
- Do not seek a workaround by changing the extraction channel (clipboard, screenshots/OCR, accessibility tree, hidden endpoints, etc.).

### Next step
- Research authorized alternatives: supported integrations/product capabilities or other providers whose own current terms expressly permit automated interaction and output retrieval. Keep ChatGPT manual transfer as a non-MVP fallback only.

### Checks not performed
- No code executed; no browser session accessed; no credentials or tokens inspected; no Windows 10 installation test; no legal opinion obtained.
