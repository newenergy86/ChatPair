# ChatPair — Project Specification

**Status:** Updated after owner direction confirmation  
**Workflow baseline:** Engineering-Workflow 0.1.0-draft  
**Skill Pack baseline:** Engineering-Workflow-Skill 0.1.0-draft

## 1. Problem statement

The project owner wants two AI agents to collaborate autonomously on tasks. One agent follows the Engineering Workflow; the other simulates the customer/project owner within explicitly supplied requirements and authority boundaries.

The system must remove manual copy/paste between agents and must not depend on paid model-provider APIs.

## 2. Objective

Deliver a small, reliable system that:
- runs two separately configured agents;
- uses local/self-hosted inference or another explicitly approved no-paid-model-API route;
- passes messages between agents automatically;
- detects response completion and routes the next turn;
- enforces bounded turns, timeouts, and stop conditions;
- displays run state and a readable transcript;
- preserves enough state to diagnose or resume a run.

The primary proof is at least 10 alternating autonomous handoffs between two agents using a local model runtime, without human copying messages and without paid model-provider API calls.

## 3. Roles

### Agent A — Workflow / Engineering agent
Follows the Engineering Workflow Skill Pack and project instructions. It analyzes the task, researches existing solutions, proposes and performs bounded work when tools permit, and records evidence and decisions.

### Agent B — Customer / Owner simulator
Represents the project owner only within the source task brief and explicit delegated authority. It answers requirement questions, clarifies priorities, evaluates proposals against the brief, and identifies decisions outside its authority. It must not invent new owner preferences or silently approve scope/baseline changes.

### Future Agent C — Independent reviewer (out of MVP)
May independently inspect evidence, requirements, reasoning, and results. It must be able to disagree and identify unresolved issues. Agreement between A and B is not sufficient proof of correctness.

## 4. In scope for MVP

- Exactly two autonomous agents with separate role instructions and conversation contexts.
- Local/self-hosted model inference as the primary route.
- Ready-made orchestration and chat UI/platforms should be preferred over custom development.
- Automatic message routing and response-completion handling; no manual copy/paste.
- Configurable maximum turns/rounds, timeouts, and stop conditions.
- Visible run state and readable transcript.
- Basic error handling and reliable manual stop.
- Persistence sufficient to inspect completed runs and recover where feasible.
- Windows 10 as the first validation environment, without imposing a Windows-only architecture.
- Local inference APIs/endpoints are acceptable; paid hosted model-provider APIs are not.

## 5. Out of scope for MVP

- Paid model-provider APIs or per-request hosted model inference.
- Manual message transfer as an operating mode.
- Third or additional agents.
- General-purpose workflow builder, plugin marketplace, or elaborate custom GUI.
- Autonomous purchasing, sending external communications, or other consequential external actions.
- Circumvention of CAPTCHA, authentication, rate limits, access controls, or platform safeguards.
- Guarantee of unattended availability or immunity to model/UI changes.

## 6. Constraints and assumptions

- Known target PC: Intel Xeon E5-2670 v3, 16 GB RAM, AMD Radeon RX 6600.
- Candidate model/runtime must be assessed for Windows 10 support, AMD GPU acceleration, CPU fallback, RAM/VRAM requirements, context length, practical throughput, and output quality.
- Do not assume CUDA or NVIDIA compatibility.
- Prefer existing, maintained projects and reusable components. Custom code requires evidence that no suitable ready-made solution meets the MVP.
- No secrets should be extracted or written to project logs.
- The coordinator should be local-first; any network exposure must be justified and secured.
- Agent output is untrusted input and must not trigger arbitrary code execution or consequential external actions.
- A future hosted model/provider can be considered only if the owner explicitly approves the cost and its terms permit the intended use.

## 7. Acceptance criteria

| ID | Criterion | Verification |
|---|---|---|
| CP-AC-01 | Two distinct agents with separate roles and contexts can be configured | Configuration and UI inspection |
| CP-AC-02 | Coordinator sends a message to the intended agent | End-to-end test and transcript |
| CP-AC-03 | Coordinator detects completion and obtains the full reply | Normal and delayed-response test |
| CP-AC-04 | Reply is routed to the other agent without manual copy/paste | Multi-turn test |
| CP-AC-05 | At least 10 alternating autonomous handoffs complete in one controlled run | Recorded test transcript |
| CP-AC-06 | Run halts at configured turn/round limit | Boundary test |
| CP-AC-07 | Run halts safely on error or timeout and reports cause | Fault/timeout test |
| CP-AC-08 | Human can stop the run promptly | Manual stop test |
| CP-AC-09 | Transcript and run state are available after completion/restart, to the extent supported | Persistence/recovery test |
| CP-AC-10 | No paid model-provider API is used | Configuration and network-path inspection |
| CP-AC-11 | No browser credentials/session tokens or other secrets are exported or written to logs | Code/configuration inspection |

"10 alternating handoffs" means 10 completed transfers of a response from one agent to the other after the initial task message; the exact count convention must be reflected in the test report.

## 8. Safety and control

- Agent B is a simulator, not the actual project owner.
- No agent may approve a material scope, budget, architecture, safety, procurement, or external-action decision unless that approval was explicitly delegated in the task brief.
- Human stop control is mandatory.
- The coordinator must bound turns, response wait time, and total run duration.
- Treat all agent output as untrusted content; never automatically execute arbitrary commands, code, downloads, or external actions.
- Never expose authentication secrets in logs or transcripts.

## 9. Open decisions

- Which ready-made local/self-hosted orchestration platform best fits the MVP?
- Which local inference runtime and model perform acceptably on the target PC?
- Is a custom coordinator necessary, or can an existing platform provide the required bounded two-agent exchange?
- What minimum persistence and recovery behavior is appropriate?
- Which deployment mode is simplest and most reliable on Windows 10?

## 10. Change control

Changes to the objective, scope, constraints, architecture baseline, or acceptance criteria require explicit project-owner approval. Clarifications that do not alter the baseline may be recorded as routine updates with rationale.

## 11. Client hardware independence

The ChatPair client must be lightweight and must not require local model inference. The user must be able to access and operate ChatPair from another PC, including a low-spec machine.

Model inference and orchestration must be deployable separately from the client. A dedicated owner-controlled host or another remote inference arrangement may be evaluated, but no paid service or recurring cost is approved by this requirement alone.

The previously recorded Xeon E5-2670 v3 / 16 GB / RX 6600 workstation is optional development or benchmark hardware, not a required runtime host. Do not make the product architecture dependent on it.

Open deployment question: identify a reliable, affordable compute host that satisfies the no-paid-model-provider-API constraint and remains accessible from lightweight clients.
