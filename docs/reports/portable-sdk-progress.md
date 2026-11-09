# Portable SDK progress

> SDK execution was authorized after P0 approval on 2026-11-09. Work proceeds on `feat/portable-sdk` in focused local commits; see [commit_legder.md](../../commit_legder.md). The P0 sections below record the gate state before that authorization.

Updated 2026-11-09. P0 cleanup passed before SDK work began. Focused local implementation commits now exist on `feat/portable-sdk`; nothing has been pushed or published.

| Task | Current status | Verification |
|---|---|---|
| P0-1/P0-2/P0-3 | Complete | Inventory, physical migration, preservation and baseline automation passed; historical details below |
| A1-1 MCU correctness | Software gate passed | 11/11 legacy suites; physical DMA/CPU validation remains open |
| A1-2 host recovery | Software gate passed after review correction | 79 bridge tests, frozen raw replay and production reconnect/fragmentation coverage |
| A1-3 audit attribution | Software gate passed after two review rounds | 26 resource tests including real Arm link/objdump; modern source coverage explicit; runtime interposition unmeasured |
| A2-1 API/lifecycle | Software gate passed | Configuration/ownership tests and C++ link smoke; separate modern target |
| A2-2 clock/ports | Software gate passed | Saved PRIMASK nesting, wrap/guard/epoch tests; M0+/M4 actual compiler probes |
| A2-3 kernel/reference builds | Initial compile/link gate passed | Actual FreeRTOS11.1.0; F401 and MSPM0 ELF/BIN/map; event production/A6 physical backends and hardware gates remain pending |
| A3-1 packaging | Local software gate passed | Seven core archives installed and external consumers linked; ABI/configuration rejection and deterministic archive checks passed |
| A3-2 CLI foundation | Local software gate passed after review corrections | Offline install, validate/doctor/build/inspect; actual repeat builds agree; output/input protection and Arm object attributes checked |
| A4-1 recorder | Local software gate passed | Fixed-slot task/ISR recording, overflow, queue model and 18 IRQ boundary cases; three real ASan/UBSan suites passed |
| A4-2 v2 protocol/recovery | Local codec/replay gate passed after review corrections | Frozen seven-type schemas/goldens, actual C-to-Python replay at frame54/128, epoch/context loss, atomic host recovery; service-budget configuration and hardware gates remain later work |
| A4-3 kernel events | Next | Task/ISR/resource hooks, stable object registry and supported reconstruction remain open |
| A5-A8 | Pending | Profiles/worker/health, complete transports, flight/panic/reporting and generation remain open |


A1-1 now limits new delta emitters to 15 tasks, preserves accepted DMA bytes, commits encoder history and wire sequence only after acceptance, handles task generation reuse, and derives CPU from valid runtime intervals. Invalid/startup/reset observations are suppressed. See [implementation contracts](../protocol/v1-implementation.md) and [commit ledger](../../commit_legder.md). Host mocks do not prove physical DMA, clock accuracy or CPU overhead.

Current full software runs: CTest 27/27 and Python 241 passed, one directory-symlink test skipped for Windows privilege, with the external Arm fixture enabled. A separate metadata-boundary test covers symlink rejection. Ubuntu 22.04 WSL GCC 11.4 ran seven recorder/epoch/builder/protocol suites with AddressSanitizer and UndefinedBehaviorSanitizer successfully. Seven Cortex-M archive/install/consumer links pass after the v2 changes. [Initial reference image hashes/build IDs](../../evidence/portable-sdk/builds/2026-11-09-a2-initial.json) record compile-only provenance and whole-image sizes; these include kernel/application/stacks and are not incremental SDK cost. [CLI repeat-build evidence](../../evidence/portable-sdk/builds/2026-11-09-a3-cli.json) records identical fresh plain/spaced package identities. [Protocol software evidence](../../evidence/portable-sdk/builds/2026-11-09-a4-protocol.json) records the declared UART service model and recovery results. Modern allocation-source audit covers 14 named core/recording/protocol/port files with zero call-like allocation findings; linked/runtime evidence and future modules must be evaluated separately. Hardware captures, physical time accuracy, DMA, retention and numerical budgets remain open.

The current internal producer drains application events into owned frames with periodic metadata, but the public bounded polling/worker implementation is still pending. Kernel object maps are empty until A4-3. The CLI currently supplies package commands; hardware generation and the proposed source advisor are later work. [Runtime integration clarifications](../design/runtime-integration-clarifications.md) preserve the user's requirements from questions during the run.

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
