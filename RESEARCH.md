# ChatPair — Research Register

**Status:** Preliminary leads only; no candidate has been adopted.

## Research question

Which existing project provides the shortest safe path to controlling two normal authenticated ChatGPT web sessions and exchanging messages without a model-provider API?

## Initial candidates

### Candidate R-01 — ChatGPT WebUI Bridge
- Previously identified repository: https://github.com/OLmatter/chatgpt-bridge
- Initial hypothesis: browser userscript/bridge plus local Python backend; appears focused on multiple ChatGPT tabs.
- Evidence status: **unverified lead**. Earlier descriptions have not yet been confirmed against the current repository tree, source, license, latest activity, and a live smoke test.
- Required checks: repository exists and is maintained; license; README and setup; exact implementation; provider/UI compatibility; session handling; local server security; whether its supervisor requires API/CLI components; Windows 10 launch.

### Candidate R-02 — browser-ai-bridge
- Previously identified repository: https://github.com/jeffrey-nz/browser-ai-bridge
- Initial hypothesis: generic browser-session bridge for multiple web AI providers.
- Evidence status: **unverified lead**. Verify repository identity and implementation before relying on earlier summary.
- Required checks: repository and license; actual supported providers; browser control model; authenticated-session behavior; message completion detection; security and install effort; Windows 10 smoke test.

### Candidate R-03 — chatgpt-playwright-backend
- Previously identified repository: https://github.com/...
- Evidence status: **unverified lead; repository URL/identity not confirmed**.
- Do not spend time on this candidate until an exact repository is located.

### Candidate R-04 — Browser Use / BrowserSkill
- References: https://github.com/browser-use/browser-use and https://github.com/Tencent/BrowserSkill
- Initial hypothesis: reusable browser-control infrastructure, not necessarily a ready-made two-chat coordinator.
- Evidence status: general alternatives only. Evaluate only if R-01/R-02 fail or cannot safely support two sessions.

## Evaluation rubric

| Dimension | Questions |
|---|---|
| Fit | Can it control two separate ChatGPT conversations? |
| No model API | Does model inference remain within normal user sessions? |
| Maturity | Recent maintenance, releases, issues, tests, contributors? |
| License | Can we lawfully use and modify it for our intended use? |
| Security | Does it avoid exporting credentials/tokens and protect localhost endpoints? |
| Compatibility | Can it run on the current Windows 10 environment? |
| Simplicity | Installation steps, dependencies, configuration, troubleshooting burden? |
| Robustness | Can it detect response completion, errors, and timeouts? |
| Extensibility | Can it later support a third reviewer without major rewrite? |

## Decision status

No ADOPT / CONFIGURE / ADAPT / COMBINE / DEVELOP outcome has been selected. Candidate research and live checks are outstanding.

## Candidate source inspection — 2026-12-07

### R-01 — OLmatter/chatgpt-bridge
- **Repository:** https://github.com/OLmatter/chatgpt-bridge
- **Verified metadata:** Public; MIT license; Python; default branch `main`; repository API reported last push 2026-07-23 and update 2026-11-12 at inspection. Small repository (GitHub-reported size 175 KB), 12 stars, 1 fork, 1 open issue.
- **Verified structure:** FastAPI backend (`run.py`, `backend/server.py`), page state manager, Tampermonkey userscript, Python client example, Tkinter monitor, local single-process variant and Windows batch launchers.
- **Verified capability from README/source layout:** Multiple logged-in ChatGPT tabs; local HTTP methods include listing pages, snapshots, send-and-wait, asynchronous send and new chat. A userscript injects into ChatGPT pages and communicates with the local backend.
- **Important design limitation:** Optional supervisor is a separate automation feature and its documented providers include Claude CLI, Codex CLI or an OpenAI-compatible API. We must not assume it gives a no-model-API two-chat dialogue out of the box. A small coordinator may call the bridge's page-level send/read capabilities.
- **Install estimate:** Python requirements + local server + Tampermonkey script setup. Manual userscript installation and cross-origin permissions are setup friction. The repository has `restart.bat` and `start.bat`, which is a positive Windows signal.
- **Unverified:** Current ChatGPT UI selectors/runtime compatibility, Windows 10 execution, security of all endpoints, ability to identify and route to two intended sessions robustly, actual end-to-end handoff, current issue/PR triage.
- **Preliminary fit:** Strong direct fit for two ChatGPT tabs; likely smaller and more focused than the generic bridge.
- **Status:** Candidate worth a bounded local smoke test; not yet adopted.

