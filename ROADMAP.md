# ChatPair — Roadmap

**Status:** Updated after owner direction confirmation on 2026-12-07.

## Product direction

The MVP must provide autonomous agent-to-agent communication without manual copy/paste and without paid model-provider APIs. The primary path is to reuse a local/self-hosted model runtime and a ready-made agent orchestration/UI platform. The project is not to build a new agent platform from scratch.

## Roadmap

| ID | Priority | Task | Effort | Exit criteria |
|---|---|---|---|---|
| G0.1 | P0 | Establish project objective, roles, constraints, and acceptance criteria | S | Project records reflect autonomy-first direction |
| G1.1 | P0 | Close browser-bridge/hosted-chat policy research | S | Rejected candidates and restrictions documented; no prohibited tests |
| G1.2 | P0 | Discover ready-made local/self-hosted agent platforms | M | At least 3 credible candidates or a documented smaller viable market |
| G1.3 | P0 | Compare local model runtimes and model feasibility on target PC | M | Runtime/model shortlist includes Windows, AMD RX 6600, 16 GB RAM, CPU fallback, quality and speed |
| G1.4 | P0 | Validate best candidate through bounded install/smoke test | M | Two separate role-configured agents exchange messages autonomously using a local model; no paid model API |
| G1.5 | P0 | Select adoption path | S | ADOPT / CONFIGURE / ADAPT / COMBINE / DEVELOP recommendation with evidence |
| G2.1 | P0 | Specify bounded two-agent protocol | S | Message envelope, turn accounting, handoff, completion, timeout and stop behavior defined |
| G2.2 | P0 | Finalize architecture around proven components | M | Architecture reflects tested platform/runtime; no speculative custom infrastructure |
| G3.1 | P0 | Configure MVP agents and local inference | M | Agent A and Agent B operate with separate roles and persistent context |
| G3.2 | P0 | Configure coordinator limits, stop control, and transcript | M | Bounded run, visible status, stop, and transcript demonstrated |
| G3.3 | P1 | Add minimal recovery/persistence | M | State survives restart or limitation is explicitly accepted |
| G4.1 | P0 | End-to-end MVP validation | M | Acceptance criteria demonstrated on target PC |
| G5.1 | P2 | Evaluate independent reviewer Agent C | M | Separate proposal and owner approval; no MVP scope creep |

## Execution rules

- Prefer ready-made solutions: ADOPT → CONFIGURE → ADAPT → COMBINE → DEVELOP.
- Do not write a custom orchestration platform before completing candidate discovery and a bounded smoke test.
- Each research activity must have a timebox and explicit exit criteria. Stop investigating a candidate when a critical requirement fails.
- Validate on the actual target hardware; do not infer AMD GPU acceleration from NVIDIA/CUDA documentation.
- No paid model-provider API, no manual copy/paste, and no unattended ChatGPT web-output extraction absent explicit authorization.
- Only the project owner approves material changes to scope, architecture baseline, or acceptance criteria.

## Current next task

G1.2 — discover and compare ready-made local/self-hosted agent platforms that can run two autonomous role-configured agents on the target Windows 10 PC.

## Additional deployment constraint — client hardware independence

ChatPair must be usable from a low-spec client PC. Model inference must not be a requirement on the client device.

Add this deployment work before selecting a final stack:
- identify where the coordinator and inference service will run independently of the client;
- compare owner-controlled always-on host, rented compute, and genuinely free/low-cost hosted options;
- document recurring cost, availability, privacy, security, and setup burden;
- do not assume the user's Xeon/RX 6600 workstation is the production host.

The n8n + Ollama candidate remains a component-level research candidate only. Ollama, if retained, must be evaluated as a remote/dedicated inference service, not a dependency installed on every client PC.
