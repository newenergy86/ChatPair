# ChatPair — Roadmap

**Status:** Initial plan; effort estimates are relative and will be revised from evidence.

| ID | Priority | Task | Effort | Exit criteria |
|---|---|---|---|---|
| G0.1 | P0 | Initiate project and establish requirements | S | Project records committed; scope and MVP acceptance criteria defined |
| G1.1 | P0 | Inspect ready-made bridge candidates | M | At least two realistic candidates compared on source, license, maintenance, security, and capability |
| G1.2 | P0 | Run the best candidate's minimal smoke test on Windows 10 | M | Demonstrated ability to control two authenticated chat sessions, or documented failure with next candidate selected |
| G1.3 | P0 | Select adoption path | S | ADOPT / CONFIGURE / ADAPT / COMBINE / DEVELOP recommendation with evidence; owner approval if baseline changes |
| G2.1 | P0 | Specify two-agent handoff protocol and stop conditions | S | Message envelope, turn accounting, completion/timeout/error behavior defined |
| G2.2 | P0 | Finalize architecture and security boundaries | M | Architecture reflects proven candidate capabilities; unresolved constraints recorded |
| G3.1 | P0 | Implement/configure minimum two-chat coordinator | M-L | CP-AC-01 through CP-AC-04 demonstrated |
| G3.2 | P0 | Add run limits, stop control, and transcript | M | CP-AC-05 through CP-AC-08 demonstrated |
| G3.3 | P1 | Add minimal recovery/persistence | M | CP-AC-09 demonstrated or limitations documented and accepted |
| G4.1 | P0 | End-to-end MVP validation | M | Acceptance evidence for CP-AC-01 through CP-AC-11 |
| G5.1 | P2 | Evaluate third independent reviewer | M | Separate proposal and approval; no MVP scope creep |

## Execution rules

- Complete G0 before implementation.
- Prefer reuse and bounded candidate trials over speculative custom work.
- Research tasks must have an explicit timebox agreed in the task plan. Default initial cap for one candidate's first-pass source review: 45 minutes; default smoke-test cap: 90 minutes. These are working limits, not guarantees.
- If a candidate fails a critical criterion, document the failure and move to the next candidate; do not spend days patching an unproven dependency.
- Re-estimate when evidence materially changes effort.
- Only project owner can approve material changes to scope or baseline.

## Current next task

G1.1 — inspect candidate repositories and verify that prior candidate descriptions match their actual source code and current maintenance/security posture.

## G1 revised path after policy gate

| ID | Priority | Task | Effort | Exit criteria |
|---|---|---|---|---|
| G1.4 | P0 | Identify first-party supported or explicitly authorized chat orchestration capabilities | M | At least one concrete permitted path documented, or conclude none is available without model API |
| G1.5 | P1 | Evaluate self-hosted/local chat UI as a possible scope alternative | M | Cost, model quality, hardware, orchestration, and user impact documented; owner approval before changing objective |

Do not run third-party browser extraction tests against consumer chat services unless provider-specific permission has been established.