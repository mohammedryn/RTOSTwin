# RTOSTwin Portable SDK Implementation Plan

> **P0 cleanup execution update (2026-11-09):** the user approved physical migration; the P0 software/evidence gate has passed in D:/digital_twin. Existing code is now under `sdk/compat/v1/` and `host/bridge/`. Follow the [migration record](../../architecture/repository-migration.md) and [progress ledger](../../reports/portable-sdk-progress.md) for its final gate. Former paths below describe the pre-migration baseline; A1-A8 remain subsequent work.

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Clean and migrate the repository first, then implement all eight portable SDK additions with reproducible software and hardware evidence.

**Architecture:** A C99 singleton recorder uses fixed storage, short single-core synchronization and explicit clock/transport ports. FreeRTOS and vendor drivers are adapters. A host-only CLI validates TOML, generates selected bindings, builds/packages the SDK and decodes runtime/failure evidence.

**Tech Stack:** C99, CMake >= 3.24, Ninja, reference GNU Arm 13.3.Rel1, reference FreeRTOS v11.1.0, Python >= 3.11, pytest, native C tests and supported hardware tools.

**Spec:** [Portable SDK PRD](../specs/2026-11-08-portable-sdk-prd-design.md). Read it and [the execution handoff](../../PORTABLE_SDK_HANDOFF.md) before modifying files.

**Last document verification:** 2026-11-09.

## Global Constraints

- Product execution starts with Phase 0; additions A1–A8 follow its passing gate.
- Do not invoke Ponytail unless the user explicitly activates it.
- Never add Co-Authored-By trailers or credit an assistant in commits.
- Preserve pre-existing user changes and untracked personal files; do not use destructive reset, clean or blanket staging.
- Preserve historical evidence bytes and distinguish old measurements from new results.
- The MCU core uses C99, fixed-width wire values and no required dynamic allocation.
- The SDK requires no extra RTOS task; optional workers use caller-provided static storage.
- No formatting, allocation, peripheral waiting or full-task enumeration in recording hooks.
- Configuration parsing, hardware catalogs and generation execute on the host only.
- The first portable implementation is single-core; do not claim SMP, NMI or arbitrary fault-context recording support.
- Preserve protocol v1 bytes; new event/session semantics use an explicitly versioned protocol.
- Normal builds require no IDE, network access or unpinned automatic downloads after dependencies are provisioned.
- Report measured maxima as measured maxima, not a proven WCET bound.
- Run graphify update . after code migrations or changes; graph output is navigation evidence, not source authority.

## Review Focus

1. A dirty/untracked workspace survives structural migration; a new worktree must contain the actual handoff documents (P0-1/P0-2).
2. A DMA span remains immutable through BUSY, synchronous completion, asynchronous error and cancellation (A1-1/A6-1).
3. A late-joining/reconnected host recovers complete metadata within the declared bound without plausible stale state (A4-2/A7-3).
4. A disabled build removes instrumentation without evaluating macro arguments; a small profile includes all buffer/stack costs (A5-1/R-1).
5. An unknown/misconfigured target or regeneration into a populated directory cannot silently generate working-looking hardware or overwrite user files (A8-1/A8-2).

## Execution conventions

- This is a future execution plan. Checked-in commands/targets named below are
  introduced by their owning task; they are not claimed to exist today.
- Run tasks in order. A task is accepted only with its test/evidence result in
  `docs/reports/portable-sdk-progress.md`. Record incomplete hardware gates while
  continuing independent software tasks; do not mark the product complete.
- Each implementation task follows red -> minimal change -> green. Do not add
  behavior-mirroring tests for document moves; the migration uses real baseline,
  path, evidence and command checks.
- At each task boundary, run `graphify update .` after code changes, inspect the
  diff and stage only named task files if committing is authorized. Use a focused
  commit without assistant credit; do not push/publish automatically.
- The task-level file lists are contracts; add incidental build wiring beside
  the owning component and record it. Do not create duplicate implementation roots.
- Host preset commands after P0-3 are `cmake --preset host-debug`,
  `cmake --build --preset host-debug`, and `ctest --preset host-debug --no-tests=error`.
  The preset owns `build/host-debug` and supports the documented host compiler.
  Add `--no-tests=error` to targeted CTest invocations below as well. Register new
  portable unit tests with `rtostwin_` names and confirm the owning new executable
  ran; a matching legacy test alone cannot satisfy a new feature gate.
- Cross presets after A3-1 are `arm-cm0`, `arm-cm0plus`, `arm-cm3`, `arm-cm4`,
  `arm-cm7`, `arm-cm23`, `arm-cm33`. Board firmware presets are separate.
- A test invocation with no matching tests, a skipped hardware run or a compiler
  invocation that never links the intended target is not a passing gate.

## Dependency order and deliverable map

```text
P0-1 -> P0-2 -> P0-3 -> A1-1 -> A1-2 -> A1-3
 -> A2-1 -> A2-2 -> A2-3 -> A3-1 -> A3-2
 -> A4-1 -> A4-2 -> A4-3 -> A5-1 -> A5-2
 -> A6-1 -> A6-2 -> A6-3 -> A7-1 -> A7-2 -> A7-3
 -> A8-1 -> A8-2 -> A8-3 -> R-1 -> R-2
```

The eight IDs are workstreams, not eight giant commits. A3 bootstraps build and
configuration handling; A8 completes interactive peripheral selection/generation.
A2 establishes interfaces; A4 supplies recording behavior behind those interfaces.

## Phase 0 — required repository cleaning

### Task P0-1: inventory, baseline and safe execution checkout

**Files:** create `docs/architecture/repository-migration.md`,
`docs/reports/portable-sdk-progress.md`, `tools/run_legacy_tests.py` and baseline
records under `evidence/portable-sdk/migration/`.

**Interfaces:** consumes current `vnv_final/` and root v1 header; produces a
complete old/new inventory, evidence SHA-256 list and an exact native compile/run
manifest for the eight existing C suites. No runtime interfaces change.