### R-02 — jeffrey-nz/browser-ai-bridge
- **Repository:** https://github.com/jeffrey-nz/browser-ai-bridge
- **Verified metadata:** Public; MIT license; JavaScript/Node.js; default branch `main`; repository API reported last push 2026-12-06 and update 2026-12-06 at inspection. 12 stars, 4 forks, 2 open issues. Repository has a substantially larger source/test surface than R-01.
- **Verified capability from README:** Local REST server drives logged-in browser sessions through Playwright over Chrome DevTools Protocol. Supports ChatGPT and multiple other web AI providers. README documents one warm tab per provider by default, full response wait/return, Chrome profile owned by the bridge and manual first-run sign-in. Requires Node.js >=20 and Google Chrome.
- **Important limitation for ChatPair:** Public quick start presents provider-level `/api/ask` rather than an explicitly documented multi-instance ChatGPT conversation routing workflow. It may keep multiple sessions per provider (configurable tab cap) but need source-level validation that two distinct ChatGPT chats can be selected and kept as separate persistent agent contexts. Its own Chrome profile means user may have to authenticate separately from their regular browser profile.
- **Install estimate:** Node install plus Chrome launch and first-run sign-in. More dependency and configuration surface than R-01. It has a sizeable test suite and active recent updates, which is positive but raises evaluation overhead.
- **Unverified:** Windows 10 execution, complete security posture, ChatGPT provider behavior, ability to hold two separate ChatGPT conversations simultaneously and deterministic routing, response completion reliability under current UI, terms/policy implications.
- **Preliminary fit:** Stronger recent activity and broader provider support; uncertain whether the architecture cleanly supports two ChatGPT identities without awkward workarounds.
- **Status:** Keep as second candidate; do not adopt until R-01 smoke test/source review fails or R-02 proves materially more capable.

### Policy / operational risk
- OpenAI Terms of Use effective 2026-01-01 say users may not automatically or programmatically extract data or Output, or interfere with services / circumvent limits or protective measures. Browser-automation bridges that read replies may therefore present a terms-compliance risk even when they use an ordinary signed-in session. This needs explicit caution; do not promise policy-compliant unattended extraction.
- Terms source: https://openai.com/policies/terms-of-use/ (effective 2026-01-01; checked 2026-12-07).
- This project will not bypass CAPTCHAs, rate limits, access controls, or safety protections. Before a live ChatGPT extraction test, assess whether the intended workflow is permitted. If it is not, stop the ChatGPT automation route and consider supported alternatives or an allowed manual-confirmation workflow.

### Preliminary recommendation
- **Do not yet select ADOPT.** R-01 appears the fastest candidate for a two-ChatGPT-tab prototype; R-02 appears broader and more actively maintained but potentially heavier and less directly matched to two distinct ChatGPT conversations.
- Next validation should be a limited source/security/setup inspection and an explicitly policy-aware smoke test. No credentials or session tokens should be inspected or logged. No attempt should be made to evade platform restrictions.


## Source-level implementation and policy gate — 2026-12-07

### R-01 source inspection: OLmatter/chatgpt-bridge
- Inspected `userscript/chatgpt_bridge.user.js`, `backend/server.py`, `backend/bridge_state.py`, and `backend/supervisor.py`.
- The userscript directly reads ChatGPT page content from DOM selectors such as `[data-message-author-role]`, assembles recent user/assistant turns and the latest assistant reply, then posts page snapshots to a local backend on a 400 ms polling loop.
- The backend exposes page snapshots and a `/send` route that waits for and returns the reply. Therefore its intended ChatGPT bridge workflow programmatically extracts response content; it is not merely a local tab switcher or keystroke helper.
- The optional supervisor invokes Claude CLI or an API-compatible model to decide what to send. That feature is not needed for our intended coordinator and does not remove the extraction issue.
- Source-level conclusion: R-01's central read-reply capability is not suitable for ChatGPT automation under the current individual Terms of Use unless an explicitly permitted basis is established.

### R-02 source inspection: jeffrey-nz/browser-ai-bridge
- Inspected `src/ai/chatgpt/interaction/prompt/extract.js`, `src/ai/chatgpt/interaction/chat.js`, `src/ai/chatgpt/session.js`, and `src/routes/sessions.js`.
- The project creates browser sessions and sends prompts through Playwright. Its ChatGPT response extraction reads page content; the ChatGPT extractor attempts a page-context conversation API read, then the ChatGPT Copy button/clipboard, then DOM extraction.
- The sessions API supports multiple session IDs and therefore may technically permit two distinct ChatGPT tabs, but this is not relevant to the policy gate: reading ChatGPT Output is a core programmatic behavior.
- The session snapshot endpoint also returns page HTML and screenshots, and a session evaluate endpoint executes caller-provided JavaScript in the page context. These are additional security-sensitive capabilities that would require careful isolation even apart from the platform terms.
- Source-level conclusion: R-02 also programmatically extracts ChatGPT Output; it is not suitable for the intended ChatGPT two-agent automation unless an explicitly permitted basis is established.

