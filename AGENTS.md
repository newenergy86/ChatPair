# AGENTS.md — ChatPair

## Purpose

Project-specific operating instructions for ChatPair. This file supplements, and does not replace, the canonical Engineering Workflow standard or its Skill Pack.

## Required sources

Before substantive work, read the current versions of:

1. https://github.com/newenergy86/Engineering-Workflow
2. https://github.com/newenergy86/Engineering-Workflow-Skill

Use their current `VERSION`, `WORKFLOW.md`, `README.md`, `AGENTS.md`, and relevant governance, core, procedure, and integration documents. Also inspect this repository's authoritative project records.

If a required private source is unavailable, state that explicitly and request a supplied snapshot. Never claim to have read inaccessible material.

## Project-specific priorities

1. Preserve the project's primary goal: autonomous agent-to-agent collaboration without manual message transfer and without paid model-provider APIs.
2. Research ready-made local/self-hosted agent platforms and model runtimes before designing or implementing custom functionality.
3. Prefer the shortest viable path to a working, verifiable MVP.
4. Avoid speculative features, premature abstractions, and unnecessary custom interfaces.
5. The initial MVP is two autonomous agents with separate role instructions and contexts. Keep the design extensible to more agents, including an optional independent reviewer, but do not implement that extension prematurely.
6. Initial user environment is Windows 10. Avoid OS-specific assumptions where practical; identify portability constraints based on evidence.
7. Do not assume a particular candidate repository is suitable based on its README alone. Inspect license, maintenance, dependencies, security model, current compatibility, and an actual minimal run.
8. Do not use paid model-provider APIs. Local inference runtimes and localhost model endpoints are permissible.
9. Never collect, print, transmit, or store browser passwords, cookies, session tokens, or other authentication secrets. Do not bypass CAPTCHAs, platform restrictions, or access controls.
10. Do not automate extraction of ChatGPT web Output absent explicit authorization. Evaluate local/self-hosted inference and orchestration instead. Validate model/runtime performance on the actual Windows 10 target hardware; do not assume CUDA support.

## Approval boundary

The project owner controls objectives, scope, approved architecture, provider/account choices, and material changes. Agents may research and recommend. They must not treat agreement between agents as proof of correctness or as owner approval.

Routine reversible work inside the approved baseline may proceed. Ask before changing scope, selecting a materially different architecture, using a paid provider API, or taking actions with external effects.

## Efficient execution

- Begin from current repository state; preserve all existing work.
- Break work into bounded tasks with expected result and acceptance criteria.
- For each research or debugging task, set a proportional time/effort limit and a stop/change-direction condition.
- If a ready-made candidate fails a bounded validation, record why and move to the next candidate instead of endlessly patching it.
- Reuse verified results; do not repeat completed research without a reason.
- Keep documentation proportionate to project risk and useful for handoff.

## Verification and closeout

Never claim tests, builds, compatibility, security review, or runtime behavior unless actually checked. Before reporting repository edits, inspect the complete diff and validate links and consistency where possible.

At session closeout, report:
- files changed;
- checks actually performed and their results;
- checks not performed;
- decisions made and those awaiting owner approval;
- blockers and one concrete next task.

Do not create commits, push, rewrite history, or discard work unless authorized by the owner.