- [x] Record `git status --short`, HEAD, branch and tracked/untracked paths. Identify
  user-owned files and check worktree instructions before choosing an isolated
  checkout; carry these untracked specification files explicitly if necessary.
- [x] Run `python -m pytest vnv_final/bridge/tests -q -p no:cacheprovider` and compile/run
  CRC, framer, encoder, profiler, measurement, snapshot, disabled and lifecycle C
  suites with `-std=c99 -Wall -Wextra -Werror`. Record each source/include/config
  list in `run_legacy_tests.py`; do not link real HAL code into mock host tests.
- [x] Hash historical evidence and inventory all VNV children, duplicate PRDs,
  workflows, tracked binaries/caches, external firmware dependencies and tool
  versions. Note that local CMake/Ninja/Arm GCC were not detected during planning.
- [x] Write the PRD section 6 migration map with a disposition for every relevant
  subtree; preserve personal/editor/local agent files and unique history.
- [x] Verify the test runner reproduces the baseline; record failing/unavailable
  checks faithfully. Review/commit only the inventory/tooling if authorized.

### Task P0-2: physically migrate active code and classified assets

**Files:** move paths exactly per PRD 6.2; modify includes/import fixtures,
`README.md`, `AGENTS.md`, `.gitignore`, `.graphifyignore`,
`docs/repository_layout.md`, `docs/quick_start.md`, `docs/guides/` and the runner.

**Interfaces:** produces `sdk/compat/v1/`, `protocol/v1/wire_format.h`,
`tests/legacy_c/`, `host/bridge/`, `examples/legacy/`, `integrations/metrics/` and
the migration map; one canonical existing implementation remains.

- [x] Move bounded groups using Git-aware/native same-shell operations after
  checking resolved source/destination paths. Never recursively move `.git`,
  worktrees or a directory containing unrelated user changes.
- [x] Update the runner source manifest, relative includes/import setup and
  optional Compose paths. Preserve v1 source semantics and serialized bytes.
- [x] Compare duplicate documents before archiving them; retain distinct reports.
  Replace the old wire spec with a pointer after preserving its original content
  at `docs/protocol/v1.md`. Classify tracked build outputs before untracking them.
- [x] Run `python tools/run_legacy_tests.py` and
  `python -m pytest host/bridge/tests -q -p no:cacheprovider`; expect the same eight
  C suite outcomes and existing Python suite outcomes as P0-1. Compare evidence
  hashes; expect zero changes. Verify every VNV child has a disposition.
- [x] Update navigation and graph; record moved commands and intentionally
  historical links. Review the migration diff independently from feature fixes.

### Task P0-3: establish clean baseline build/test automation

**Files:** create root `CMakeLists.txt`, `CMakePresets.json`,
`cmake/LegacyTests.cmake`, `tools/check_repository.py`; modify root CI and audits;
archive the nested workflow; create `docs/guides/dependencies.md`.

**Interfaces:** produces host preset and CTest names `legacy_crc`, `legacy_framer`,
`legacy_encoder`, `legacy_profiler`, `legacy_measurement`, `legacy_snapshot`,
`legacy_disabled`, `legacy_lifecycle`; runner and CMake use the same source list.

- [x] Provision documented CMake/Ninja if absent, using approved environment
  mechanisms; record versions. Do not install an SDK/IDE merely to run host tests.
- [x] Configure the relocated native suites in CMake and establish explicit
  directory/source rules. `check_repository.py` verifies migration coverage,
  canonical header and active references without treating archived text as code.
- [x] Correct root workflow paths and run actual C/bridge tests. Validate the
  optional metrics Compose configuration if Docker is available; retain an
  explicit pending check otherwise. Do not add Grafana to default SDK tests.
- [x] Run the host configure/build/CTest commands, relocated pytest and
  `python tools/check_repository.py`; expect all registered tests pass and zero
  broken active references/unclassified former runtime files. Compare hashes.
- [x] Refresh graph, record P0 exit-gate evidence and review the structural-only
  changes. **Do not proceed to A1 until the P0 software/evidence gate passes.**

## Addition A1 — trustworthy baseline

### Task A1-1: repair v1 MCU accounting, capacity and transfer ownership

**Files:** modify `sdk/compat/v1/{rtostwin.c,core/snapshot.c,core/encoder.c,core/transport.c,freertos/hooks.c,hal/stm32/uart_dma.c}`;
add tests under `tests/legacy_c/`; update `docs/protocol/v1.md` capacity notes.

**Interfaces:** preserve the v1 public API/bytes; transport acceptance/completion
becomes explicit internally. Counters describe elapsed/runtime time, not idle
hook iterations. No new portable API is introduced in this task.

- [ ] Add regression tests: `cpu_known_load_interval`, `runtime_wrap_and_task_reuse`,
  `v1_rejects_16_delta_tasks`, `dma_bytes_immutable_until_completion`,
  `busy_does_not_commit_baseline` and `unchanged_sample_does_not_consume_wire_seq`.
  Assert known 25%/75% runtime intervals, explicit 16-task rejection and unchanged
  in-flight bytes even when another telemetry cycle executes.
- [ ] Run those tests and confirm they expose the current behavior.
- [ ] Implement runtime/elapsed accounting with correct wrap/identity semantics,
  15-task v1 configuration limit, candidate/committed encoder state and immutable
  accepted-transfer storage. Distinguish acceptance from successful host delivery.
- [ ] Run all legacy C tests; expect original golden bytes and regressions pass.
  Record that mocks do not close the physical DMA/CPU verification requirement.
- [ ] Refresh graph and record the focused change; retain historical reports and
  add a current caveat instead of rewriting old measured data.

### Task A1-2: repair bounded host decoding and recovery

**Files:** modify `host/bridge/{decoder.py,state_manager.py,main.py,device_registry.py,prometheus_exporter.py,otlp_exporter.py}` and their tests.