### Applicable OpenAI Terms — verified 2026-12-07
- Current OpenAI Terms of Use are effective 2026-01-01. The terms state that EEA, Switzerland, and UK users are governed by the linked regional terms; the EEA terms surfaced by the official OpenAI page contain the same prohibition.
- The "What you cannot do" section prohibits automatically or programmatically extracting data or Output from the Services and separately prohibits interfering with/disrupting Services, circumventing rate limits/restrictions, or bypassing protective measures/safety mitigations.
- Official source: https://openai.com/es-US/policies/terms-of-use/ (official OpenAI Terms; effective 2026-01-01). Search result captured in this research session: https://openai.com/es-US/policies/terms-of-use/.
- This is a product-terms constraint, not a technical limitation. A bridge working technically does not make the method permitted. This project is not providing legal advice; where interpretation is uncertain, obtain written clarification from OpenAI.

### Decision for ChatGPT provider
- Do not install, run, adapt, or build an unattended ChatGPT response-extraction path using these bridges on the assumption that personal use or local execution makes it permitted. The current published terms contain no such exception in the cited clause.
- Do not use hidden/internal conversation endpoints, page DOM scraping, clipboard scraping, accessibility-tree scraping, screenshots/OCR, or any other automated means to obtain ChatGPT Output as a workaround. Changing the extraction technique does not resolve the stated restriction.
- Do not circumvent account limits, CAPTCHAs, access controls, or protective measures.

### Viable directions to investigate
1. **Supported/authorized integration:** Ask OpenAI for written clarification or identify an officially supported product capability that explicitly permits this exact chat-to-chat orchestration. Do not infer permission from a feature's mere technical availability.
2. **Different provider(s):** Evaluate browser automation only for services whose current terms and documentation explicitly permit the intended automated access/extraction. Check each provider independently before choosing it; do not assume R-02's provider list means every provider permits automation.
3. **Human-mediated ChatGPT workflow:** Keep ChatGPT as both agents but have the human transfer outputs manually. This does not meet the unattended MVP objective, so it is only a fallback/prototype for the dialogue protocol, not an accepted solution.
4. **Local model + ChatGPT:** A local model may be used for one role, but the ChatGPT side still cannot be automatically read under the current terms without an authorized path. This is not a solution to the full unattended objective by itself.

### Candidate disposition
- R-01: **REJECT for unattended ChatGPT read/write orchestration under current published terms**. Its code is technically close to the desired workflow, but the required automatic response extraction conflicts with the published restriction.
- R-02: **REJECT for unattended ChatGPT read/write orchestration under current published terms** for the same reason. Do not spend time on Windows installation or runtime testing for the ChatGPT use case.
- Both repositories may be reconsidered only if OpenAI provides explicit permission or the project switches to a provider/service with verified permission. Their general-purpose code may still be useful for non-ChatGPT providers after a separate provider-specific review.

### G1 result
- The key technical question is answered: both leading candidates can bridge chats, but both do so by programmatically extracting ChatGPT Output.
- The key policy gate is currently blocking. The fastest responsible path is to stop ChatGPT bridge implementation and investigate explicitly authorized alternatives rather than spend time installing software that cannot be used for the intended purpose.


## Provider-policy screening — initial alternatives (2026-12-07)

The first screening does not identify a safe substitute yet. Browser-AI-Bridge's support for a provider is only a technical claim; it is not evidence that automated UI extraction is permitted.

### OpenAI / ChatGPT — confirmed blocker for current plan
- Official Europe Terms of Use apply to EEA residents and were updated 2026-01-16.
- They prohibit automatically or programmatically extracting data or Output, and separately prohibit interference, circumventing restrictions, or bypassing protective/safety measures.
- Official EEA terms: https://openai.com/policies/eu-terms-of-use/ (lines 24-27 establish scope; lines 57-71 contain the relevant restrictions).
- This confirms the earlier policy gate applies to the user's EEA account context. This is a reading of published terms, not legal advice; request written clarification for any proposed exception.

### Google / Gemini — no permission established
- Current Google Terms of Service (effective July 30, 2026) prohibit using automated means to access content from Google services where this violates machine-readable instructions on the pages (e.g. robots.txt).
- Official terms: https://policies.google.com/terms?hl=en-BE
- Gemini's own official help documents browser-based agent tasks / Chrome auto browse as a first-party supported user-directed feature, with confirmation and supervision. This is not a public permission for third-party tools to scrape or automate the Gemini web app.
- Official Gemini task help: https://support.google.com/gemini/answer/17094507?hl=en
- Conclusion: third-party browser bridge use is unresolved. Do not select Gemini as a bridge provider without checking the actual app path's machine-readable instructions and obtaining clear permission where uncertain.

### Qwen — unsuitable for third-party browser bridge on current published terms
- Qwen Studio Terms of Service last updated 2026-05-19 expressly prohibit automated interaction with, extraction or download of information/data/content/Outputs from the Services, including use of scripts, software, tools, or agents.
- Official terms: https://qwen.ai/termsservice
- Conclusion: do not use Qwen Studio with a third-party browser extraction bridge unless Qwen gives explicit written permission.

