# ChatPair — Roadmap

**Status:** Updated 2026-12-08 after confirming client/compute separation and that no dedicated always-on host is currently available.

## Product direction

The MVP must provide autonomous agent-to-agent communication without manual copy/paste and without paid model-provider APIs. The client must remain lightweight and usable from a low-spec computer. Reuse an existing orchestration platform and inference runtime wherever possible.

## Roadmap

| ID | Priority | Task | Effort | Exit criteria |
|---|---|---|---|---|
| G0.1 | P0 | Establish objective, roles, constraints, and acceptance criteria | S | Project records reflect autonomy-first direction and client/compute separation |
| G1.1 | P0 | Close browser-bridge/hosted-chat policy research | S | Rejected candidates and restrictions documented; no prohibited tests |
| G1.2 | P0 | Discover ready-made agent orchestration platforms | M | At least 3 credible candidates or a documented smaller viable market |
| G1.3 | P0 | Compare inference and deployment options | M | Owner-controlled, rented, free-hosted, and hybrid options assessed for cost, terms, uptime, privacy, and resources |
| G1.4 | P0 | Validate leading platform's remote inference and agent handoff path | M | Supported private inference endpoint, two isolated roles, autonomous handoff, bounded turns, stop, and transcript demonstrated |
| G1.5 | P0 | Select deployment and adoption path | S | Evidence-based ADOPT / CONFIGURE / ADAPT / COMBINE / DEVELOP recommendation; no unapproved recurring cost |
| G2.1 | P0 | Specify bounded two-agent protocol | S | Message envelope, turn accounting, handoff, completion, timeout, and stop behavior defined |
| G2.2 | P0 | Finalize architecture around proven components | M | Architecture reflects tested platform/runtime and approved deployment mode |
| G3.1 | P0 | Configure MVP agents and inference | M | Agent A and Agent B operate with separate roles and persistent context |
| G3.2 | P0 | Configure coordinator limits, stop control, and transcript | M | Bounded run, visible status, stop, and transcript demonstrated |
| G3.3 | P1 | Add minimal recovery/persistence | M | State survives restart or limitation is explicitly accepted |
| G4.1 | P0 | End-to-end MVP validation | M | Acceptance criteria demonstrated from a lightweight client |
| G5.1 | P2 | Evaluate independent reviewer Agent C | M | Separate proposal and owner approval; no MVP scope creep |

## Execution rules

- Prefer ready-made solutions: ADOPT → CONFIGURE → ADAPT → COMBINE → DEVELOP.
- Do not write a custom orchestration platform before candidate discovery and a bounded smoke test.
- Each research activity must have a timebox and explicit exit criteria. Stop investigating a candidate when a critical requirement fails.
- Keep client, coordinator, and inference responsibilities separate even if two services ultimately share one host.
- No manual message transfer, no paid model-provider API, and no unattended ChatGPT web-output extraction absent explicit authorization.
- Infrastructure rental is distinct from model-provider API billing; do not incur or approve recurring hosting costs without owner authorization.
- Only the project owner approves material changes to scope, architecture baseline, or acceptance criteria.

## Current next task

G1.6 — compare deployment models that keep inference off the client: future owner-controlled host, rented compute, genuinely free hosted capacity, and hybrid. Verify remote inference compatibility for the leading orchestration candidate before choosing a bounded smoke test.

## Deployment constraint

No separate always-on owner-controlled server is currently available; one may become available later. Do not make its existence a prerequisite or force inference onto the client PC. No host/provider/cost is selected.
