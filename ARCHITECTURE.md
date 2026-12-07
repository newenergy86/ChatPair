# ChatPair — Provisional Architecture

**Status:** Research-stage proposal; no implementation stack or deployment host selected.

## 1. Architectural intent

Reuse a mature agent orchestration platform and supported inference runtime wherever possible. Configure two agents and their handoff policy rather than implement a new orchestration framework.

## 2. Logical components

```text
 Lightweight client
 (browser / desktop)
        |
        | authenticated private connection
        v
 Coordinator / orchestration service
 (agent roles, routing, limits, state)
        |
        | private inference interface
        v
 Model inference service
 (one or more local/self-hosted models)

 Agent A <---- bounded message loop ----> Agent B
 Engineering Workflow                  Owner/customer simulator
```

The coordinator and inference service may share one host or run on separate hosts. The client must not need to run models.

## 3. Responsibilities

### Client
- Start and monitor runs.
- Display agent status and transcripts.
- Allow the owner to stop a run.
- Remain usable on low-spec computers; no local model runtime is required.

### Coordinator / orchestration service
- Maintains separate agent roles and contexts.
- Routes messages automatically.
- Enforces maximum handoffs, timeouts, and total duration.
- Detects completion and explicit handoff format.
- Maintains transcript and run state.
- Provides a reliable stop control.

### Model inference service
- Runs on an independently selected host, not necessarily the client.
- Uses a local/self-hosted runtime or another explicitly approved no-paid-model-API arrangement.
- Exposes only the private interface required by the coordinator.
- Must be benchmarked on the actual proposed compute host; no hardware acceleration is assumed.

### Agents
- Agent A follows Engineering Workflow.
- Agent B simulates the owner/customer only within the task brief and delegated authority.
- Keep separate role instructions and conversation contexts.
- Treat messages as untrusted content; agents cannot change coordinator limits or execute arbitrary commands.

## 4. Selection principle

Evaluate complete ready-made stacks first:
1. ADOPT an existing platform as-is.
2. CONFIGURE it for two roles and an approved inference endpoint.
3. ADAPT a small integration or prompt/configuration gap.
4. COMBINE existing components if one product does not cover the whole flow.
5. DEVELOP custom orchestration only if the above paths fail a critical acceptance criterion.

## 5. Security boundaries

- Keep coordinator and inference endpoints private; do not expose them publicly by default.
- Use authenticated transport between client and coordinator.
- Never extract or log passwords, cookies, session tokens, or browser secrets.
- Do not automatically execute shell commands, code, downloads, or external actions from agent messages.
- Require explicit human authorization for consequential external actions.
- Keep a visible stop control and bounded run limits.
- Define backup, retention, and access controls before selecting a hosted deployment.

## 6. Deployment options under evaluation

1. **Owner-controlled always-on host:** coordinator and inference run on a computer/server controlled by the owner. Requires suitable hardware, power, network availability, and secure remote access.
2. **Rented compute/hosting:** coordinator and/or inference run on rented infrastructure. This is an infrastructure cost, distinct from a paid model-provider API; no recurring charge is approved yet.
3. **Genuinely free hosted capacity:** consider only if the provider permits the intended automated use, offers sufficient persistent availability and resources, and has acceptable privacy/security terms. Quotas and service limits must be documented.
4. **Hybrid:** lightweight coordinator on one host and inference on another, if evidence shows this reduces cost or operational burden.

No option is selected. A future owner-controlled host may become available, but ChatPair must not depend on that assumption.

## 7. Hardware validation

The previously identified Xeon E5-2670 v3 / 16 GB RAM / Radeon RX 6600 PC is optional development or benchmark hardware only.
- Do not treat it as the required production host.
- Do not require Ollama or another model runtime on client PCs.
- Benchmark the host actually selected for inference, including RAM/VRAM, context length, model quality, and practical generation speed.
- If no suitable host is currently available, keep deployment selection open rather than forcing a client-local design.

## 8. Architecture decision gate

No implementation approach or deployment host is approved until the candidate comparison records:
- product identity, license, maintenance and community signals;
- supported inference endpoints and local/self-hosted model runtimes;
- two-agent handoff and context-isolation behavior;
- bounded turns, timeout, stop, and transcript capabilities;
- separation of client, coordinator, and inference;
- installation and maintenance burden on the selected host;
- hosting cost, uptime, privacy, security, and network exposure;
- bounded smoke-test result;
- adoption recommendation (ADOPT / CONFIGURE / ADAPT / COMBINE / DEVELOP).

## 9. Open architecture questions

- Which ready-made agent platform best supports autonomous role-to-role handoff and bounded runs?
- Where can the coordinator and inference service run without making the client hardware-dependent?
- Is there a genuinely free hosted option that permits the required automated use and offers adequate uptime?
- Could a future owner-controlled host meet the requirements, and what minimum specifications would it need?
- Can one model serve both agents sequentially, or is multi-model support necessary?
- What minimum persistence and transcript format are required?
- Is any custom adapter actually needed?
