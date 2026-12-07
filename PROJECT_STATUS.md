# ChatPair — Project Status

**Last updated:** 2026-12-08  
**Lifecycle:** G1 — Supported ChatGPT integration research  
**Overall status:** Blocked — no supported autonomous relay for two ordinary Chat-mode chats identified

## Product objective — owner-confirmed

ChatPair is intended to coordinate **two ordinary ChatGPT conversations**, not two locally hosted model agents.

- **Chat A:** ordinary ChatGPT chat following Engineering Workflow; acts as engineering executor.
- **Chat B:** ordinary ChatGPT chat simulating the customer/project owner within explicitly delegated authority.
- ChatPair automatically relays messages, detects completed replies, enforces bounded turns/timeouts/stop, and stores the transcript.
- Manual copy/paste is unacceptable.
- Paid model-provider APIs are not approved.

This product premise is a hard baseline. Replacing ChatGPT with Ollama, n8n agents, AgentLoop, OMA, or another local/self-hosted model-agent system is a material scope change and has not been approved.

## Verified research state

- First-party consumer ChatGPT features reviewed do not expose an autonomous relay between two separate ordinary Chat-mode conversations.
- Browser bridges OLmatter/chatgpt-bridge and jeffrey-nz/browser-ai-bridge programmatically extract ChatGPT Output. They remain rejected for this use absent explicit authorization; neither was installed or run.
- Initial Qwen Studio and DeepSeek terms screening found explicit restrictions on automated interaction/extraction. Google/Gemini third-party automation permission remains unestablished.
- **Research lead R-11 — MCP Events:** OpenAI documents webhook event subscriptions for Work chats and custom MCP tools. This route was assessed but is now **rejected by owner decision D-012** because it requires Work chats and eligible Business/Enterprise/Edu access. It does not preserve the ordinary Chat-mode endpoint baseline.
- **Custom MCP write access:** Current OpenAI documentation limits full custom MCP write access to Business and Enterprise/Edu; Pro is read/fetch only, and Go is not listed. This is not a viable current-plan write path.
- No supported first-party route has yet been identified for autonomous relay between two ordinary Chat-mode conversations under the no-paid-model-API constraint.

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

**G1.3 — continue supported-integration research for ordinary Chat-mode chats only.** Exclude Work chats, Business/Enterprise workspace migration, custom MCP write access unavailable on the current plan, browser extraction, and local model agents. Investigate only documented mechanisms that can autonomously deliver a new message into a separate ordinary Chat-mode conversation and return its reply without programmatically extracting ChatGPT Output. If no such mechanism exists, document the blocker rather than weakening the requirements.

## Verification record

- Repository documentation access and update: verified via GitHub integration.
- Browser-bridge source inspections and policy research: recorded in RESEARCH.md.
- First-party feature review, MCP Events lead, and owner rejection: recorded in RESEARCH.md and D-012.
- No bridge installed or run; no credentials or session tokens inspected/exported.
- No local model runtime or agent framework installed.
- No hosting provider selected or provisioned.
- No paid model-provider API used.


## G1.3 research result — ordinary Chat-mode integration screen

Official adjacent mechanisms reviewed:
- GPT Actions: conversation-initiated outbound REST calls; no documented external trigger into a separate ordinary chat.
- ChatGPT Apps/custom MCP: custom write access is unavailable on the current Go plan; no documented inbound trigger into a second ordinary Chat-mode chat.
- Scheduled Tasks: event triggers are limited to supported Gmail/Slack/GitHub activity, run in Work, and are unavailable to Go.
- ChatKit: separate embedded chat product, not ordinary ChatGPT conversations.
- Workspace Agent trigger API: triggers published workspace agents, not ordinary Chat-mode conversations.

Sources and detailed assessment are in RESEARCH.md (R-12). **Result: no fit found.** No official mechanism reviewed provides both autonomous inbound delivery into a second ordinary Chat-mode conversation and a supported reply path under the current constraints.

**Current blocker:** the required autonomous Chat-to-Chat relay is not supported by any reviewed official mechanism. Continue bounded research for a newly released first-party capability or written authorization. Do not build around unsupported UI automation or silently change the product premise.

## G1.3 follow-up — ready-made two-chat relay review (2026-12-08)

A new exact-fit project was reviewed: `yunyizhang2202/two-chat-relay`. It selects two existing ChatGPT tabs and automatically relays messages between them. Source inspection confirms DOM-based response extraction and DOM-based message submission. Its README itself warns about possible conflict with OpenAI terms and notes that simulated tests do not guarantee real-site reliability.

**Disposition: not adopted.** It is technically closer to the product than the previous two bridges, but it does not clear the authorization gate. The earlier OLmatter and browser-ai-bridge projects are not known to be broken; neither has been run on the owner's Windows 10 system. Their rejection likewise concerns the extraction method, not proof of technical failure.

No software was installed or executed; no browser sessions, credentials, or tokens were accessed. Current blocker remains unchanged.
