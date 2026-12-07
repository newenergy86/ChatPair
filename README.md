# ChatPair

**Status:** G1 — Local/self-hosted solution research  
**Repository:** https://github.com/newenergy86/ChatPair

ChatPair coordinates two autonomous AI agents without manual message copying and without paid model-provider APIs. The MVP uses two separate roles: an Engineering Workflow executor and a customer/owner simulator with explicitly bounded authority.

## Current objective

Find and configure the shortest reliable ready-made path to autonomous agent-to-agent collaboration using local/self-hosted inference. Build custom orchestration only when existing solutions cannot satisfy a critical requirement.

## Constraints

- Autonomous message exchange is mandatory; manual copy/paste is not an acceptable operating mode.
- No paid model-provider API or per-request hosted inference.
- Prefer ADOPT → CONFIGURE → ADAPT → COMBINE → DEVELOP.
- Initial target: Windows 10 desktop with Intel Xeon E5-2670 v3, 16 GB RAM, AMD Radeon RX 6600.
- Do not assume CUDA; verify AMD acceleration and CPU fallback.
- Preserve clear human stop and approval controls.
- Keep the first implementation to two agents. An independent reviewer is a future extension.
- Do not automate extraction of ChatGPT web Output without explicit authorization.
- Follow the canonical Engineering Workflow and its operational Skill Pack.

## Project records

- [Project specification](PROJECT_SPEC.md)
- [Architecture](ARCHITECTURE.md)
- [Roadmap](ROADMAP.md)
- [Research register](RESEARCH.md)
- [Decision log](DECISIONS.md)
- [Build log](BUILD_LOG.md)
- [Project status](PROJECT_STATUS.md)
- [Agent instructions](AGENTS.md)

## Current state

The owner has confirmed the autonomy-first direction. G1 research is now focused on ready-made local/self-hosted agent platforms and feasible local models for the target PC. No runtime, model, framework, or implementation has yet been selected.

## Deployment constraint

The client must be lightweight and usable from low-spec PCs. Model inference must run independently of the client device. The user's current workstation is optional development/benchmark hardware, not a required runtime host. The location and cost of the coordinator/inference host remain under evaluation.