**Interfaces:** preserve accepted legacy inputs; malformed data causes zero
partial state updates. Sequence loss, reconnect and task disappearance invalidate
or retire derived state and exported current labels explicitly.

- [ ] Add `test_oversize_rejected_before_buffer_growth`,
  `test_delta_invalid_tag_is_atomic`, `test_duplicate_delta_field_rejected`,
  `test_historical_16_task_keyframe_accepted`,
  `test_gap_waits_for_keyframe`, `test_reconnect_resets_state`,
  `test_task_removal_retires_labels` and `test_interval_share_wrap_and_turnover`.
  Assert stale values are not emitted as current after loss.
- [ ] Run relocated pytest; confirm the new regressions fail for the intended cause.
- [ ] Implement maximum lengths, complete payload validation before apply,
  resynchronization and coherent loss/identity/interval semantics.
- [ ] Run all bridge tests and fixed raw replay fixtures; expect no partial
  mutation, bounded buffers and recovery at the next valid keyframe.
- [ ] Update graph and protocol/recovery notes; record results and changed metric
  meanings without attributing original Python/dashboard authorship to the user.

### Task A1-3: correct measurement and audit attribution

**Files:** create `tools/measure_resources.py`, `tools/audit_allocations.py`,
`tests/cli/test_resource_tools.py`; update STM32 compatibility wrappers and
`docs/guides/measurement.md`.

**Interfaces:** `measure_resources(elf_path, baseline_elf_path) -> ResourceReport`
reports linked flash, static/retained RAM and separately supplied stack/RTOS costs;
`audit_allocations(source_paths, elf_path) -> AuditResult` distinguishes source,
undefined-symbol and runtime-interposition evidence.

- [ ] Add fixtures asserting that renamed lifecycle objects and `.noinit` are
  counted, duplicate map rows are not double-counted and missing ELF/baseline
  produces an error rather than a zero-cost result.
- [ ] Run `python -m pytest tests/cli/test_resource_tools.py -q`; confirm red.
- [ ] Implement explicit source/object coverage and ELF/map accounting; replace
  stale `telemetry_agent.o`/`main.c` assumptions and document shared-driver deltas.
- [ ] Run the tool tests and legacy audit examples; expect exact fixture totals
  and explicit unmeasured stack fields. Do not inherit the old 2,543-byte claim.
- [ ] Record tooling provenance and review; no new hardware result is implied.

## Addition A2 — portable SDK

### Task A2-1: define the portable API, configuration ABI and lifecycle

**Files:** create `sdk/include/rtostwin/{rtostwin.h,types.h,config.h,port.h}`,
`sdk/src/core/{lifecycle.c,stats.c,config.c}`, `tests/unit/test_lifecycle.c`,
`tests/unit/fakes/fake_port.c` and portable CMake targets.

**Interfaces:** implement PRD 7.1 status/API names. Define config fields
`abi_version`, `struct_size`, `config_fingerprint`, `enabled_categories`; use
compiled capacities/defaults. Define poll result fields `records_processed`,
`bytes_submitted`, `status`; define every stats counter's units/reset behavior.

- [ ] Add tests for bad ABI/size/fingerprint, repeated init/start/stop, invalid
  arguments and stop while a fake transfer owns storage; assert explicit statuses.
- [ ] Configure/build and run `ctest --preset host-debug -R '^rtostwin_lifecycle$' --no-tests=error`; confirm red.
- [ ] Implement lifecycle/config/stats without kernel/vendor headers or heap.
  Keep v1 compatibility and modern targets separate; define public C++ guards.
- [ ] Run portable lifecycle tests plus a C++ header/link smoke compile; expect
  correct statuses, no unresolved vendor/RTOS symbols and no linked legacy API.
- [ ] Document the new ABI and legacy migration; update graph/progress.

### Task A2-2: implement clock, interrupt-lock and manual application ports

**Files:** create `sdk/ports/cortex_m/{lock.c,clock_dwt.c,clock_timer.c}`,
`sdk/ports/application/`, `tests/unit/test_clock.c`, `tests/unit/test_lock.c`,
`docs/architecture/ports.md` and a port capability header.

**Interfaces:** implement the four PRD 7.2 functions. Add
`rtostwin_clock_discontinuity(uint32_t frequency_hz, uint32_t reason)` returning
`rtostwin_status_t`; declare epoch handling and time-source servicing contracts.

- [ ] Add tests for caller mask 0/1, nested save/restore, timer overflow,
  coherent 64-bit read during rollover, multiple-wrap servicing violation and
  frequency/sleep discontinuity; assert unknown intervals instead of invented time.
- [ ] Run `ctest --preset host-debug -R 'clock|lock'`; confirm intended failures.
- [ ] Implement bounded PRIMASK locking and capability-gated clocks; provide
  explicit application callback templates with missing required bindings failing
  the build. Do not assume every Cortex-M has the DWT cycle counter.
- [ ] Run tests and M0+/M4 port compile probes; inspect generated code for unwanted
  atomics/runtime helpers. Hardware masking/time costs remain R-1 measurements.
- [ ] Document supported call contexts and clock servicing/sleep limitations;
  record results and graph update.

### Task A2-3: integrate FreeRTOS and complete reference application builds

**Files:** create `sdk/adapters/freertos/{include/rtostwin_freertos.h,src/adapter.c}`,
`examples/stm32f401re/`, `examples/ti_mspm0g3507/`, dependency manifests and
`docs/guides/freertos-integration.md`; add adapter tests/fake kernel configurations.

**Interfaces:** `rtostwin_freertos_attach(void)` returns status and validates
required configuration; hook macros forward fixed values without public TCB types.
Existing application hooks are chained explicitly. Event behavior arrives in A4-3.

- [ ] Test required/missing kernel flags, existing idle/overflow hooks and
  unsupported kernel/configuration combinations; assert explicit diagnostics.