### DeepSeek — unsuitable for third-party browser bridge on current published terms
- DeepSeek Terms of Use last updated 2026-03-27 prohibit capturing/copying service content by any means, including robots, spiders, and other automatic setups.
- Official terms: https://cdn.deepseek.com/policies/en-US/deepseek-terms-of-use.html
- Conclusion: do not use DeepSeek web with a third-party browser extraction bridge unless DeepSeek gives explicit written permission.

### Current direction
- Do not assume that swapping ChatGPT for another consumer web chat solves the problem. Initial screening shows multiple providers explicitly prohibit automated extraction/copying or restrict automated access.
- The next research focus should be **first-party supported agent/task features or explicitly authorized integration paths**, not a wider list of browser scrapers.
- A local/self-hosted chat UI may be a technically viable route if the model and UI license permit automation; however, this changes the product premise (it is no longer two hosted ChatGPT chats) and requires owner approval before changing the project objective.


## First-party ChatGPT product capability check — 2026-12-07

### Group chats
- OpenAI Help Center says group chats were retired beginning 2026-07-09: new group chats can no longer be created or joined. Existing group chats remain available as history; some may remain writable in certain regions during transition, but this is not a new supported route for building agent pairs.
- Source: https://help.openai.com/en/articles/12703475-retiring-group-chats-in-chatgpt
- Conclusion: no viable new group-chat MVP.

### Shared Projects
- OpenAI Help Center documents shared Projects and says members can create chats and branch existing conversations. It explicitly says chats in shared projects can be branched, not collaborated on synchronously.
- Source: https://help.openai.com/en/articles/10169521-projects-in-chatgpt
- Conclusion: useful shared context/workspace, but not a chat-to-chat autonomous message bus.

### Scheduled Tasks / Work
- Scheduled Tasks can run one-time or recurring tasks and respond to certain supported app events. Event-triggered tasks run in Work and are limited to supported Gmail, Slack, and GitHub events; they do not provide a trigger when another ChatGPT conversation has produced a new answer.
- Source: https://help.openai.com/en/articles/10291617-scheduled-tasks-in-chatgpt
- Conclusion: useful for monitoring and repeated workflows, not for orchestrating two independent ChatGPT chats.

### Workspace Agents / Team Tasks
- Workspace Agents and Team Tasks are documented for Business/Enterprise workspaces. These are first-party agent/workflow capabilities but not available as a general consumer two-chat relay and require workspace eligibility.
- Sources: https://help.openai.com/en/articles/20001143-chatgpt-workspace-agents-for-enterprise-and-business and https://help.openai.com/en/articles/20001540-creating-and-managing-team-tasks-in-chatgpt
- Conclusion: not a confirmed route for this personal ChatPair MVP.

### First-party product conclusion
- Current first-party ChatGPT features reviewed do not expose a supported way for two independent consumer chats to automatically exchange messages and continue as separate agents.
- Group chats are retired for new creation; shared Projects provide shared context but not synchronous chat collaboration; Scheduled Tasks are event/schedule oriented and do not react to another chat's answer.
- Therefore, the original fully autonomous two-ChatGPT-chat goal is currently blocked under the no-model-API constraint unless OpenAI offers written authorization or a new first-party feature.


## Owner-confirmed research direction — 2026-12-07

The owner explicitly confirmed that manual copy/paste is unacceptable. Autonomous agent-to-agent exchange is a hard requirement, not an optional convenience. The project is therefore pursuing local/self-hosted agents without paid model-provider APIs. This is recorded as D-006 and D-007 in DECISIONS.md.

### Updated research question

Which existing local/self-hosted agent platform and model runtime provide the shortest reliable route to two separately configured agents that exchange messages autonomously, with bounded turns and a transcript, on the target Windows 10 PC?

### Target hardware

- Intel Xeon E5-2670 v3
- 16 GB system RAM
- AMD Radeon RX 6600

Assess actual Windows 10 support, AMD GPU acceleration, CPU fallback, memory/VRAM use, context length, practical generation speed, and model quality. Do not assume CUDA support or extrapolate from NVIDIA benchmarks.

### Candidate evaluation priorities

1. Ready-made platforms that already support multi-agent role configuration and automatic handoff.
2. Simple integration with local inference runtimes (for example, an OpenAI-compatible localhost endpoint, where that endpoint is served locally).
3. Bounded execution: max turns, stop conditions, timeouts, transcript, and recovery.
4. Windows 10 install and maintenance burden.
5. Active maintenance, license, security, and ability to preserve separate agent contexts.

### Explicit exclusions

- No manual message transfer.
- No paid hosted model inference API.
- No unattended extraction of ChatGPT web Output absent explicit authorization.
- Do not select a consumer web-chat browser bridge solely because it technically supports a provider.
- Do not build a custom agent framework before ready-made platforms have been compared and a bounded smoke test has been attempted.

### Next research task

G1.2 — identify at least three credible ready-made local/self-hosted agent platforms (or document why fewer qualify), then compare them against the criteria above. In parallel, shortlist local model runtimes suitable for Windows 10 and AMD RX 6600. Do not install multiple stacks indiscriminately: select one leading candidate for a bounded smoke test after desk research.

