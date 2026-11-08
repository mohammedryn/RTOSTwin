# RTOSTwin portable SDK — next-chat execution handoff

> **P0 cleanup execution update (2026-11-09):** the user approved physical migration; the P0 software/evidence gate has passed in D:/digital_twin. Existing code is now under `sdk/compat/v1/` and `host/bridge/`. Follow the [migration record](architecture/repository-migration.md) and [progress ledger](reports/portable-sdk-progress.md) for its final gate. Former paths below describe the pre-migration baseline; A1-A8 remain subsequent work.

Created 2026-11-08; document verification completed 2026-11-09.

## Documents to read

1. [Product requirements document](superpowers/specs/2026-11-08-portable-sdk-prd-design.md)
2. [Task-level implementation plan](superpowers/plans/2026-11-08-portable-sdk-implementation.md)
3. [Current architecture and evidence review](reports/Architecture_Context_2026-11-06.md)
4. [Conversation requirements record](design/RTOSTwin_Portable_SDK_Requirements.md)
5. Root [AGENTS.md](../AGENTS.md) and applicable instructions at execution time.

The new PRD governs the redesign. Earlier PRDs and the May 12 no-rename/alias
proposal are historical context, not instructions to preserve the current
`vnv_final/` layout forever. The implementation plan supplies task order and gates.
If they conflict, resolve against the PRD and record the correction.

## User's requested outcome

**First clean and structurally migrate the repository. Then implement all eight
SDK additions.** The user explicitly wants a vendor-independent Cortex-M SDK,
command-line configuration/cross-compilation, very low measured CPU and memory
cost, and generated hardware definitions/bindings for selected peripherals.

| Order | Deliverable |
|---|---|
| P0 | Repository inventory, migration, canonical layout and working baseline automation |
| A1 | Correct accounting, DMA ownership, packet/state recovery and audits |
| A2 | Portable C SDK, RTOS/clock/locking interfaces and reproducible firmware examples |
| A3 | CLI target builds, source/archive integration, manifests and resource reporting |
| A4 | Bounded application/task/ISR/resource recording and versioned host reconstruction |
| A5 | Compile-time resource profiles, optional static worker and configurable health sampling |
| A6 | UART, RTT, complete SPI peer path and application-uplink adapters |
| A7 | Triggered history, retained failure evidence, matched-ELF reports and diagnostic cases |
| A8 | Peripheral selection, validation and generated application/owned-resource bindings |
| Release | Two-vendor hardware proof, resource targets, clean-package integration and complete gate ledger |

## Important execution context

- This authoring chat changed documentation only. It did not clean/move runtime
  code, install dependencies, implement the SDK or commit files.
- Baseline HEAD during authoring was `4751a49` on `main`. Recheck it; the user may
  have changed the workspace since this handoff was written.
- The new PRD, plan, handoff, requirements record and architecture review may be
  **untracked**. Read/carry the actual files before starting an isolated worktree;
  a worktree made from HEAD alone may omit the entire handoff.
- Pre-existing `.gitignore` edits, `.vscode`, personal resume/study files, older
  untracked plans and `tmp/` were present. Preserve them; do not blanket-stage,
  stash, delete or reset unrelated work to obtain a clean status.
- The existing bridge suite passed 15 tests during authoring on 2026-11-08.
  This does not replace the new execution baseline or prove MCU correctness.
- Host Python 3.11 and MinGW GCC were detected. CMake, Ninja and Arm GCC were not
  found by the planning-time tool check. Provision/document them during execution.
- The external baseline CubeIDE firmware project, second board, RTT-capable
  probe and SPI peer equipment are not established as available. Do independent
  software work, state missing dependencies precisely and leave hardware gates
  open. Never replace a hardware gate with an unlabelled mock result.
- Read the Graphify report before architecture searches and prefer the graph
  tools for module relationships. The old graph includes stale/archive/mock
  references; confirm important dependencies against active source. Refresh it
  after code migrations/changes.

## Non-negotiable preferences

- Do not invoke, initialize, awaken or use Ponytail unless the user explicitly
  activates it. Discussing this restriction is not activation.
- Never add Co-Authored-By trailers or assistant credit in commits.
- No CubeIDE/CCS IDE requirement for normal SDK builds. Device-specific ports
  remain necessary; selecting a CPU alone does not identify peripheral hardware.
- No mandatory SDK heap allocation or additional RTOS task.
- No Grafana/custom-dashboard project expansion. Existing metrics assets remain
  an optional compatibility integration.
- No OTA/cloud/debug-probe expansion or universal untested hardware claims.
- No push, publication, hardware purchase or other external action without the
  appropriate user instruction. Task-scoped local implementation is the intended
  work when the user invokes execution.

## Starting prompt for the next chat

Copy this into a new chat with `D:/digital_twin` open:

```text
Read docs/PORTABLE_SDK_HANDOFF.md and its linked PRD and implementation plan.
Execute the plan, starting with Phase 0 repository cleaning and migration.
After its exit gate passes, implement additions A1–A8 in the documented task
order. Preserve my existing work and historical evidence. Record each task's
verification and remaining hardware gates so another chat can resume.
Keep Ponytail inactive. Do not add assistant credits to commits. Do not push
or publish. Do not claim hardware/performance results without actual evidence.
```

Use the applicable execution skill. Follow the task checklists and maintain
`docs/reports/portable-sdk-progress.md`; the plan creates that record in P0-1.
Public contract changes or failed numerical targets need an evidence-backed
decision, not silent scope/budget changes. All feature tasks remain unexecuted
at this handoff.
