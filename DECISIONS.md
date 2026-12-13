# ChatPair — Decision Log

## D-001 — Project objective and initial agent count

- **Status:** Adopted
- **Date:** 2026-12-07
- **Decision:** Build a coordinator/workflow for exactly two autonomous agents in the MVP: an Engineering Workflow executor and a customer/owner simulator with explicitly bounded authority.
- **Rationale:** Automate collaboration between two agents while preserving project governance and approval boundaries.
- **Future option:** A third independent reviewer may later inspect evidence and results. This is not part of MVP.

## D-002 — Initial operating environment

- **Status:** Adopted for initial validation
- **Date:** 2026-12-07
- **Decision:** Windows 10 desktop is the first target. Keep the solution portable where practical.

## D-003 — Engineering process

- **Status:** Adopted
- **Date:** 2026-12-07
- **Decision:** Follow the canonical Engineering Workflow and Engineering-Workflow-Skill. ChatPair-specific files describe project requirements and decisions only.

## D-004 — Do not use third-party browser bridges to extract ChatGPT Output without explicit authorization

- **Status:** Adopted as project constraint
- **Date:** 2026-12-07
- **Decision:** Do not install, run, adapt, or develop unattended automation that reads ChatGPT Output from the consumer web UI using DOM, internal page APIs, clipboard, accessibility tree, screenshots/OCR, or equivalent programmatic extraction methods, absent explicit authorization from OpenAI.
- **Evidence:** Current OpenAI Terms of Use effective 2026-01-01 prohibit automatic/programmatic extraction of data or Output. Official source: https://openai.com/policies/eu-terms-of-use/
- **Consequences:** R-01 and R-02 are rejected for unattended ChatGPT extraction. No installation or runtime test for that use case.
- **Revisit trigger:** Written confirmation from OpenAI or a documented first-party capability that explicitly permits the intended orchestration.

## D-005 — Provider support must be screened independently

- **Status:** Adopted
- **Date:** 2026-12-07
- **Decision:** A bridge's technical support for a provider does not imply the provider permits automated interaction or output extraction. Check current provider terms and documentation before considering any hosted web chat automation.

## D-006 — Autonomy without manual copy/paste is a hard MVP requirement

- **Status:** Confirmed by owner
- **Date:** 2026-12-07
- **Decision:** Manual copying/transferring of messages between agents is not an acceptable operating mode or MVP fallback. ChatPair must exchange messages autonomously.
- **Rationale:** Manual handoff defeats the core purpose of the project.
- **Consequences:** Human-mediated ChatGPT handoff is not an acceptable alternative direction. Do not present it as equivalent to the requested product.

## D-007 — Local/self-hosted agents are the primary implementation direction

- **Status:** Superseded by D-010; not the active product direction
- **Date:** 2026-12-07
- **Decision:** Preserve autonomous operation and avoid paid model-provider APIs by evaluating local/self-hosted model runtimes and ready-made agent platforms. Use existing solutions wherever possible; custom development is a last resort.
- **Rationale:** This is the direction that preserves the defining ChatPair requirement: autonomous agent-to-agent interaction without manual transfer or paid model API.
- **Consequences:** Research local model quality/performance and orchestration platform fit against the target PC before selecting a stack. Local inference APIs are acceptable if they run locally and do not incur hosted model charges.
- **Not yet decided:** Specific runtime, model, orchestration framework, UI, deployment mode, or whether the coordinator needs custom code. Those decisions require candidate evidence and bounded testing.

## D-008 — Client hardware independence

- **Status:** Confirmed for the ChatPair client/coordinator only; does not imply local model inference
- **Date:** 2026-12-08
- **Decision:** ChatPair must not require model inference on the user's current workstation. The client must remain usable from a different, potentially low-spec PC. Heavy model execution must be decoupled from the client device.
- **Rationale:** The user may switch computers; tying ChatPair to the Xeon/RX 6600 workstation would make the system non-portable and unsuitable for weak clients.
- **Consequences:** Treat the workstation's hardware as optional development/test capacity only, not a deployment prerequisite. Evaluate a separately hosted inference service and coordinator, with a lightweight browser/client interface. Local inference on a dedicated host remains possible but is not the same as inference on every client PC.
- **Not yet decided:** Where compute will run (owner-controlled always-on machine, rented/hosted compute, or another no-cost/low-cost service), availability expectations, and acceptable recurring infrastructure costs. Do not assume a paid service is approved.


