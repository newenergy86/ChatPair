# ChatPair — Provisional Architecture

**Status:** Research-stage proposal; no implementation stack selected.

## 1. Architectural intent

Reuse a mature local/self-hosted agent platform and local model runtime wherever possible. The MVP should configure two agents and their handoff policy rather than implement a new orchestration framework.

## 2. Logical components

```text
             Local agent platform
        (roles, turn routing, run limits)
                  /       \
                 /         \
       Agent A                 Agent B
    Engineering              Customer /
      Workflow               Owner simulator
          \                    /
           \                  /
             Local model runtime
          (one or more local models)

       Local transcript / run state
```

The actual candidate may combine the platform, UI, model runtime, and persistence differently. This is a logical view, not an approved stack.

## 3. Responsibilities

### Agent platform / coordinator
- Maintains separate agent roles and contexts.
- Routes messages automatically.
- Enforces maximum handoffs, timeouts, and total duration.
- Detects completion and explicit handoff format.
- Maintains transcript and run state.
- Provides a reliable manual stop.

### Local model runtime
- Performs inference locally or on a self-hosted machine under owner control.
- Does not require paid per-request model-provider API calls.
- Exposes only the local interface required by the selected platform.
- Must be benchmarked on the target hardware; GPU acceleration is not assumed.

### Agents
- Agent A follows Engineering Workflow.
- Agent B simulates the owner/customer only within the task brief and delegated authority.
- Keep separate role instructions and conversation contexts.
- Treat messages as untrusted content; agents cannot change coordinator limits or execute arbitrary commands.

## 4. Selection principle

Evaluate complete ready-made stacks first:
1. ADOPT an existing platform as-is.
2. CONFIGURE it for two roles and local inference.
3. ADAPT a small integration or prompt/configuration gap.
4. COMBINE existing components if one product does not cover the whole flow.
5. DEVELOP custom orchestration only if the above paths fail a critical acceptance criterion.

## 5. Security boundaries

- Prefer local-only model and coordinator endpoints.
- Do not expose local inference or orchestration ports to the public internet by default.
- Never extract or log passwords, cookies, session tokens, or browser secrets.
- Do not automatically execute shell commands, code, downloads, or external actions from agent messages.
- Require explicit human authorization for consequential external actions.
- Keep a visible stop control and bounded run limits.

## 6. Hardware validation

Target PC known at planning time: Intel Xeon E5-2670 v3, 16 GB RAM, AMD Radeon RX 6600.
- Verify Windows 10 support and install path.
- Verify whether AMD acceleration is supported on the selected OS/runtime; otherwise measure CPU fallback.
- Record model quantization, RAM/VRAM consumption, context length, and observed generation speed.
- Do not select a model solely on parameter count or benchmark claims from another hardware configuration.

## 7. Open architecture questions

- Which ready-made agent platform supports autonomous role-to-role handoff and bounded runs?
- Which local model runtime is simplest and stable on Windows 10 with this AMD GPU?
- Can one local model serve both agents sequentially, or is multi-model support necessary?
- What minimum persistence and transcript format are required?
- Is any custom adapter actually needed?

## 8. Architecture decision gate

No implementation approach is approved until the candidate comparison records:
- repository/product identity, license, maintenance and community signals;
- supported local runtimes and model formats;
- two-agent handoff and context-isolation behavior;
- bounded turns, timeout, stop, and transcript capabilities;
- Windows 10 installation and dependency burden;
- AMD GPU and CPU fallback behavior;
- security model and network exposure;
- bounded smoke-test result;
- adoption recommendation (ADOPT / CONFIGURE / ADAPT / COMBINE / DEVELOP).

## 9. Client / compute separation

The user's workstation is a client device, not the assumed inference host. ChatPair must remain usable from low-spec PCs.

Logical deployment should separate:
- **Client:** lightweight browser or desktop interface for starting runs, monitoring status, reviewing transcripts, and stopping work.
- **Coordinator / orchestration service:** maintains agent sessions, routing, turn limits, persistence, and run state on a host independent of the client.
- **Inference service:** serves the selected model(s) to the coordinator over a private/secured interface. It may run on the same host as the coordinator or on a separate compute host.

The current Xeon/RX 6600 PC may be used for development or optional inference experiments, but it is not a mandatory deployment target. Do not require Ollama or another model runtime to be installed on every client PC.

Deployment location, hosting cost, uptime, network security, and ownership of the compute host remain open decisions. A hosted model-provider API with per-request charges is still outside the approved constraints.
