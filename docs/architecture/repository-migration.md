# Repository migration ? 2026-11-09

The user approved the structural cleanup proposal before execution. This record supersedes the May alias-layout decision, while preserving original code, v1 bytes, evidence and user-owned files. Baseline HEAD: `4751a4977aecd7da34469f4287a8c605d85de573`.

## Scope and directory decisions

The [current layout](repository-layout.md) follows the PRD's SDK/host/protocol/application/test separation. P0 introduces no empty future SDK directories. Application configuration is separate from public headers; native tests use isolated fixtures. The compatibility implementation remains recognizable until later tasks introduce the portable API/core. One active dashboard is provisioned. Historical snapshots are excluded from builds and graph extraction.

The complete [machine-readable inventory](../../evidence/portable-sdk/migration/inventory.json) records all 394 baseline tracked files, original SHA-256 values, dispositions and individual destinations. It contains 129 moves, two exact-duplicate consolidations, 26 generated files removed from tracking and 237 retained files. Original document copies have separate hash receipts. This inventory deliberately omits personal file names and machine-local settings; their private protection inventory is outside the repository.

| Former location | Current location/treatment |
|---|---|
| vnv_final/agent core, lifecycle, FreeRTOS and STM32 HAL | sdk/compat/v1/ |
| agent public header | sdk/compat/v1/include/rtostwin.h |
| agent default configuration/template | sdk/compat/v1/config/default/ and config/ |
| agent tests/mocks/configurations | tests/legacy_c/; config/disabled and config/lifecycle |
| root agent/core/wire_format.h | protocol/v1/wire_format.h, byte-identical |
| docs/wire_format_spec.md | Original at docs/protocol/v1.md; former path forwards |
| vnv_final/bridge | host/bridge, including existing tests and demos |
| vnv_final/examples | examples/legacy; still illustrative, not full board projects |
| VNV Compose, Grafana and Prometheus | integrations/metrics |
| VNV dashboard JSON | Exact duplicate maps to the single provisioned dashboard |
| Root semantic conventions | archive/history/semantic-conventions/root |
| VNV semantic conventions | docs/protocol/rtos_metrics.md, still experimental |
| Root and VNV PRD sets | archive/requirements/root and archive/requirements/vnv |
| VNV quick start and agent README | Updated current guides; originals also preserved in archive/history/vnv |
| VNV hardware report | docs/reports/hardware_validation_2026-05-10.md, unchanged bytes |
| VNV completion record and distinct complete report | docs/reports/history/vnv, unchanged bytes |
| VNV complete-report PDF | Byte-identical root PDF retained; redundant copy consolidated |
| VNV README and .gitignore | archive/history/vnv |
| VNV nested workflow | archive/automation/vnv-ci.yml; root-only runnable workflow |
| ESP32 placeholder | archive/history/ports/esp32; no implemented support claim |
| Pictorials/image.png | docs/assets/image.png, unchanged bytes |
| Tracked rtos_twin_learning files | docs/learning, preserving internal hierarchy |
| Tracked roles, Content.md and log.md | archive/history; ownership/audit context unchanged |
| Unique local-validation programs, mock headers and note | archive/validation/local-validation |
| Local-validation .exe/.o/.pyc files | Untracked by explicit names; existing local bytes retained |
| tools/stm32 | Retained wrappers; source paths/current lifecycle object added; limitations explicit |
| Existing evidence and archive snapshots | Unchanged locations and bytes |
| Personal notes, resume, tmp, ignored environments/editor/local agent data | Untouched in requested workspace |

Some PRD pairs are exact duplicates or differ only in line endings; others are distinct. Both named historical requirement sets survive. The Markdown complete reports are distinct; both survive. Only the confirmed identical PDF and dashboard were consolidated. Archived reports keep former relative links as historical text; resolve them through the individual inventory rather than rewriting captured context.

## Preservation and verification

The v1 header and original wire specification are hash-checked. Golden byte strings were copied from the frozen specification into protocol/v1/fixtures/golden.json, independently of encoder output. Existing C and Python assertions remain. P0's freeze check compares original/current C tokens after excluding comments and includes, and requires unchanged bridge algorithms outside launcher/help path wiring.

Historical evidence, existing archive snapshots, requirement sets and distinct reports are byte-checked. The original snapshot, rather than a normalized Git worktree, is the byte authority. A destination guard caught 204 checkout-only newline differences before any move began; unchanged files and inventory hashes were reconciled with the original snapshot. There are 157 retained frozen text files whose original pure/mixed newline bytes differ from normalized HEAD blobs. Exact bytes require `-text` attributes and explicit, named index refreshes for those files. Their on-disk bytes stay unchanged. The [checkout byte policy](../../evidence/portable-sdk/migration/checkout-byte-policy.json) records both hashes and the exact paths. Clean baseline-derived temporary-index exports test both autocrlf modes; no commit is created. Learning sources are not compiled as product code. Active documentation links, C includes, Compose mounts, dashboard uniqueness and retired-path references are checked separately from deliberately historical text.

Before migration: run the old bridge suite and `python tools/run_legacy_tests.py --layout before`. After migration:

```text
python tools/run_legacy_tests.py
cmake --preset host-debug
cmake --build --preset host-debug
ctest --preset host-debug --no-tests=error
python -m pytest host/bridge/tests -q -p no:cacheprovider
python tools/check_repository.py --migration-freeze
docker compose -f integrations/metrics/compose.yml config --quiet
graphify update .
git diff --check
```

The Docker command is conditional on tool availability; its absence is recorded as an optional pending check. Arm builds and hardware measurements are separate later gates. See the [actual progress/results](../reports/portable-sdk-progress.md).

## Execution and rollback

Preparation checkout: `D:/digital_twin-cleanup`, local branch `cleanup/portable-sdk-layout`. Requested destination: `D:/digital_twin`. Original tracked/untracked files, local instructions, ignored notes and graph artifacts were copied with hashes to `D:/rtostwin-backups/2026-11-09-p0`. Environment/cache directories remain untouched. The backup includes the pre-existing .gitignore changes and index/working-tree patches.

Apply only manifest-listed moves/deduplications, explicit generated-file untracking and reviewed destination files. Recheck original hashes before application; abort on concurrent edits or destination collisions. No recursive move of mixed user directories, blanket staging, reset, clean, stash or Git merge is used. Index changes are scoped to 26 generated-file untracking operations, .gitattributes and the 157 named immutable-byte preservation entries; implementation changes remain uncommitted. Local ignored virtual environments and notes can leave old directory names present on disk even though those directories contain no versioned product implementation.

Rollback uses the external original file snapshot and manifest. Restore only named affected files, check for subsequent edits, and keep conflicting newer files instead of overwriting them. The original index patch and baseline commit allow the 26 generated entries, 157 frozen-byte entries and new attributes entry to be restored individually if rollback is requested. Keep the backup and isolated checkout while changes are uncommitted. No commits, pushes or publication are part of this cleanup.

## Completion gate

Every baseline file must have a disposition; one active compatibility implementation/header/dashboard must remain; before/after eight C suites and bridge tests must pass; CTest must execute all eight suites; historical hashes and protected user files must match; active paths/links/configuration must resolve; generated outputs must be untracked; Graphify must be refreshed with active paths checked; and independent review must be resolved. Runtime behavior and wire bytes remain unchanged. The [progress record](../reports/portable-sdk-progress.md) records the gate outcome before any A1-A8 work starts.