## D-009 — No current always-on owner host; deployment remains open

- **Status:** Historical deployment note; inference-host research is out of scope under D-010
- **Date:** 2026-12-08
- **Decision:** ChatPair must not assume that a separate always-on owner-controlled computer/server is currently available. Such hardware may become available later, but deployment planning must remain viable without it.
- **Consequences:** Compare owner-controlled hosting, rented compute, genuinely free hosted capacity, and hybrid deployment. Keep model inference off the lightweight client. Treat infrastructure rental as distinct from paid model-provider API usage.
- **Approval boundary:** No paid hosting, recurring infrastructure charge, or provider selection is authorized by this decision. Verify terms, automated-use permission, quotas, uptime, privacy, and security before considering a free hosted service.
- **Not yet decided:** Deployment host, coordinator location, inference location, provider, and acceptable recurring infrastructure budget.


## D-010 — Preserve ordinary ChatGPT chats as the MVP endpoints

- **Status:** Confirmed product baseline
- **Date:** 2026-12-08
- **Decision:** ChatPair's MVP coordinates two ordinary ChatGPT conversations: Chat A (Engineering Workflow) and Chat B (bounded customer/owner simulator). It is not a local/self-hosted model-agent platform.
- **Requirements:** Autonomous message relay is mandatory; manual copy/paste is unacceptable; paid model-provider APIs are not approved.
- **Rationale:** Replacing the two ChatGPT chats with Ollama/n8n agents or another local model stack changes the product premise and was not authorized by the owner.
- **Consequences:** Revert local-agent orchestration as the active product direction. Keep prior local-agent research only as a clearly out-of-scope alternative branch. Focus the next phase on finding a documented/explicitly authorized ChatGPT chat-to-chat integration path.
- **Constraint:** Do not use browser/UI automation that programmatically extracts ChatGPT Output unless an explicitly supported/authorized basis is established. Do not treat technical feasibility as permission.


## D-011 — MCP Events is a conditional integration lead, not an approved scope change

- **Status:** Research finding; owner decision required
- **Date:** 2026-12-08
- **Decision:** Retain OpenAI MCP Events plus a custom MCP server as the leading first-party technical candidate for autonomous message relay, but do not implement it yet.
- **Evidence:** OpenAI documents webhook subscriptions that deliver events into subscribed ChatGPT Work chats, alongside MCP tools for external application actions. Official documentation: https://developers.openai.com/plugins/build/mcp-events and https://help.openai.com/en/articles/12584461-connecting-custom-mcp-servers-in-chatgpt
- **Potential architecture:** Each of two separate Work chats subscribes to messages addressed to it. ChatPair's MCP server exposes bounded send/receive/acknowledge/run-control tools and emits signed webhook events to the other chat. This avoids extracting ChatGPT Output from its web UI and does not inherently require a model-provider API. This is a hypothesis requiring an authorized smoke test, not a proven implementation.
- **Gates:** MCP Events is documented for Work chats, not ordinary Chat-mode chats. Full custom MCP write access is currently documented for Business and Enterprise/Edu; Pro is read/fetch only, and Go is not listed. Event-triggered Scheduled Tasks are unavailable to Go and do not by themselves provide a general ChatPair message bus.
- **Approval boundary:** Do not change D-010. The owner must explicitly approve (1) replacing ordinary Chat-mode conversations with Work chats and (2) access to an eligible workspace plan. No paid workspace or plan change is approved by this finding.
- **Next step:** G1.2a owner decision. If rejected, retain the original product baseline and blocker; do not switch to local agents or browser extraction.


## D-012 — Reject MCP Events / Work workspace route