- [ ] Build against reference FreeRTOS headers, not only fake headers; verify
  failures occur for missing configuration and public headers remain freestanding.
- [ ] Supply complete startup/linker/clock/application source and pinned dependency
  instructions for F401; add the equivalent second-vendor application port. Recover
  authorized external sources or record their absence rather than using a private path.
- [ ] Build firmware ELF files from documented commands without CubeIDE/CCS IDE.
  Record compiled-versus-hardware-tested status; do not claim the second board ran
  if only its image linked. Validate legacy integration separately.
- [ ] Record versions, licenses, build IDs and actual dependencies; update graph.

## Addition A3 — command-line builds and packaging

### Task A3-1: cross-build, install and consumer compatibility

**Files:** create `cmake/toolchains/arm-none-eabi.cmake`, SDK install/export rules,
`tests/integration/package_consumer/`, dependency lock/manifest and cross presets;
modify `.github/workflows/ci.yml` and `docs/guides/building.md`.

**Interfaces:** CMake installed target `RTOSTwin::rtostwin`; source target alias
matches it. CPU/FPU/ABI/kernel/configuration parameters are explicit. A consumer
uses `find_package(RTOSTwin CONFIG REQUIRED)` or source `add_subdirectory`.

- [ ] Add compile/link cases for M0/M0+/M3/M4/M7/M23/M33, wrong float ABI,
  wrong generated configuration fingerprint and a consumer with a path containing
  spaces. Assert invalid configurations fail before a misleading firmware image.
- [ ] Run a valid consumer against an absent/unexported SDK; confirm the expected
  missing-package failure, then test invalid combinations once wiring exists.
- [ ] Implement toolchain flags, offline dependency checks, target install/export,
  source/archive-equivalent configuration and explicit separate legacy target.
- [ ] Configure/build each named cross preset and the installed consumer; expect
  intended archives/ELFs and negative-test failures. Do not certify untested cores
  merely because a compiler recognizes their names.
- [ ] Record exact dependency/compiler provenance and CI results; refresh graph.

### Task A3-2: create CLI configuration, build, inspect and doctor foundation

**Files:** create root `pyproject.toml`,
`host/cli/src/rtostwin_cli/{__main__.py,cli.py,config.py,build.py,manifest.py,doctor.py}`,
`tests/cli/{test_config.py,test_build.py,test_manifest.py,test_doctor.py}` and CLI docs.

**Interfaces:** `load_config(path: Path) -> ProjectConfig`,
`validate_config(config: ProjectConfig) -> ValidationReport`,
`build_sdk(config: ProjectConfig, output: Path) -> BuildManifest` and
`inspect_artifact(path: Path) -> BuildManifest`. Configuration schema version is 1.
ValidationReport separates errors, warnings and unavailable hardware checks.

- [ ] Add tests for unknown fields, missing compiler, quoted/spaced paths,
  subprocess argument arrays, mismatched config/ABI, dependency version mismatch,
  stable normalized digest and SDK identity distinct from firmware identity.
- [ ] Run `python -m pytest tests/cli/test_config.py tests/cli/test_build.py tests/cli/test_manifest.py tests/cli/test_doctor.py -q`; confirm red.
- [ ] Implement argparse commands, TOML reading, typed validation and CMake
  orchestration. CLI dependencies are host-only; record exact resolved versions
  in a lockfile. Do not shell-evaluate configuration values or silently download tools.
- [ ] Install with `python -m pip install -e .`, run the CLI tests and real
  build/inspect/doctor against a provisioned configuration; test an offline repeat
  build. Expect stable functional manifests and clear nonzero failures.
- [ ] Document which commands are not completed until A6–A8; update progress/graph.

## Addition A4 — bounded recording and versioned events

### Task A4-1: implement fixed-slot multi-context recording

**Files:** create `sdk/src/recording/{recorder.c,ring.c,event_ids.h}`,
`tests/unit/{test_recorder.c,test_preemption.c,test_overflow.c}` and recorder docs.

**Interfaces:** implement `rtostwin_record`/`rtostwin_record_isr` from PRD 7.1;
internal `rtostwin_ring_publish(const rtostwin_event_t *event)` and
`rtostwin_ring_peek(rtostwin_event_t *out)` return status. Slot schema is exactly
the PRD's 24-byte logical record; allocation/filtering/capacity are explicit.

- [ ] Add assertions for 16-slot capacity, seventeenth-event FULL without corrupting
  earlier slots, saturating loss counters, filtering before encoding and complete
  publication when fake nested IRQs arrive at each critical boundary.
- [ ] Run `ctest --preset host-debug -R 'recorder|preemption|overflow'`; confirm red.
- [ ] Implement PRIMASK-protected fixed work, publication ordering and distinct
  task/ISR flags. Keep metadata registration, transport and expensive operations
  outside hooks. Consume sequence numbers according to documented loss semantics.
- [ ] Run unit tests, bounded randomized operation sequences and supported host
  sanitizer build; expect invariant preservation and bounded storage. Audit the
  hot-path call graph for formatting/allocation/RTOS enumeration.
- [ ] Document the concurrency argument, contexts excluded and measured-versus-
  analytical bounds; update graph/progress.

### Task A4-2: freeze v2 bytes, implement framing, decode and replay recovery

**Files:** create `docs/protocol/v2.md`, `protocol/v2/{schema.json,fixtures/}`,
`sdk/src/protocol/{v2_encoder.c,v2_framer.c,metadata.c}`,
`host/cli/src/rtostwin_cli/{wire.py,state.py}` and protocol unit/CLI tests.

**Interfaces:** freeze all seven PRD frame types/payloads and argument meanings;
`decode_stream(chunks: Iterable[bytes], limits: DecodeLimits) -> Iterable[DecodedFrame]`;
`apply_frame(state: SessionState, frame: DecodedFrame) -> ApplyResult` is atomic.
EVENTS uses count u16 + schema u16 + 24-byte records; four events total 126 frame
bytes with the PRD header/CRC. All reassembly has configured limits/timeouts.

