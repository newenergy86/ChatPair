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
