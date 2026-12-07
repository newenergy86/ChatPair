# ChatPair — Project Status

**Last updated:** 2026-12-07  
**Lifecycle:** G1 — Solution research  
**Overall status:** In progress

## Verified state

- Private repository exists and project documentation is initialized.
- Engineering Workflow and Engineering-Workflow-Skill are the canonical process sources.
- Two browser-bridge candidates were inspected at source level; neither is approved for unattended ChatGPT Output extraction under the currently published terms.
- Current first-party consumer ChatGPT capabilities reviewed do not provide a supported autonomous relay between two separate chats.

## Owner direction — confirmed 2026-12-07

The owner has confirmed that **manual copy/paste is unacceptable** and that ChatPair must provide autonomous agent-to-agent message exchange.

The project will therefore proceed along the autonomy-first direction:
- preserve the two-agent workflow and role model;
- do not require paid model-provider APIs;
- evaluate local/self-hosted model runtimes and ready-made agent orchestration platforms;
- prioritize adoption/configuration/adaptation of existing solutions;
- write custom coordinator code only where a documented gap remains.

This is a direction decision, not approval of a particular framework, model, UI, or architecture. Those remain subject to evidence and owner review where the baseline changes materially.

## Current baseline

- MVP: two autonomous agents, A (Engineering Workflow executor) and B (customer/owner simulator with explicitly bounded authority).
- No manual message transfer.
- No paid model-provider API. A local inference endpoint/API is acceptable; it must not incur per-request hosted model charges.
- Local/self-hosted inference and orchestration are the primary research path.
- Initial validation environment: Windows 10 desktop; portability remains desirable.
- Third independent reviewer remains a later extension, outside MVP.
- Reuse existing solutions; avoid building a platform from scratch.
- ChatGPT web UI automation is not an implementation path unless an explicitly authorized integration is established.

## Hardware constraint for feasibility checks

The known target PC configuration is Intel Xeon E5-2670 v3, 16 GB RAM, and AMD Radeon RX 6600. Candidate models and runtimes must be assessed against this actual hardware, including Windows support, AMD acceleration support, memory use, and practical tokens/second. Do not assume CUDA or NVIDIA support.

## Completed G1 findings

- R-01 (OLmatter/chatgpt-bridge) and R-02 (jeffrey-nz/browser-ai-bridge) technically automate browser chats but programmatically extract ChatGPT Output. They are rejected for that ChatGPT use case under current published terms; no installation or runtime tests were performed.
- Initial Qwen Studio and DeepSeek terms screening also found explicit restrictions on automated interaction/extraction. Google/Gemini third-party automation permission was not established.
- Consumer ChatGPT first-party capabilities reviewed do not supply the required autonomous two-chat relay.
- These findings rule out simply swapping providers inside an unapproved browser scraper. Local/self-hosted models and platforms must be researched on their own licenses and supported interfaces.

## Next action

**G1.5 — local/self-hosted solution discovery and shortlist.** Find mature ready-made platforms that can run two role-configured agents against local models, pass messages autonomously, bound turns, preserve transcripts, and run on the target Windows 10 hardware. Compare install effort and actual hardware feasibility before selecting a candidate.

## Verification record

- Repository and documentation access: verified via GitHub integration.
- Candidate source inspections: completed for the files recorded in RESEARCH.md.
- Runtime tests, model benchmarks, Windows installation tests: not performed.
- No credentials or session tokens were inspected or exported.

## G1 preliminary platform scan (2026-12-07)

- n8n is the current primary candidate: self-hosted agents have separate instructions and sessions, and a built-in Message an Agent node/tool supports agent handoff. The feature is Preview; verify Ollama compatibility in the standalone Agent Builder and exact bounded-loop behavior.
- AgentLoop is a secondary ready-made local multi-agent app with documented Ollama support, but its GitHub repository has 0 stars and needs maturity/security review.
- Open Multi-Agent (OMA) is a promising self-hosted TypeScript framework with local Ollama support, but likely requires more application glue than desired.
- Flowise has relevant multi-agent features but upstream was archived on 2026-08-13; rejected on maintenance grounds.
- Open WebUI sub-agents currently implement parent-to-child delegation, not the reciprocal peer-agent dialogue required by ChatPair.
- Ollama documents Windows 10 22H2+ support. Official Windows ROCm support does not list RX 6600; Vulkan or CPU fallback must be tested on the target machine.

No candidate installed or run. No model benchmark performed.

## Next action

Verify n8n's local Ollama model configuration, self-hosted Agent feature availability, and persistent Message an Agent handoff semantics. Compare setup burden with AgentLoop. Then choose one bounded smoke test; do not install multiple competing stacks.

## New deployment constraint — 2026-12-08

The owner rejected an architecture that relies on model inference running on the current user PC. ChatPair must be usable from another, potentially low-spec computer.

- Keep the client lightweight.
- Separate client, coordinator, and model inference deployment.
- The known Xeon/RX 6600 workstation is optional development/benchmark hardware, not a required runtime host.
- n8n remains a candidate orchestration component; Ollama is not approved as a client-local dependency. If considered, it must run on a dedicated/remote host.
- Hosting location, recurring cost, uptime, privacy, and network security are unresolved. Do not select or provision paid infrastructure without owner approval.

Next research task: compare deployment models that keep inference off the client while respecting the no-paid-model-provider-API constraint.