- [ ] Write independent byte fixtures for every type and v1 unchanged vectors
  before implementations. Define ID generations, firmware/SDK identities, clock
  epochs, loss and chunk schemas explicitly; do not derive expected bytes by
  calling the encoder under test.
- [ ] Add tests for split/coalesced/truncated streams, malformed lengths/flags,
  CRC errors, reordered/missing chunks, sequence wrap and unknown event schemas.
  Add late join/reconnect/drop-startup tests requiring complete recovery within
  two simulated seconds under healthy bandwidth; same-session replay is idempotent.
- [ ] Run C protocol and `python -m pytest tests/cli/test_wire.py tests/cli/test_state.py -q`;
  confirm red, then implement bounded serialization/parsing and 1-second metadata
  replay. Incomplete transactions do not partially mutate the current object map.
- [ ] Run cross-language golden/replay tests and bounded fuzzing; expect zero
  unbounded allocation, no plausible intervals across loss/epoch breaks and exact
  frame-length arithmetic. Run all legacy fixtures as a separate parser lane.
- [ ] Record the frozen protocol revision/digests and recovery contract; update graph.

### Task A4-3: connect scheduler, ISR and synchronization event semantics

**Files:** implement `sdk/adapters/freertos/src/{trace_hooks.c,objects.c}`,
`sdk/include/rtostwin/events.h`, `tests/unit/test_freertos_events.c`,
`tests/integration/test_schedule_reconstruction.py` and hook integration guide.

**Interfaces:** `rtostwin_isr_enter(uint16_t irq)` / `rtostwin_isr_exit(uint16_t irq)`
return status; task/resource registrations generate stable ID+generation metadata.
Trace adapter uses fixed event IDs from the frozen schema, not host assumptions.

- [ ] Test nested IRQ depth, task create/delete/handle reuse, queue/mutex ownership
  changes and metadata capacity exhaustion. Assert no false task/resource identity
  when IDs recycle; mark unknown state after loss.
- [ ] Run C event tests and the reconstruction test; confirm red.
- [ ] Implement reference-kernel hooks and application ISR wrappers with no table
  scan or name copy in the recording path. List unsupported kernel event families
  and compose application hook ownership explicitly.
- [ ] Run schedule fixtures with known run/blocked/IRQ intervals and injected loss;
  expect correct supported intervals and explicit unknowns. Compile against real
  reference kernel headers in addition to mocks.
- [ ] Record call contexts/event coverage and graph update. Hardware timing follows R-1.

## Addition A5 — configurable footprint and optional background work

### Task A5-1: implement profiles, compile-out and footprint reporting

**Files:** create `sdk/src/profiles/`, profile configuration headers/templates,
`tests/unit/test_disabled.c`, `tests/cli/test_profiles.py` and profile consumer images;
modify CMake/manifest/resource tools and `docs/guides/profiles.md`.

**Interfaces:** profiles `disabled`, `minimal`, `health`, `trace`, `flight` have
the PRD capacities/capabilities. `RTOSTWIN_EVENT(id,a,b)` is the disabled argument-
eliding instrumentation macro. Generated fingerprint includes every ABI-affecting
capacity/feature. Memory reports distinguish static limits from measured stack.

- [ ] Test `RTOSTWIN_EVENT(id, side_effect++, side_effect++)` leaves the counter
  unchanged in disabled mode; inspect consumer ELF for zero recorder/worker
  sections. Assert minimal has 16 slots/two 128-byte buffers and no worker/health/
  dictionary/panic storage. Wrong archive/header combinations must fail.
- [ ] Run profile tests and build images; confirm intended failures before wiring.
- [ ] Implement compile-time source selection, capacity validation, section
  collection and configured build-budget checks. Include `.noinit`, libraries and
  compiler padding; preserve ordinary C evaluation for direct function arguments.
- [ ] Run `python -m pytest tests/cli/test_profiles.py -q` and disabled CTest;
  compare profile ELF maps. Expect no heap/hidden task requirement. Numerical
  budget certification remains R-1, not a guessed object-file sum.
- [ ] Publish initial profile reports and build flags; update graph/progress.

### Task A5-2: implement bounded polling, static worker and health scheduling

**Files:** create `sdk/src/health/{health.c,runtime.c}`,
`sdk/adapters/freertos/src/worker.c`, `tests/unit/test_health.c`,
`tests/unit/test_static_worker.c`; modify polling and FreeRTOS integration docs.

**Interfaces:** implement `rtostwin_poll(uint16_t max_records)` result contract;
`rtostwin_freertos_worker_start(const rtostwin_worker_config_t *config)` returns
status and consumes caller-owned task/stack storage. Health sampling interval,
watermark interval and expensive enumeration are independently configured.

- [ ] Test `poll(0)`, bounded record/one-frame work, BUSY transport, disabled static
  task allocation, caller storage lifetime and runtime-counter wrap/task turnover.
  Assert record hooks never invoke health enumeration or worker allocation.
- [ ] Run `ctest --preset host-debug -R 'health|worker|poll'`; confirm red.
- [ ] Implement application-driven draining and optional static worker. Derive
  interval CPU with documented task/ISR/idle semantics; expensive watermark reads
  occur only on their schedule. Report health unknown when evidence is insufficient.
- [ ] Run tests plus a no-worker consumer; expect zero mandatory RTOS task/heap
  additions and identical bounded poll behavior when invoked by the worker.
- [ ] Record enabled RTOS dependencies and scheduling costs; refresh graph.

## Addition A6 — complete communication paths

### Task A6-1: implement portable transfer state machine and UART backend

**Files:** create `sdk/src/transport/{transport.c,frame_queue.c}`,
`sdk/ports/stm32f4/uart_dma.c`, UART application-binding example,
`tests/unit/test_transport.c`, `tests/integration/test_uart_capture.py` and capture CLI.