- **Status:** Confirmed by owner; rejected
- **Date:** 2026-12-08
- **Decision:** Do not migrate ChatPair endpoints from ordinary ChatGPT chats to ChatGPT Work chats, and do not obtain a Business or Enterprise/Edu workspace for this purpose.
- **Owner direction:** The transition is unacceptable. The product baseline in D-010 remains unchanged.
- **Consequences:** R-11 (MCP Events + custom MCP server) is rejected as an implementation route for the current project. Do not build, configure, or test a Work-chat relay.
- **Additional eligibility finding:** OpenAI's current documentation limits full custom MCP write access to Business and Enterprise/Edu; Pro is read/fetch only, and Go is not listed. Thus custom MCP tools do not provide a viable write-capable path on the current plan either.
- **Preserved requirements:** Two ordinary ChatGPT chats; autonomous message relay; no manual copy/paste; no paid model-provider API; no local model substitution.
- **Next direction:** Continue investigating only paths that preserve ordinary Chat-mode chats and are explicitly supported/authorized. Do not reopen Work/Business or local-agent alternatives unless the owner independently changes this decision.


## D-013 — Approve mock-based ChatPair Core development

- **Status:** Adopted
- **Date:** 2026-12-09
- **Decision:** Proceed with the design and implementation of ChatPair Core using deterministic mock adapters while the live integration path for two ordinary Chat-mode conversations remains unresolved.
- **Rationale:** The coordinator, workflow, permission, persistence, turn-control, memory, audit, and recovery logic can be developed and verified independently of the browser transport. This avoids idle time without weakening the product requirements.
- **Scope:** Follow `CORE_SPEC.md`. The MVP still targets exactly two ordinary ChatGPT conversations, with Engineer and Customer roles. The mock adapters are test fixtures, not replacement AI agents or an alternative operating mode.
- **Explicit exclusions:** This decision does not authorize browser DOM extraction, hidden endpoints, clipboard/accessibility/OCR extraction, Work-chat migration, paid model-provider APIs, local LLMs, or arbitrary OS command execution.
- **Acceptance boundary:** Passing mock-adapter tests verifies Core behavior only. It does not prove live ChatGPT compatibility or provider authorization.
- **Next task:** C1.1 — create the minimal Python project skeleton, configuration, SQLite connection, migration baseline, logging, and pytest setup.


## D-014 — Explicit human-owner message identity

- **Status:** Adopted for C8.2 implementation
- **Date:** 2026-12-13
- **Decision:** Owner-originated messages must be represented as messages from a distinct `human_owner` actor, never by assigning an Engineer or Customer participant ID. Participant-originated messages retain their existing participant identity.
- **Data model direction:** Add an explicit sender actor type to persisted messages and handoff records. The participant sender reference is nullable only for owner-originated messages; recipient identity remains a required, enabled participant in the same project. Enforce the valid combinations with database constraints and application validation.
- **Runtime behavior:** The authenticated owner may enqueue a message addressed to either enabled participant. The existing queue, adapter dispatch, idempotency, response observation, and reply-forwarding path remain in use. The owner-originated handoff must be auditable and must not be interpreted as a participant-to-participant turn or impersonation.
- **History/UI:** The unified activity feed displays `Владелец` as the sender and the selected participant as recipient. Replies appear under the actual responding participant. No fake participant record is created.
- **Safety boundary:** This is local/mock behavior only. It does not authorize or claim live ChatGPT transport, browser extraction, or paid model-provider APIs.
- **Compatibility:** Existing participant messages and historical rows must remain readable without data loss. Schema migration must be forward-only and tested against an existing database.


## D-015 ? Explicit system actor identity for orchestration messages

**Status:** Accepted
**Date:** 2026-12-13

The orchestration runtime must be able to instruct an enabled participant without impersonating the human owner or another participant. Message envelopes and handoff records therefore support a third sender identity, system, with a null participant sender reference. System-originated messages retain the same project/run scope, immutable envelope, idempotency, queue, adapter dispatch, handoff accounting, and delivery safety rules as other messages.

A completed response to a system-originated message is captured as SYSTEM_REPLY_RECEIVED audit activity and is not automatically forwarded to a fabricated participant. Delayed response observation follows the same rule. The system actor does not gain owner permissions: evidence acceptance, approvals, and other owner-only decisions remain human-owner operations.

The change is local/mock-adapter infrastructure only. It does not introduce live model transport or treat deterministic mock replies as semantic agent work.