## First local orchestration platform scan — 2026-12-07

This is a desk-research shortlist, not an adoption decision. No candidate has been installed or run.

### R-05 — n8n (primary candidate for bounded smoke test)

- Project: https://github.com/n8n-io/n8n
- Official agent docs: https://docs.n8n.io/build/build-and-manage-agents/
- Official docs describe standalone agents with independent instructions, model, tools, skills, memory, and persistent sessions.
- The built-in Message an Agent workflow node can send a message to a published agent, reuse its session, and return its reply. The Message an Agent Tool can be connected to an AI Agent so it can delegate work to another agent.
- Agents are documented as available in self-hosted n8n from version 2.32.3. The feature is currently Preview, and self-hosted agents have operational limitations (queue mode not supported).
- n8n documentation lists an Ollama Chat Model integration and Ollama credentials. Need a focused check that the new standalone Agent Builder accepts the local Ollama provider directly; if not, test the supported workflow AI Agent node path or an OpenAI-compatible local endpoint.
- Self-hosted Community use is free for personal/internal use under the Sustainable Use License, but this is fair-code/source-available, not OSI open source. License is not an obstacle for private personal use based on the published FAQ; reassess if project distribution or third-party hosting enters scope.
- Fit: strongest currently identified candidate because it combines a visual workflow engine, persistent agent sessions, direct agent-to-agent messaging, and a local model integration.
- Risks / unknowns: Preview status, local Ollama compatibility in the new Agent Builder, message loop and bounded-turn behavior, Windows 10 install path, and memory/CPU overhead.
- Status: PRIMARY CANDIDATE — validate documentation/configuration and then run one bounded smoke test if it meets prerequisites.

### R-06 — AgentLoop

- Project: https://github.com/TraceRt314/agentloop
- README describes a local-first multi-agent team platform, role-configured agents, task chaining, a web UI, and Ollama as the default local model backend.
- Quick start requires Python 3.12+, Node.js 20+ with pnpm, and Ollama; Docker Compose is also offered.
- GitHub metadata at inspection: MIT license, 52 commits, 0 stars, 0 forks. This suggests an early/small project despite a fairly complete feature description.
- Fit: closer to a ready-made local multi-agent app than a framework; direct role/team collaboration is promising.
- Risks / unknowns: maturity, tests, security, actual Windows compatibility, whether the orchestration pattern supports the exact reciprocal A↔B dialogue and bounded stopping required by ChatPair.
- Status: SECONDARY CANDIDATE — inspect code/tests and maturity before considering installation.

### R-07 — Open Multi-Agent (OMA)

- Project: https://github.com/open-multi-agent/open-multi-agent
- README describes a self-hosted TypeScript agent runtime with task graphs, dynamic multi-agent coordination, approval gates, and offline run inspection.
- Local providers include Ollama, vLLM, llama-server, and other OpenAI-compatible endpoints.
- GitHub metadata at inspection: MIT license, approximately 7.1k stars, 2.4k forks, 695 commits. Current setup requires Node.js 22+.
- The quick-start scaffolder creates an app and offline dashboard, but OMA is fundamentally an embeddable runtime/library; it is not as turnkey as a packaged no-code platform.
- Fit: mature-looking framework with local model support and useful governance features.
- Risks / unknowns: likely requires writing/maintaining application glue; verify how much scaffolding is needed to get persistent two-agent back-and-forth and a usable UI.
- Status: FRAMEWORK FALLBACK — retain if n8n/AgentLoop cannot meet requirements without substantial adaptation.

### R-08 — Open WebUI sub-agents

- Project/docs: https://docs.openwebui.com/features/chat-conversations/chat-features/subagents/
- Open WebUI is a mature self-hosted local-model interface supporting Ollama.
- Its sub-agent feature delegates a focused task from a parent model to a child agent and returns the child's result. The child inherits the parent setup and runs as a delegated task; this is not the same as two peer agents with separate independent role prompts conducting a reciprocal dialogue.
- Status: NOT A DIRECT MATCH for the ChatPair MVP. Could remain useful as a local model UI, but not selected as the coordinator.

### R-09 — Flowise / Agentflow V2

- Project/docs: https://github.com/FlowiseAI/Flowise and https://docs.flowiseai.com/using-flowise/agentflowv2
- Agentflow V2 documentation describes Supervisor-to-Worker agent communication, shared flow state, loops with a maximum loop count, checkpoints, and Ollama chat-model integration.
- Critical finding: the upstream GitHub repository was archived by its owner on 2026-08-13 and is read-only. This fails the maintenance criterion for a new ChatPair dependency.
- Status: REJECT — archived upstream, despite strong functional fit.

### R-10 — n8n vs AgentLoop vs OMA comparison status

