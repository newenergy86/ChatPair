# ChatPair — Project Status

**Last updated:** 2026-12-08  
**Lifecycle:** G1 — Solution and deployment research  
**Overall status:** In progress

## Verified state

- Private repository exists and project documentation is initialized.
- Engineering Workflow and Engineering-Workflow-Skill are the canonical process sources.
- Two browser-bridge candidates were inspected at source level; neither is approved for unattended ChatGPT Output extraction under the currently published terms.
- Current first-party consumer ChatGPT capabilities reviewed do not provide a supported autonomous relay between two separate chats.
- Initial local/self-hosted orchestration candidates have been desk-researched; none has been installed, run, or adopted.

## Owner direction — confirmed

The owner has confirmed that **manual copy/paste is unacceptable** and ChatPair must provide autonomous agent-to-agent message exchange.

The project will therefore:
- preserve the two-agent workflow and role model;
- avoid paid model-provider APIs;
- prioritize supported local/self-hosted inference and ready-made orchestration platforms;
- reuse existing solutions before considering custom development;
- keep the client independent of model inference hardware.

This is a direction decision, not approval of a particular framework, model, UI, hosting provider, or deployment mode.

## Current product baseline

- MVP: two autonomous agents, A (Engineering Workflow executor) and B (customer/owner simulator with explicitly bounded authority).
- No manual message transfer.
- No paid model-provider API. A private local/self-hosted inference endpoint is acceptable. Infrastructure hosting costs are a separate question and have not been approved.
- Lightweight client; model inference is not required on the client device.
- Coordinator and inference may run on one remote/central host or on separate hosts.
- Third independent reviewer remains a later extension, outside MVP.
- Reuse existing solutions; avoid building a platform from scratch.
- ChatGPT web UI automation is not an implementation path unless an explicitly authorized integration is established.

## Deployment constraint — confirmed 2026-12-08

The owner does not currently have a separate always-on computer/server for ChatPair. Such hardware may become available later, but it is not a present assumption.

Consequences:
- Do not design around the current workstation as a mandatory inference host.
- Do not require Ollama or another model runtime on every client PC.
- Compare owner-controlled hosting, rented compute, genuinely free hosted capacity, and hybrid deployment.
- Separate infrastructure rental from paid model-provider API charges; neither a recurring infrastructure cost nor a provider has been approved.
- Do not provision paid services or commit the owner to recurring costs without explicit approval.
- A free hosted service is eligible only after its terms, automated-use permission, quotas, persistence, uptime, and privacy/security are checked.

## Completed research

### Chat-provider automation gate
- R-01 (OLmatter/chatgpt-bridge) and R-02 (jeffrey-nz/browser-ai-bridge) technically automate browser chats but programmatically extract ChatGPT Output. They are rejected for that ChatGPT use case under current published terms; no installation or runtime tests were performed.
- Initial Qwen Studio and DeepSeek terms screening also found explicit restrictions on automated interaction/extraction. Google/Gemini third-party automation permission was not established.
- Consumer ChatGPT first-party capabilities reviewed do not provide the required autonomous two-chat relay.
- These findings rule out simply swapping providers inside an unapproved browser scraper.

### Local/self-hosted orchestration scan
- n8n is a candidate: self-hosted agents have separate instructions and sessions, and a Message an Agent node/tool supports agent handoff. The feature is Preview; verify remote inference endpoint compatibility and bounded-loop semantics.
- AgentLoop is a secondary candidate; early project maturity and Windows/deployment compatibility need review.
- Open Multi-Agent (OMA) is a framework fallback; it likely requires more application glue.
- Flowise was rejected because its upstream repository was archived.
- Open WebUI sub-agents are parent-to-child delegation, not the reciprocal peer-agent dialogue required by the MVP.
- No candidate has been installed or run. No model benchmark has been performed.

## Current research leads — not adopted

- n8n remains the leading orchestration candidate, subject to focused validation.
- AgentLoop remains a secondary candidate.
- OMA remains a framework fallback.
- Ollama may be considered only as an inference service on a separately hosted/controlled machine; it is not a client dependency and is not an approved stack component.

## Next action

**G1.6 — deployment model feasibility.** Compare owner-controlled host, rented compute, genuinely free hosted capacity, and hybrid deployment. For each, record realistic cost, uptime, persistence, provider terms/automated-use permission, privacy/security, and setup burden. In parallel, verify whether the leading orchestration candidate can use a remote private inference endpoint. Do not install or provision anything until a feasible no-unapproved-cost path is identified.

## Verification record

- Repository and documentation access: verified via GitHub integration.
- Candidate source inspections and policy checks: completed for the items recorded in RESEARCH.md.
- Runtime tests, model benchmarks, Windows installation tests: not performed.
- No credentials or session tokens were inspected or exported.
- No hosting provider selected or provisioned.