**Interfaces:** portable state machine owns two configured frame buffers and
implements `rtostwin_tx_complete(bool success)` plus the PRD `tx_start` contract.
`capture_stream(source: CaptureSource, output: Path, limits: CaptureLimits)` retains
raw frames and errors without requiring the legacy metrics bridge.

- [ ] Add conformance tests for BUSY retry retaining bytes/sequence, synchronous
  completion reentrancy, async completion/error, partial abort, cancel confirmation,
  stop/reinit and receiver disconnect. Assert buffer immutability throughout ownership.
- [ ] Run `ctest --preset host-debug -R transport` and UART capture tests; confirm red.
- [ ] Implement FREE/BUILDING/READY/IN_FLIGHT ownership and explicit error/drop
  accounting; bind the F401 UART without silently owning application callbacks or
  mixing printf bytes. Add serial/file/stdin capture with optional host dependencies.
- [ ] Run conformance tests and replay capture. On hardware, stall/reconnect the
  receiver and verify safe operation and metadata recovery; retain raw capture and
  GPIO/DMA evidence. Leave hardware proof pending when unavailable.
- [ ] Record port ownership and supported cancel semantics; update graph/progress.

### Task A6-2: implement RTT and application-uplink adapters

**Files:** create `sdk/ports/rtt/`, `sdk/ports/application/uplink.c`,
`tests/unit/test_uplink.c`, backend conformance fixtures,
`docs/guides/{rtt.md,application-uplink.md}` and dependency notices.

**Interfaces:** both adapters implement `rtostwin_port_tx_start` ownership
semantics. RTT selects a documented nonblocking policy. The application adapter
passes bounded complete frames to the existing connection/gateway.

- [ ] Test full RTT buffer behavior and an uplink that refuses, copies immediately,
  completes later or disconnects. Assert no recording-hook wait and exact loss.
- [ ] Run adapter/conformance tests; confirm absent implementations fail.
- [ ] Add adapters and reviewed dependency/license provenance. Keep transport
  protocol selection out of the recorder core and avoid adding a network stack.
- [ ] Run conformance and loopback tests; capture RTT on available hardware/probe
  and decode it through the common host path. Record unavailable equipment as an
  open hardware gate, not a passing mock.
- [ ] Document capture commands, gateway integration and limitations; update graph.

### Task A6-3: implement SPI controller and reference receiver

**Files:** create `sdk/ports/spi/`, `examples/spi_receiver/`,
`docs/protocol/spi-link.md`, `tests/unit/test_spi_link.c`,
`tests/hardware/spi_capture/` and wiring/configuration guide.

**Interfaces:** define MCU controller -> peer target framing, length, CS,
readiness/backpressure, timeout/error and observable loss contract before code.
An unready/full peer causes BUSY before transfer; reserve receive capacity for an
accepted frame or expose a post-accept failure explicitly.

- [x] Add host tests for peer unready/full, malformed length, CS abort, peripheral
  receive errors, repeated BUSY/cancel and matching peer acceptance/export counts.
  Physical reset/reconnect behavior remains in the board gate.
- [x] Run `ctest --preset host-debug -R spi --no-tests=error`; all 5 selected tests pass.
- [x] Implement bounded controller/peer state machines, an F401 controller binding
  and an MSPM0 reference receiver that exports captured frames. Record roles,
  clocks, pins and reserved resources.
- [ ] Run conformance tests and a physical two-board capture including a full peer;
  expect host-decoded event/loss counts to match the receiver contract. SPI shift
  completion alone is not host-delivery evidence.
- [x] Publish explicit pending hardware steps and wiring; update graph/progress.
  The MSPM0 board example is a reference peer, not a reusable SDK target-mode API.

## Addition A7 — flight recording and failure diagnosis

### Task A7-1: implement trigger windows, freezing, export and rearm

**Files:** create `sdk/src/flight/{flight.c,trigger.c}`,
`tests/unit/test_flight.c`, frozen-capture integration fixtures and flight guide.

**Interfaces:** implement `rtostwin_trigger(uint32_t reason, uint16_t post_records)`
and `rtostwin_rearm(void)` returning status. Flight states are ARMED, POST_TRIGGER,
FROZEN and EXPORTING. Polling before trigger cannot consume retained history.

- [ ] Test a 16-slot ring with 4 post records: final window contains at most
  11 pre-trigger records, 1 trigger record and 4 post records. Test early trigger,
  post=0, post=15, rejected post=16, repeated trigger and rearm while DMA owns bytes.
- [ ] Run `ctest --preset host-debug -R flight`; confirm red.
- [ ] Implement overwriting prehistory with distinct counters, bounded post capture,
  immutable frozen exports and explicit safe rearm. Streaming remains a separate
  consumption mode; report truncated early history honestly.
- [ ] Run deterministic trigger/export/replay tests with transport stalls; expect
  frozen bytes unchanged and no normal poll discarding pre-trigger history.
- [ ] Document trigger semantics and memory costs; update graph/progress.

### Task A7-2: implement retained panic/history with core-specific fault ports

**Files:** create `sdk/src/flight/{panic.c,retention.c}`,
`sdk/ports/cortex_m/{fault_cm0.c,fault_cm4.c}`, linker fragments,
`tests/unit/test_retention.c`, reference reset/fault examples and panic schema docs.

**Interfaces:** implement `rtostwin_panic_capture(const rtostwin_fault_input_t *)`
and `rtostwin_panic_read(rtostwin_panic_t *)` with status. Before coding, freeze
panic schema 1 with a bounded 256-byte panic slot, optional core-register fields,
20-byte firmware build identity and validity/checksum rules. Optional full retained
history is a separately counted allocation with per-slot commit/integrity metadata.

- [ ] Add tests for interrupted writes at each commit boundary, bad checksum,
  changed firmware/configuration, invalid stack bounds, unavailable M0 fault
  registers, corrupt ring metadata and a fault interrupting normal publication.