| Requirement | n8n | AgentLoop | OMA |
|---|---|---|---|
| Local model support | Ollama integration documented; new Agent Builder wiring to verify | Ollama documented as default | Ollama/OpenAI-compatible local endpoints documented |
| Agent-to-agent communication | Explicit Message an Agent node/tool | Task/mission chaining described | Agent teams/task graph |
| Persistent sessions / runs | Agent sessions documented | Project knowledge base and task records described | Durable run records and supplied storage |
| Ready-made UI | Yes, visual workflow and Agent Builder | Yes, full web UI | Scaffolded dashboard; app glue expected |
| Maturity signal | Established workflow product; new Agents feature Preview | Early project, 0 stars at inspection | Strong repository activity, framework rather than turnkey product |
| Windows 10 | Not yet tested | Not yet tested | Node runtime path not yet tested |

### Local inference runtime — initial finding

- Ollama officially supports native Windows 10 22H2 or newer and serves a local API at http://localhost:11434.
- Current Ollama Windows documentation describes AMD ROCm v7/HIP7 or Vulkan acceleration. It specifically warns that some RDNA2 / RX 6000 systems may not expose ROCm v7 on current Windows drivers and recommends Vulkan as fallback.
- The current official Windows ROCm support list does not include RX 6600. Therefore do not plan on official ROCm acceleration for the target GPU on Windows; Vulkan or CPU fallback must be tested. Community ROCm workarounds exist but are not the baseline and should not be adopted before official options are tested.
- Sources: https://github.com/ollama/ollama/blob/main/docs/windows.mdx and https://github.com/ollama/ollama/blob/main/docs/gpu.mdx
- Windows 10 minimum is 22H2; confirm the target PC's exact Windows build before installation.

### Preliminary recommendation

- Start detailed validation with n8n, because it appears to offer the closest match to ChatPair's two-agent message-routing requirement without building a custom coordinator.
- Keep AgentLoop as a direct local multi-agent alternative, but first assess project maturity and Windows setup.
- Keep OMA as a robust framework fallback, not the preferred first route because it likely entails custom application work.
- Exclude Flowise due to archived upstream. Open WebUI's current sub-agent feature is parent-to-child delegation, not reciprocal peer-agent dialogue.
- Do not install anything yet. First verify n8n's local Ollama model path and agent-to-agent session semantics, then decide whether a bounded smoke test is justified.


## Scope correction — 2026-12-08

The owner reconfirmed that the product is specifically intended to coordinate **two ordinary ChatGPT conversations**. The local/self-hosted model-agent scan above (n8n, AgentLoop, OMA, Open WebUI, Flowise, Ollama) is retained as historical research only. It is **not** the active ChatPair product direction and none of those candidates is an approved replacement for ChatGPT chats.

The remaining research question is not "which local multi-agent platform should we use?" It is:

> Is there a first-party or explicitly authorized integration path that allows ChatPair to send messages to and receive replies from two separate ordinary ChatGPT chats automatically, without manual copy/paste and without paid model-provider API calls?

Until that question is resolved:
- do not install or run browser bridges that programmatically extract ChatGPT Output;
- do not try alternate extraction techniques (DOM, hidden endpoints, clipboard, accessibility tree, screenshots/OCR) as workarounds;
- do not substitute local models or another provider without explicit owner approval;
- preserve the blocker and seek official documentation or written authorization.


## First-party integration lead — MCP Events (2026-12-08)

### R-11 — ChatGPT MCP Events + ChatPair MCP server

**Official documentation**
- MCP Events: https://developers.openai.com/plugins/build/mcp-events
- Connecting custom MCP servers in ChatGPT: https://help.openai.com/en/articles/12584461-connecting-custom-mcp-servers-in-chatgpt
- Connected apps: https://help.openai.com/en/articles/11487775-connected-apps-in-chatgpt
- Scheduled tasks: https://help.openai.com/en/articles/10291617-scheduled-tasks-in-chatgpt

**Documented capability**
- MCP Events allows ChatGPT to subscribe to events exposed by an MCP server. The user tells ChatGPT what to monitor and how to respond; ChatGPT registers a subscription and provides a webhook callback URL/signing secret; the server delivers matching events; ChatGPT receives the event in the subscribed chat and follows its instructions.
- MCP server tools can expose application actions. In principle, ChatPair could expose authenticated `send_message`, `read_next_message`, `acknowledge`, and run-control tools, while MCP Events delivers a new-message event to the other subscribed ChatGPT chat.
- This is a first-party documented ChatGPT integration mechanism, not browser UI scraping or programmatic extraction of ChatGPT Output.
- MCP Events supports webhook delivery; polling and streaming delivery are not supported. The server must persist subscriptions, validate callbacks, sign events, handle retries/duplicates/out-of-order delivery, and implement unsubscribe/refresh correctly.
- MCP Events is documented for **Work chats** on ChatGPT web, Work chats in the desktop app with Cloud selected, and dots. It is not documented as available in ordinary Chat-mode conversations.

