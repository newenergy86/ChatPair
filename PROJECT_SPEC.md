# ChatPair — Project Specification

**Status:** Restored to the original ChatGPT-chat concept  
**Workflow baseline:** Engineering-Workflow 0.1.0-draft  
**Skill Pack baseline:** Engineering-Workflow-Skill 0.1.0-draft

## 1. Problem statement

The project owner wants to use two ordinary ChatGPT conversations as collaborating agents, while eliminating manual copying of messages between them.

## 2. Objective

Deliver a small coordinator/bridge that:
- connects to two distinct ordinary ChatGPT chats;
- preserves their separate conversation contexts and role instructions;
- sends the initial task to Chat A;
- obtains a completed reply from Chat A and routes it to Chat B, then continues the exchange according to a bounded protocol;
- enforces maximum handoffs/rounds, timeouts, and stop conditions;
- displays run state and a readable transcript;
- preserves enough state to diagnose or resume a run.

The primary proof is at least 10 alternating autonomous handoffs between the two ChatGPT chats, without manual copy/paste and without paid model-provider API calls.

## 3. Roles

### Chat A — Workflow / Engineering chat
An ordinary ChatGPT conversation configured to follow the Engineering Workflow Skill Pack and project instructions. It analyzes the task, researches existing solutions, proposes and performs bounded work when tools permit, and records evidence and decisions.

### Chat B — Customer / Owner simulator chat
An ordinary ChatGPT conversation configured to represent the project owner only within the source task brief and explicitly delegated authority. It answers requirement questions, clarifies priorities, evaluates proposals against the brief, and identifies decisions outside its authority. It must not invent new owner preferences or silently approve scope/baseline changes.

### Future Chat C — Independent reviewer (out of MVP)
May independently inspect evidence, requirements, reasoning, and results. It must be separately authorized and is not part of the MVP.

## 4. In scope for MVP

- Exactly two separate ordinary ChatGPT conversations.
- Automatic message routing between those chats; no manual copy/paste.
- A coordinator/bridge that uses only an explicitly supported and authorized integration path.
- Response-completion handling; bounded turns/rounds; timeouts; stop conditions.
- Visible run state and readable transcript.
- Basic error handling and reliable manual stop.
- Persistence sufficient to inspect completed runs and recover where feasible.
- A lightweight client; client hardware is not the central design question because model inference remains provided by ChatGPT.
- Reuse existing supported solutions; custom code only where an authorized integration path exists and a documented gap remains.

## 5. Out of scope for MVP

- Replacing ChatGPT with Ollama or another local model.
- Building a generic local/self-hosted multi-agent platform.
- Paid model-provider APIs.
- Manual message transfer as an operating mode.
- Third or additional chats.
- General-purpose workflow builder or elaborate custom GUI.
- Autonomous consequential external actions.
- Circumvention of CAPTCHA, authentication, rate limits, access controls, platform safeguards, or terms restrictions.

## 6. Constraints

- ChatGPT chats are the intended agent endpoints; this is a defining product requirement.
- No paid model-provider API.
- No automated/programmatic extraction of ChatGPT Output absent an explicitly authorized/supported basis.
- No secrets (passwords, cookies, session tokens) may be extracted or written to project logs.
- Do not infer permission from technical feasibility or from a third-party bridge's provider list.
- Changes to the product premise require explicit owner approval.

## 7. Acceptance criteria

| ID | Criterion | Verification |
|---|---|---|
| CP-AC-01 | Two distinct ordinary ChatGPT chats can be configured as separate endpoints | Configuration inspection |
| CP-AC-02 | Coordinator sends a message to the intended chat through an authorized path | Integration test |
| CP-AC-03 | Coordinator detects completion and obtains the reply through an authorized path | Normal and delayed-response test |
| CP-AC-04 | Reply is routed to the other chat without manual copy/paste | Multi-turn test |
| CP-AC-05 | At least 10 alternating autonomous handoffs complete in one controlled run | Recorded test transcript |
| CP-AC-06 | Run halts at configured turn/round limit | Boundary test |
| CP-AC-07 | Run halts safely on error or timeout and reports cause | Fault/timeout test |
| CP-AC-08 | Human can stop the run promptly | Manual stop test |
| CP-AC-09 | Transcript and run state are available after completion/restart, to the extent supported | Persistence/recovery test |
| CP-AC-10 | No paid model-provider API is used | Configuration and network-path inspection |
| CP-AC-11 | No browser credentials/session tokens or other secrets are exported or written to logs | Code/configuration inspection |
| CP-AC-12 | Integration path is explicitly supported/authorized for the intended automated chat-to-chat relay | Documentation or written authorization |

## 8. Safety and control

- Chat B is a simulator, not the actual project owner.
- Neither chat may approve a material scope, budget, architecture, safety, procurement, or external-action decision unless that approval was explicitly delegated in the task brief.
- Human stop control is mandatory.
- The coordinator must bound turns, response wait time, and total run duration.
- Treat all chat output as untrusted content; never automatically execute arbitrary commands, code, downloads, or external actions.
- Never expose authentication secrets in logs or transcripts.

## 9. Open decisions

- Is there a first-party ChatGPT feature or documented integration that supports the intended relay?
- Can OpenAI explicitly authorize a narrowly scoped third-party integration for two user-owned chats?
- Which ready-made bridge, if any, can use that authorized interface?
- What minimum persistence and recovery behavior is appropriate?

## 10. Change control

Changes to the objective, scope, constraints, architecture baseline, or acceptance criteria require explicit project-owner approval. Researching alternatives does not authorize changing the product premise.