- [ ] Run `ctest --preset host-debug -R retention`; confirm red.
- [ ] Implement nonblocking panic capture without normal recorder locks, RTOS,
  transport or formatting. Use explicit linker/startup retention and capability-
  gated frame access; only committed valid history is recoverable after reset.
  Document emergency-stack needs and unsupported damaged-memory cases.
- [ ] Run corruption/recovery tests and real warm-reset/watchdog captures on the
  reference hardware. Expect valid committed evidence or explicit invalid/unavailable
  status; never zero-filled success. Cold power-loss retention is not claimed.
- [ ] Record firmware/linker IDs, raw recovered memory/capture, RAM costs and reset
  conditions; update graph/progress. Leave missing hardware proof open.

### Task A7-3: implement decoding/reporting, symbol identity and diagnostic cases

**Files:** create `host/cli/src/rtostwin_cli/{decode.py,report.py,symbols.py,perfetto.py}`,
`tests/cli/{test_decode.py,test_symbols.py,test_report.py,test_perfetto.py}`,
`examples/diagnostic_cases/` and analysis guides.

**Interfaces:** `decode_capture(path: Path, elf: Path | None) -> DecodedCapture`,
`render_report(capture: DecodedCapture) -> str`,
`export_perfetto(capture: DecodedCapture) -> dict`. Symbols are trusted only after
matching firmware build identity; SDK archive/config identity cannot substitute.

- [ ] Add valid/mismatched/missing ELF cases, unsupported fault capabilities,
  late join with dropped metadata chunks, truncated panic export and lost event
  interval tests. Assert raw addresses/unknown intervals remain visible and false
  function names or complete timelines are not fabricated.
- [ ] Run the four CLI test files; confirm red.
- [ ] Implement capture decoding, reports and documented Perfetto mapping using
  the frozen wire schema. Use available ELF tools via argument arrays; do not
  require a GUI, dashboard or all Linux scheduler semantics for FreeRTOS traces.
- [ ] Build/run the three diagnostic cases: resource contention with fix;
  interrupt storm causing a deadline issue with fix; fault/watchdog evidence
  recovery. Save reproduction commands, raw captures, build/config IDs,
  independent timing/fault evidence and before/after analysis.
- [ ] Run all CLI/replay tests and record hardware case status. Update graph;
  demonstrations without physical evidence remain incomplete release gates.

## Addition A8 — hardware configuration and generated bindings

### Task A8-1: finalize schema, reviewed profiles and resource validation

**Files:** create `hardware/schema/{rtostwin.schema.json,profile.schema.json}`,
`hardware/profiles/{stm32f401re,ti_mspm0g3507}/`,
`host/cli/src/rtostwin_cli/{hardware.py,resources.py}`,
`tests/cli/{test_hardware_schema.py,test_resources.py}` and schema guide.

**Interfaces:** extend A3 `ProjectConfig` with versioned target/recorder/hardware
sections and backend-specific namespaces. `resolve_hardware(config, catalog) ->
HardwareModel`; `validate_resources(model, reservations) -> ValidationReport`.
The model records proven, user-asserted and unavailable validation independently.

- [ ] Test bad/unknown keys and types, nonexistent instance, wrong package/pin,
  impossible supported DMA route, incompatible ownership, conflicting declared
  reservations, wrong backend version and a custom target with no hardware catalog.
- [ ] Run `python -m pytest tests/cli/test_hardware_schema.py tests/cli/test_resources.py -q`;
  confirm red; derive expected hardware constraints from cited vendor sources,
  not an invented universal pin/DMA table.
- [ ] Implement validated profile loading, typed resources and explicit coverage
  reports. Infer a resource only from known capabilities; core name alone cannot
  identify device peripherals. Record profile-source provenance/license/version.
- [ ] Run valid/invalid profile tests and manual config inspection. Expect exact
  field-level diagnostics and custom-port unvalidated status without guessed pins.
- [ ] Freeze schema 1/document supported coverage; update graph/progress.

### Task A8-2: generate deterministic application-owned hardware bindings

**Files:** create `hardware/templates/application/`,
`host/cli/src/rtostwin_cli/{generate.py,render.py}`,
`tests/cli/{test_generate.py,test_generated_compile.py}` and generated integration guide.

**Interfaces:** `generate_bindings(config: ProjectConfig, output: Path) -> GenerationManifest`
emits config/hardware header+source, manifest and integration/resource report.
Generated C implements the PRD port contract and only selected backends.

- [x] Test identical pinned inputs produce identical functional bytes, paths with
  spaces, invalid C identifiers, missing callbacks/templates, populated output
  directories and a modified user file. Assert no unrelated file is overwritten
  or removed and incomplete bindings do not compile/link as functional ports.
- [x] Run generator and compile tests; focused/full verification passes.
- [x] Implement deterministic reviewed templates, manifest-owned outputs and
  application bindings. Keep TOML/JSON/catalogs on the host. Emit explicit callback
  chaining/init/clock verification instructions and selected resource ownership.
- [x] Compile generated fake-port and pinned reference bindings; compare to the
  same handwritten port conformance tests. Regenerate and compare file hashes;
  expect stable code and preserved user-owned files.
- [x] Document generation boundaries and build integration; update graph/progress.

### Task A8-3: add opt-in owned initialization and complete interactive CLI

**Files:** create reviewed `hardware/templates/{stm32f4,ti_mspm0}/`,
`host/cli/src/rtostwin_cli/configure.py`,
`tests/cli/{test_configure.py,test_owned_generation.py}` and generated board examples.

**Interfaces:** `configure_project(answers: ConfigureAnswers) -> ProjectConfig`;
interactive selection asks capability then supported instance/ownership. Configure
writes a new TOML file, preserving existing input unless explicitly replacing it.
Owned templates require an exact reviewed device/backend/resource grant.