**Plan and access gate**
- OpenAI Help Center currently says custom MCP server connections and full MCP support are available for ChatGPT Business and Enterprise/Edu. Pro is limited to read/fetch permissions; Go is not listed as eligible.
- Event-triggered Scheduled Tasks are available to eligible Plus, Pro, Business, Enterprise, and Edu users, but explicitly unavailable to Free and Go. That task feature supports Gmail, Slack, and GitHub events; it is not itself a general custom ChatPair event bus.
- The current user plan context is ChatGPT Go. Therefore this route cannot presently be configured on the current personal Go plan based on the published eligibility rules.
- A Business/Enterprise/Edu workspace would be a prerequisite for full custom MCP tool access. It would also require using Work chats rather than the baseline ordinary Chat chats.

**Fit assessment**
- Technical fit for autonomous message relay: **promising**. Two separately subscribed Work chats could receive independent ChatPair events and use MCP tools to post replies into a shared run queue. This is a plausible design, not yet proven by a live test.
- Product fit: **conditional / not currently accepted**. Work chats are not the ordinary Chat-mode chats specified in D-010. Do not silently reinterpret them as equivalent.
- Cost fit: no model-provider API is inherently required by this MCP event pattern, but eligible workspace access may involve a different ChatGPT plan/workspace cost. No plan change or paid workspace is approved.
- Authorization: the MCP Events and custom MCP documentation establish a supported integration surface for Work chats and custom apps. They do not explicitly name a two-ChatGPT-chat relay use case. Before implementation, confirm that the intended relay behavior is within the feature's permitted use and workspace policy; do not infer blanket authorization beyond the documented mechanism.

**Disposition**
- R-11: **CONDITIONAL LEAD — retain for owner decision; do not implement on current Go plan.**
- Do not use DOM, hidden endpoints, clipboard, accessibility, screenshots/OCR, or any other automated extraction route as a fallback.
- Do not replace ordinary ChatGPT chats with local agents.
- Revisit only if the owner explicitly approves both (1) using ChatGPT Work chats as the two endpoints and (2) obtaining access to an eligible workspace plan, or if OpenAI makes the same MCP Events capability available to ordinary Chat chats / Go.

**Next validation if approved**
1. Confirm workspace and plan eligibility for custom MCP write tools plus MCP Events in two Work chats.
2. Confirm OpenAI's intended-use boundary for an app that relays messages between two separately subscribed Work chats.
3. Build the smallest MCP server prototype only after those gates pass.
4. Test two distinct Work chats, independent subscriptions, bounded message routing, idempotency, transcript, timeout, stop, and restart recovery.
5. Keep inference within ChatGPT; do not call a model-provider API.


## Owner decision on R-11 — 2026-12-08

The owner explicitly rejected migrating the two endpoints to ChatGPT Work chats and rejected obtaining a Business/Enterprise/Edu workspace for ChatPair. This closes the conditional MCP Events branch for the current project.

Additional check of OpenAI's current custom MCP documentation:
- Custom MCP server connections and full MCP write support are documented for Business and Enterprise/Edu.
- Pro users are limited to read/fetch permissions.
- Go is not listed as eligible for custom MCP server write actions.
- Official source: https://help.openai.com/en/articles/12584461-connecting-custom-mcp-servers-in-chatgpt
- Therefore custom MCP write tools do not provide an alternative path on the current Go plan, even apart from the Work-chat limitation.

**Disposition:** R-11 — **REJECTED for ChatPair**. Do not build or test a Work-chat relay; do not propose a Business/Enterprise migration as the next step. D-010 remains unchanged.

**Research scope from this point:** Search only for supported/authorized mechanisms that preserve two ordinary Chat-mode conversations and provide autonomous inbound message delivery plus reply routing without programmatically extracting ChatGPT Output. A tool that merely lets a chat call an external API is insufficient unless it also provides a supported way to trigger the second ordinary chat when a message arrives. If no such mechanism is found, retain the blocker and report it plainly.


## Ordinary Chat-mode integration screen — 2026-12-08

### R-12 — GPT Actions / Apps / ChatKit / Workspace Agent triggers

Reviewed current official OpenAI documentation for adjacent integration mechanisms.

**GPT Actions**
- GPT Actions let a Custom GPT call an external REST API in response to a user prompt. They are outbound calls initiated as part of a GPT conversation; the documented mechanism does not let an external coordinator inject a new turn into a separate ordinary Chat-mode conversation or retrieve that conversation's reply.
- Sources: https://developers.openai.com/api/docs/actions/introduction and https://help.openai.com/en/articles/9442513-configuring-actions-in-gpts
- Disposition: useful as an outbound integration building block, but insufficient for autonomous two-chat relay.

**ChatGPT Apps / custom MCP**
- Apps can expose tools for a ChatGPT conversation to call. The current custom MCP server documentation says full MCP write support is limited to Business and Enterprise/Edu; Pro is read/fetch only, and Go is not listed.
- Even where an app can write to ChatPair's backend, the documentation does not provide an event mechanism that injects the next message into a second ordinary Chat-mode conversation. MCP Events is separately documented for Work chats only (R-11).
- Sources: https://help.openai.com/en/articles/12584461-connecting-custom-mcp-servers-in-chatgpt and https://developers.openai.com/plugins/build/mcp-events
- Disposition: insufficient under current plan and ordinary Chat-mode constraint.

