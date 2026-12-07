# ChatPair — Project Status

**Last updated:** 2026-12-08  
**Lifecycle:** G1 — Supported ChatGPT integration research  
**Overall status:** Blocked on current Go plan; conditional MCP Events lead identified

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
- **New lead R-11 — MCP Events:** OpenAI documents webhook event subscriptions that can deliver events into a subscribed ChatGPT Work chat. A custom MCP server can also expose tools for sending/receiving messages. This could technically support an autonomous relay between two separately subscribed Work chats without scraping ChatGPT Output or using a model-provider API.
- **Current-plan blocker:** OpenAI's current documentation limits custom MCP server connections/full MCP write access to Business and Enterprise/Edu; Pro is read/fetch only, and Go is not listed. MCP Events is documented for Work chats, not ordinary Chat-mode chats. Event-triggered Scheduled Tasks are explicitly unavailable to Go and, in any case, support only specific connected-app events.
- Therefore R-11 is a promising **conditional** path, not an available or accepted implementation on the current Go plan. It requires both an owner-approved endpoint-mode change from Chat to Work and eligible workspace access. No such change or expenditure is approved.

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

**G1.2 — owner decision on conditional MCP Events route.** The next viable first-party lead requires two explicit changes/approvals: use ChatGPT Work chats as endpoints rather than ordinary Chat-mode chats, and obtain access to a Business or Enterprise/Edu workspace with custom MCP write tools and MCP Events. Until approved, preserve the current baseline and do not implement or test a browser-extraction workaround.

## Verification record

- Repository documentation access and update: verified via GitHub integration.
- Browser-bridge source inspections and policy research: recorded in RESEARCH.md.
- First-party feature review and MCP Events lead: recorded in RESEARCH.md.
- No bridge installed or run; no credentials or session tokens inspected/exported.
- No local model runtime or agent framework installed.
- No hosting provider selected or provisioned.
- No paid model-provider API used.