- [x] Test switching clock/transport selections removes stale required resources,
  DWT/no-DWT capabilities, shared UART without arbiter, unsupported owned target,
  SPI with no peer/readiness contract and attempted system-clock/SysTick takeover.
- [x] Run configure/owned-generation tests; configure/validate/generate and compiler
  fixtures pass in the root Python suite.
- [x] Implement interactive/noninteractive configuration and reviewed initialization
  templates for explicitly granted peripherals. Keep application mode the default;
  generated initialization cannot silently own clocks/vectors/callbacks globally.
- [x] Exercise configure -> validate -> generate -> build -> inspect in software
  fixtures for both reviewed profiles and rerun port conformance. Unknown targets
  get honest custom templates.
- [ ] Hardware-test generated bindings/initialization on both reference boards.
- [x] Document coverage, offline operation and regeneration; update graph/progress.

## Cross-cutting release verification

### Task R-1: verify hardware portability, nominal budget and overload behavior

**Files:** create `tests/hardware/{nominal,irq_timing,reset_recovery}/`,
`tools/run_benchmarks.py`, `docs/reports/portable-sdk-validation.md`,
`docs/architecture/support-matrix.md` and new raw evidence directories.

**Interfaces:** benchmark manifest records full firmware/SDK/config/toolchain IDs,
actual clock, event generator, poll schedule, feature capacities and expected
counts. Report format distinguishes unavailable, build-only and hardware-tested.

- [ ] Establish paired instrumentation-off/on firmware builds and an independent
  event-count/timing source. Verify 128-byte frames carry at most four full events
  (126 bytes); the nominal poll interval is <=2 ms, never the insufficient 5 ms.
- [ ] After metadata establishment, run the PRD 60-second/60,000-event minimal
  workload with zero recorder/transport loss and complete host reconstruction.
  Measure <=6 KiB flash, <=1 KiB static RAM, <=256 B incremental stack,
  <=1,280 B accounted RAM, <=1% total SDK CPU and <=2 us observed masked interval
  on the specified F401 build. Include drain, CRC, SDK interrupts and dependencies.
- [ ] Measure 10,000 events/s, overflow/full buffers, receiver stalls, resets,
  timestamp wrapping/sleep and nested ISR timing. Publish mean/distribution/
  observed maxima and coverage; do not call a finite experiment proven WCET.
- [ ] Repeat applicable suites on the non-ST M0+ target and execute all UART/RTT/
  SPI and three diagnostic hardware gates. Save firmware/ELF/config hashes and
  independent observations; missing equipment leaves the corresponding gate open.
- [ ] If a target fails, diagnose and optimize with regression evidence; rerun
  affected tests. Any proposed budget/support change needs a recorded ADR and
  explicit revised acceptance, not a green status with omitted costs or events.

### Task R-2: package, document, audit coverage and prepare final handoff

**Files:** update root README, integration/build/CLI/porting guides, support matrix,
progress and validation report; add release package manifest/notices and
`docs/architecture/compatibility-retirement.md`.

**Interfaces:** a release candidate identifies one source revision, configuration
and dependency set with reproducible examples and a complete gate ledger.

- [ ] From a clean checkout, install documented host tools/dependencies, run host
  C/bridge/CLI suites and all seven cross-builds, build/install a package and
  integrate both source and archive into the consumer and reference examples.
- [ ] Exercise every advertised CLI command. Check active documentation links,
  exact example commands, generated output ownership and firmware/SDK identities.
  Verify no claim equates build-only support with all-Cortex-M hardware support.
- [ ] Compare requirement/task coverage against the table below, verify evidence
  checksums and license notices, and review no-heap/latency/resource reports. Keep
  optional legacy metrics assets out of the default SDK/CLI path.
- [ ] Retire compatibility firmware only if its documented migration/equivalent
  proof passes; retain canonical v1 fixtures/decoder compatibility and history.
  Remove no user files as a final cosmetic cleanup.
- [ ] Refresh graph, inspect scoped diff and record final accepted/pending gates.
  Report honest completion status. Commit only if authorized; do not push,
  publish or manufacture hardware evidence.

## Coverage and review record

| Requirement | Owning tasks |
|---|---|
| Repository cleanup first; preserve user/evidence/history | P0-1, P0-2, P0-3 |
| A1 correctness, interval CPU, v1 bounds/loss/DMA, current audits | A1-1, A1-2, A1-3 |
| A2 portable C API, clock/locks, FreeRTOS and reference firmware | A2-1, A2-2, A2-3 |
| A3 CLI build/package/doctor, ABI/config and offline reproducibility | A3-1, A3-2, R-2 |
| A4 bounded recording, wire v2 and event semantics | A4-1, A4-2, A4-3 |
| A5 disabled/minimal/health/trace/flight profiles, no required task | A5-1, A5-2, A7-1 |
| A6 UART/RTT/SPI/uplink, stable bytes and peer backpressure | A6-1, A6-2, A6-3 |
| A7 retained faults, matched ELF, reports/Perfetto/diagnostics | A7-1, A7-2, A7-3 |
| A8 peripheral CLI and generated application/owned bindings | A8-1, A8-2, A8-3 |
| Performance, memory, two vendors and hardware evidence | R-1, R-2 and each backend gate |
| Late join/reconnect metadata <=2 s; atomic maps | A4-2, A7-3, R-1 |
| Nominal test cannot pass by dropping events | R-1, protocol/event-count tests |

The PRD received a fresh builder check during document authoring. Its material
findings were incorporated: sufficient nominal poll throughput, loss-free nominal
acceptance, bounded late-join metadata replay and explicit SPI readiness. The plan
is self-reviewed for coverage, interface consistency, task ownership and testable
steps; this is not a claim that any implementation test has run.

The only fresh runtime baseline run during authoring was the existing bridge
suite: 15 passed on 2026-11-08. No product code or repository migration was
performed. Re-run all baseline commands at P0-1 rather than inheriting this result.


