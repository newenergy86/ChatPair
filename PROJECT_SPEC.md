# ChatPair — Project Specification

**Status:** Draft for G0 owner review  
**Workflow baseline:** Engineering-Workflow 0.1.0-draft  
**Skill Pack baseline:** Engineering-Workflow-Skill 0.1.0-draft

## 1. Problem statement

The project owner wants two existing ChatGPT conversations to collaborate autonomously on a task by exchanging messages, where one conversation follows an engineering workflow and the second represents the task owner/customer within explicitly supplied requirements and authority boundaries.

The system should remove manual copy/paste between chats. It must not depend on paid model-provider APIs.

## 2. Objective

Deliver a small, reliable coordinator that can:
- connect to two existing, separately authenticated chat sessions;
- deliver a message from one selected session to the other;
- detect when a response is complete and retrieve the response text;
- route the response back according to a bounded conversation protocol;
- show each agent's state and the conversation history;
- stop safely on completion, error, timeout, ambiguity, or iteration limit;
- preserve enough state to resume or diagnose a run.

The primary proof is a controlled end-to-end exchange between two separate ChatGPT conversations without human copying messages.

## 3. Roles

### Agent A — Workflow / Engineering agent
Follows the Engineering Workflow Skill Pack and project instructions. It analyzes the task, researches existing solutions, proposes and performs bounded work when tools permit, and records evidence and decisions.

### Agent B — Customer / Owner simulator
Represents the project owner only within the source task brief and explicit delegated authority. It answers requirement questions, clarifies priorities, evaluates proposals against the brief, and identifies decisions outside its authority. It must not invent new owner preferences or silently approve scope/baseline changes.

### Future Agent C — Independent reviewer (out of MVP)
May independently inspect the evidence, requirements, reasoning, and result. It must be able to disagree and identify unresolved issues. Agreement between A and B is not sufficient proof of correctness.

## 4. In scope for MVP

- Two chat sessions, initially ChatGPT.
- Browser-based interaction through the ordinary user-facing web interface or a suitable existing bridge.
- Local coordinator running on the user's computer.
- Explicit agent identity and role configuration.
- Message routing and response-completion detection.
- Configurable maximum turns/rounds, timeouts, and stop conditions.
- Visible run state and a readable transcript.
- Basic error handling and safe manual stop.
- Session-state persistence sufficient to resume or recover where technically feasible.
- Windows 10 as the first validation environment, without imposing a Windows-only architecture.

## 5. Out of scope for MVP

- Paid model-provider APIs or API-based model orchestration.
- Local inference / Ollama integration.
- Third or additional agents.
- General-purpose workflow builder, plugin marketplace, or elaborate GUI.
- Autonomous purchasing, sending external communications, or other consequential external actions.
- Circumvention of CAPTCHA, authentication, rate limits, access controls, or platform safeguards.
- Guarantee of unattended availability or immunity to web-interface changes.

## 6. Constraints and assumptions

- The user has normal access to the relevant ChatGPT web sessions.
- The coordinator will operate on a machine and browser profile controlled by the user.
- Browser UI changes can break automation; provider behavior and terms may constrain automation. These constraints must be checked before adoption.
- No secrets should be extracted or written to project logs.
- The exact browser, automation framework, and candidate bridge are not yet selected.
- Initial target OS is Windows 10; portability to other desktop operating systems is desirable but not yet an acceptance requirement.
- A local HTTP API may be used between the coordinator and browser bridge, but not as a model inference API.

## 7. Acceptance criteria

MVP is accepted only when all required criteria below are demonstrated in the target environment and evidence is recorded.

| ID | Criterion | Verification |
|---|---|---|
| CP-AC-01 | Two distinct ChatGPT sessions can be identified reliably | Manual integration test; confirm distinct chat targets |
| CP-AC-02 | Coordinator can send a message to the intended session | End-to-end test and transcript |
| CP-AC-03 | Coordinator detects completion and obtains the full reply | Test for normal and delayed response |
| CP-AC-04 | Reply can be routed to the other session without manual copy/paste | Multi-turn test |
| CP-AC-05 | At least 10 alternating message handoffs complete in one controlled run | Recorded test transcript |
| CP-AC-06 | Run halts at configured turn/round limit | Boundary test |
| CP-AC-07 | Run halts safely on error or timeout and reports cause | Fault/timeout test |
| CP-AC-08 | Human can stop the run promptly | Manual stop test |
| CP-AC-09 | Transcript and run state are available after completion/restart, to the extent supported | Persistence/recovery test |
| CP-AC-10 | No model-provider API key or paid model API is used | Configuration and network-path inspection |
| CP-AC-11 | No browser credentials/session tokens are exported or written to logs | Code/configuration inspection |

"10 alternating handoffs" means 10 completed transfers of a response from one agent to the other after the initial task message; the exact count convention must be reflected in the test report.

## 8. Safety and control

- Agent B is a simulator, not the actual project owner.
- No agent may approve a material scope, budget, architecture, safety, procurement, or external-action decision unless that approval was explicitly delegated in the task brief.
- Human stop control is mandatory.
- The coordinator must bound turns, response wait time, and total run duration.
- Treat chat output as untrusted content; never execute arbitrary commands or code suggested by a chat automatically.
- Never expose authentication secrets in logs or transcripts.

## 9. Open decisions

- Which candidate bridge should be adopted, adapted, or rejected?
- Which browser(s) and browser profile strategy are practical?
- Should agents use separate browser profiles, separate browser instances, or isolated tabs?
- What minimum persistence is appropriate for the first MVP?
- What operational constraints apply to automated interaction with the ChatGPT web UI?
- What precise stop/completion protocol should agents use?

## 10. Change control

Changes to this specification's objective, scope, constraints, architecture baseline, or acceptance criteria require explicit project-owner approval. Clarifications that do not alter the baseline may be recorded as routine updates with rationale.