**Scheduled Tasks / connected-app events**
- Event-triggered Scheduled Tasks support selected Gmail, Slack, and GitHub events and run in Work. They are unavailable to Go. They do not document a trigger sourced from a different ordinary ChatGPT conversation.
- Source: https://help.openai.com/en/articles/10291617-scheduled-tasks-in-chatgpt
- Disposition: not a ChatPair relay.

**ChatKit**
- ChatKit actions can trigger server-side work and stream responses in a ChatKit-embedded chat experience. This is a separate application chat UI, not two ordinary ChatGPT conversations.
- Source: https://developers.openai.com/api/docs/guides/chatkit-actions
- Disposition: changes the endpoint product; not acceptable under D-010.

**Workspace Agent trigger API**
- OpenAI documents a server-side API for triggering published ChatGPT workspace agents. This is a workspace-agent product, not an API for sending turns to two ordinary Chat-mode conversations. It requires a workspace-agent access token and would change the product model.
- Source: https://developers.openai.com/workspace-agents/trigger-runs
- Disposition: out of scope and not a substitute for the two ordinary ChatGPT chats.

### R-12 conclusion

No reviewed official mechanism provides both:
1. supported autonomous delivery of a new message into a second **ordinary Chat-mode conversation**, and
2. a supported return path for its response to ChatPair,
while preserving the current Go-plan / no-paid-model-API constraints.

GPT Actions and Apps can make a conversation call external tools, but that is not equivalent to a supported external trigger into another ordinary chat. ChatKit and Workspace Agents change the endpoint product. MCP Events changes the endpoint mode to Work and is rejected by D-012.

**Disposition:** R-12 — **NO FIT for the current MVP**. Keep the product blocked pending a new first-party feature, an explicitly authorized integration path for ordinary Chat-mode chats, or a separately owner-approved change to constraints. Do not build a speculative relay around unsupported behavior.

## R-13 — Two-Chat Relay source review (2026-12-08)

- Repository: https://github.com/yunyizhang2202/two-chat-relay
- Direct product fit: unusually high. A local Chrome Manifest V3 extension explicitly selects two existing ChatGPT conversations and relays messages A ↔ B. It advertises autonomous relay counts, delivery checks, stop-on-uncertain-delivery, and no model API key or third-party relay server.
- Project metadata at review: public MIT repository; 23 commits; 0 stars and 0 forks; v1.0.0 baseline. README reports 63 logical regression tests passing in the packaging environment.
- Source inspected: `content.js` and repository README. The extension reads user/assistant messages from ChatGPT DOM selectors (including `[data-message-author-role]`, `[data-markdown-text-style="assistant-message"]`, and related role-bearing page elements), detects response completion, inserts text into the ChatGPT composer, and activates the Send control. The relay therefore automatically extracts ChatGPT Output from the page and programmatically sends it to the other chat.
- The project's own README explicitly warns that automatic extraction of ChatGPT output may conflict with OpenAI's applicable terms. It also says simulated tests do not guarantee long-term real-site reliability; background tabs may freeze/discard and ChatGPT DOM changes may break the extension.
- The reported 63 passing tests are logical regression tests; no evidence in the reviewed README establishes a live end-to-end test against the current ChatGPT service or Windows 10.
- OpenAI Terms of Use effective 2026-01-01 prohibit automatically or programmatically extracting data or Output. Official source: https://openai.com/policies/terms-of-use/ . A technically direct match does not establish authorization.
- **Disposition: REJECT for current ChatPair ChatGPT endpoints absent explicit authorization.** Do not install/run it as a live ChatGPT relay, and do not treat it as an approved workaround. It is the closest technical match found so far, not a compliant/approved solution.

### Updated assessment of earlier R-01 and R-02
- R-01 (OLmatter/chatgpt-bridge) and R-02 (browser-ai-bridge) are not established as broken. Their published designs do implement browser-based message sending and reply retrieval; R-01 explicitly supports multiple logged-in ChatGPT tabs, while R-02 drives authenticated provider tabs through a local REST API.
- Neither was installed or run on the owner's Windows 10 environment, so their runtime reliability there remains unverified. Their rejection is based on the automated ChatGPT Output extraction method, not a finding that the software does not work.
- R-02's repository remains active and supports multiple session IDs; this does not change the same policy gate.

### Search outcome
- R-13 is a stronger direct technical fit than R-01/R-02 because it is purpose-built for exactly two ChatGPT tabs and includes a relay state machine.
- It still uses the same prohibited/unapproved automatic extraction mechanism. No newly found candidate clears both the product-fit and authorization gates.
- Continue only if a new first-party feature or explicit written authorization appears. Do not spend implementation time on another UI/DOM/clipboard/API-endpoint extraction variant.
