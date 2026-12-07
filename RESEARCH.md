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