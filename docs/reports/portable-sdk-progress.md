# Portable SDK progress

> SDK execution was authorized after P0 approval on 2026-11-09. Work proceeds on `feat/portable-sdk` in focused local commits; see [commit_legder.md](../../commit_legder.md). The P0 sections below record the gate state before that authorization.

Updated 2026-11-09. P0 cleanup passed before SDK work began. Focused local implementation commits now exist on `feat/portable-sdk`; nothing has been pushed or published.

| Task | Current status | Verification |
|---|---|---|
| P0-1/P0-2/P0-3 | Complete | Inventory, physical migration, preservation and baseline automation passed; historical details below |
| A1-1 MCU correctness | Software gate passed | 11/11 native runner and CTest suites; 16 Python tests; frozen v1 fixtures and repository checks pass |
| A1-2 host recovery | In progress in isolated task worktree | Bounded parsing, atomic validation, interval semantics and reconnect tests under review |
| A1-3 audit attribution | Next | No new linked resource or hardware measurement claimed |
| A2-A8 | Implementation follows A1 software gates | Hardware-dependent acceptance stays separately pending |

A1-1 now limits new delta emitters to 15 tasks, preserves accepted DMA bytes, commits encoder history and wire sequence only after acceptance, handles task generation reuse, and derives CPU from valid runtime intervals. Invalid/startup/reset observations are suppressed. See [implementation contracts](../protocol/v1-implementation.md) and [commit ledger](../../commit_legder.md). Host mocks do not prove physical DMA, clock accuracy or CPU overhead.

## Historical P0 gate record

The following sections describe the state at P0 approval, before subsequent commits and behavior fixes.

## Fresh destination results

Commands ran from D:/digital_twin after replay:

- `python tools/run_legacy_tests.py --output-dir build/p0-verification/native`: 8/8 existing C suites passed with C99, strict warnings and assertions enabled.
- `cmake --preset host-debug`, `cmake --build --preset host-debug`, `ctest --preset host-debug --no-tests=error`: all eight tests passed. An empty CTest selection was separately confirmed to return nonzero.
- `python -m pytest -q -p no:cacheprovider`: 15 passed in 2.11 s. Explicit default discovery excludes archived/learning/local trees; the same existing bridge suite passed before and after relocation.
- `python tools/check_repository.py --migration-freeze --graph`: 394 original paths covered; 262 immutable files match original snapshot hashes; 37 active C/header token streams preserve behavior outside includes/comments; bridge algorithms and active links/includes/configuration pass.
- `graphify update .`: 305 nodes, 370 edges, 51 communities across 59 current source paths. Stale/excluded pre-migration nodes were removed before AST refresh; original graph artifacts are in the rollback snapshot.
- STM32 source-allocation scan passed against current lifecycle/source paths. This is supplemental source evidence, not a linked allocation/footprint or hardware proof.
- `git diff --check`: passed for the unstaged migration changes. Captured historical whitespace/newlines remain byte-preserved.

The independent [review and fix record](repository-cleanup-review-2026-11-09.md), [environment](../../evidence/portable-sdk/migration/environment.json), [original C baseline](../../evidence/portable-sdk/migration/baseline-c-results.json), [final native results](../../evidence/portable-sdk/migration/final-c-results.json), [clean-export proof](../../evidence/portable-sdk/migration/checkout-verification.json) and [user-preservation receipt](../../evidence/portable-sdk/migration/user-preservation.json) provide detail.

## Preservation and Git state

The byte authority is the original workspace snapshot, not Git's normalized worktree output. Before any move, a destination guard caught 204 newline-representation differences. Unchanged destinations and all original hashes were reconciled with that snapshot. The original workspace's eight C suites and 15 bridge tests were rerun before successful replay.

For 157 retained immutable text files, mixed/pure original newline bytes differed from normalized HEAD blobs. Exact preservation required -text attributes and explicit named raw-byte index updates. Clean baseline-derived temporary-index exports first reproduced 157 mismatches without those entries, then matched all 262 immutable files with autocrlf both false and true after the fix. The corrected clean export also passed CTest 8/8 and pytest 15/15. This simulates checkout settings on Windows; it is not an actual Linux runner result.

All work remains uncommitted at the original HEAD. The 184 scoped staged entries are 26 generated-file removals from tracking, 157 historical-byte preservation entries and .gitattributes. Implementation moves/edits remain available for review; no blanket staging or personal-file staging occurred. Pre-existing origin_roadmap/ and roles/ ignore additions survive; archive-specific exceptions keep moved role history visible.

Preservation verification matched hashes for 66 nontracked files, including 23 untracked files; the remaining three handoff/plan documents intentionally gained current-status notices. All 7,930 original environment/cache file paths and sizes remain, and 26 untracked generated binaries/objects/caches remain on disk. Personal names are recorded only in the private protection inventory. Old local-only environment/cache and ignored-note directories remain intentionally.

Original snapshot: D:/rtostwin-backups/2026-11-09-p0. Prepared review checkout: D:/digital_twin-cleanup. These are retained while changes are uncommitted. See the [migration and rollback map](../architecture/repository-migration.md).

## Explicit pending checks and next task

Docker Compose is unavailable locally. Static mounts/dashboard JSON checks pass; `docker compose -f integrations/metrics/compose.yml config --quiet` remains an optional pending execution check and is configured in CI. Remote Windows/Linux CI has not run because nothing was pushed. Arm GCC, a complete external board project and new hardware validation are not established. None is represented as a passing mock.

The cleanup gate permits subsequent A1 work. Existing CPU, DMA, capacity, parser/recovery and measurement limitations remain documented in the [compatibility boundary](../architecture/compatibility-baseline.md). No new SDK API, recorder, transport, generator, numerical performance or hardware support claim is made by P0.
