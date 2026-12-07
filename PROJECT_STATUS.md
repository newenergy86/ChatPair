# ChatPair — Project Status

**Last updated:** 2026-12-08  
**Lifecycle:** G1 — Supported ChatGPT integration research  
**Overall status:** Blocked pending an authorized integration path

## Product objective — owner-confirmed

ChatPair is intended to coordinate **two ordinary ChatGPT conversations**, not two locally hosted model agents.

- **Chat A:** ordinary ChatGPT chat following Engineering Workflow; acts as engineering executor.
- **Chat B:** ordinary ChatGPT chat simulating the customer/project owner within explicitly delegated authority.
- ChatPair automatically relays messages, detects completed replies, enforces bounded turns/timeouts/stop, and stores the transcript.
- Manual copy/paste is unacceptable.
- Paid model-provider APIs are not approved.

This product premise is a hard baseline. Replacing ChatGPT with Ollama, n8n agents, AgentLoop, OMA, or another local/self-hosted model-agent system is a material scope change and has not been approved.

## Verified research state

- First-party consumer ChatGPT capabilities reviewed so far do not provide a supported autonomous relay between two separate chats.
- The two browser-bridge candidates inspected (OLmatter/chatgpt-bridge and jeffrey-nz/browser-ai-bridge) programmatically extract ChatGPT Output. They are not approved for this use under the currently reviewed terms; no installation or runtime tests were performed.
- Initial Qwen Studio and DeepSeek terms screening also found explicit restrictions on automated interaction/extraction. Google/Gemini third-party automation permission was not established.
- No authorized third-party ChatGPT chat-to-chat relay path has yet been identified.

## Current baseline

- Exactly two ordinary ChatGPT conversations in MVP.
- Autonomous message exchange; no manual copying.
- No paid model-provider API.
- Agent roles and approval boundaries as specified in PROJECT_SPEC.md.
- Lightweight client and a coordinator/bridge are implementation components, not replacements for the ChatGPT endpoints.
- Third independent reviewer chat remains a later extension, outside MVP.
- Reuse an existing supported integration where possible; custom development only if a permitted interface exists.

## Scope correction — 2026-12-08

A previous research branch drifted into local/self-hosted model orchestration (n8n + Ollama, AgentLoop, OMA). That is not the original ChatPair objective. Those products may be relevant only as explicitly owner-approved alternative products; they are not candidates for the current MVP and must not drive the architecture or roadmap.

The client/compute separation requirement remains useful only for ChatPair's own coordinator/UI. It does not imply that ChatPair should host or run its own language models.

## Next action

**G1.2 — authorized integration feasibility.** Re-check first-party ChatGPT capabilities and seek a documented or written-authorized method for two separate chats to exchange messages automatically without paid model-provider API calls. Do not perform browser extraction tests or install bridge candidates unless the exact method is explicitly authorized.

## Verification record

- Repository documentation access: verified via GitHub integration.
- Browser-bridge source inspections and policy research: recorded in RESEARCH.md.
- First-party feature review: recorded in RESEARCH.md.
- No bridge installed or run; no credentials or session tokens inspected/exported.
- No local model runtime or agent framework installed.
- No hosting provider selected or provisioned.
