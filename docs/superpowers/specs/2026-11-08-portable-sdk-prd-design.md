# RTOSTwin Portable SDK — Product Requirements Document

> **P0 cleanup execution update (2026-11-09):** the user approved physical migration; the P0 software/evidence gate has passed in D:/digital_twin. Existing code is now under `sdk/compat/v1/` and `host/bridge/`. Follow the [migration record](../../architecture/repository-migration.md) and [progress ledger](../../reports/portable-sdk-progress.md) for its final gate. Former paths below describe the pre-migration baseline; A1-A8 remain subsequent work.

**Date:** 2026-11-08  
**Document version:** 1.0  
**Last document verification:** 2026-11-09  
**Status:** Execution handoff; product direction requested by the user; implementation has not begun.  
**Baseline:** `D:/digital_twin`, branch `main`, commit `4751a49`. Recheck HEAD and the working tree before execution.  
**Companion plan:** [Implementation plan](../plans/2026-11-08-portable-sdk-implementation.md)  
**Start here next chat:** [Execution handoff](../../PORTABLE_SDK_HANDOFF.md)

## 1. Required order: repository cleanup first

**Phase 0 is repository cleanup and structural migration. It must pass its exit
gate before implementing any of the eight additions.** Do not begin by adding
another implementation directory beside `vnv_final/`.

The user requested a real, maintainable file structure, followed by all agreed
SDK capabilities. This supersedes the May 12 professional-alias proposal's
decision to retain `vnv_final/` indefinitely. It does not authorize discarding
working code, user files, historical evidence or Git history.

This chat produces documents only. The next chat performs the migration and
implementation when the user invokes this handoff. No repository cleaning,
product code, dependency installation, commit, push or publication is performed
as part of authoring this PRD.

## 2. Product purpose and users

RTOSTwin will be a portable runtime diagnostics SDK for instrumented Cortex-M
firmware. Its first RTOS integration is FreeRTOS. It records selected application,
scheduler and interrupt events, collects optional health information, and retains
useful evidence of timing failures and crashes within explicit resource limits.

Primary users are firmware developers who need to investigate missed deadlines,
resource contention, hangs and resets without continuously attaching a debugger.
Users include the SDK before deployment or add it through their existing firmware
update process. A host application cannot instrument arbitrary existing firmware.

The central user journey is:

1. Select a target/toolchain and recorder profile.
2. Declare available timing and communication resources and their ownership.
3. Validate the configuration and generate reviewable integration files.
4. Build the SDK from a command line or within the application's CMake build.
5. Link it, connect the documented callbacks/FreeRTOS hooks, and initialize it.
6. Capture/decode runtime or retained failure evidence with a matching build ID.
7. See resource costs, data loss and unsupported capabilities explicitly.

## 3. The eight additions

The conversation's overlapping requirements are grouped into exactly eight
implementation workstreams. This grouping does not remove any agreed feature.

| ID | Addition | Required result |
|---|---|---|
| A1 | Trustworthy correctness baseline | Correct CPU semantics, DMA ownership, packet/state recovery, parser bounds and current automation |
| A2 | Vendor-independent SDK and stable C API | Portable core, explicit clock/locking/RTOS ports, source integration and documented support boundaries |
| A3 | CLI cross-compilation and packaging | Reproducible target/configuration builds, compatible static archives, manifests and resource reporting |
| A4 | Bounded low-overhead event recording | Task/ISR/application/synchronization events with correct timestamps and independent verification |
| A5 | Small resource profiles and optional worker | Compile-time feature removal, fixed capacities, no required heap or extra RTOS task |
| A6 | Pluggable communication | Working UART, RTT, SPI and application-uplink contracts with bounded backpressure and capture paths |
| A7 | Flight recorder and failure analysis | Triggered history, fault/reset recovery, build-matched decoding, CLI reports and reproducible diagnostic cases |
| A8 | CLI hardware-definition generation | Declarative resources, validated profiles, generated bindings and optional owned-resource initialization |

Cross-vendor hardware validation, documentation and evidence are release
requirements across these additions, not an optional ninth feature.

## 4. Scope, constraints and authority

### 4.1 Goals

- Vendor-independent core and public C API, with no STM32CubeIDE dependency.
- A command-driven build for supported Cortex-M/configuration combinations.
- Small, measured cost with predictable recording and overload behavior.
- Useful traces and failure evidence, not merely periodic dashboard values.
- Integration into existing firmware without taking over its platform setup.
- An honest support matrix distinguishing compiled, emulated and hardware-tested.
- A clean repository that another engineer can build and understand.

### 4.2 Global constraints

These lines are also copied into the implementation plan.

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

### 4.3 Explicit non-goals

No custom debug probe/J-Link replacement, complete SystemView feature parity,
custom dashboard, Grafana-first workflow, simulator/digital-twin control loop,
fleet backend, OTA bootloader, wireless stack, arbitrary memory-read service or
automatic support guarantee for every MCU. Preserve the existing metrics bridge
as an optional integration; do not make it a prerequisite of the SDK.

### 4.4 Decisions made for this handoff

These are engineering defaults chosen for executability, not measurements or
preferences previously stated by the user. Record changes in an ADR before
changing a public contract or acceptance gate.

- CMake >= 3.24 and Ninja for builds; GNU Arm 13.3.Rel1 is the initial pinned
  reference cross-toolchain. Other toolchains are not certified automatically.
- Python >= 3.11 for the host CLI, using `argparse` and `tomllib`; this imposes no
  Python runtime or memory cost on the MCU. The existing bridge remains separate.
- TOML configuration, a versioned validation schema, deterministic C generation
  and a JSON manifest. The first CLI is offline and interactive/noninteractive.
- STM32 NUCLEO-F401RE is the reference board. TI LP-MSPM0G3507 is the proposed
  second-vendor Cortex-M0+ reference, subject to actual hardware availability.
  A documented equivalent may replace it; do not buy hardware without instruction.
- FreeRTOS v11.1.0 is the new adapter's reference kernel. Existing external
  firmware versions are discovered, recorded and preserved during migration.
- Cortex-M0/M0+/M3/M4/M7/M23/M33 are the initial cross-build matrix. Other
  compiler-supported cores can use a custom profile but are not advertised as
  validated. M7 cache and M33 security configurations need separate validation.
- Application-owned hardware binding is the generator default. SDK-owned
  initialization is opt-in and restricted to reviewed profiles.
- Selected transport per build for the first release; simultaneous independent
  transports and a runtime transport router are deferred.

### 4.5 Approaches considered

| Approach | Trade-off | Decision |
|---|---|---|
| Keep the alias layout and extend the STM32 application | Low immediate churn but keeps hidden dependencies and duplicate authority | Replaced by Phase 0 migration |
| Clone a complete commercial tracing suite | Large UI/tooling/compatibility scope dilutes the embedded correctness work | Excluded |
| Portable SDK, narrow ports and declarative binding generation | Requires explicit contracts and tests; supports measured portability without a universal HAL | Selected direction |
| Generate every vendor driver from register descriptions | Register data alone does not establish initialization, routing, behavior or board wiring | Excluded; reuse reviewed drivers/templates |

## 5. Current implementation and evidence boundary

Read [the architecture review](../../reports/Architecture_Context_2026-11-06.md)
before interpreting historical reports. Active MCU and bridge code are currently
under `vnv_final/`; `agent/core/wire_format.h` is still an active dependency.
There is already a public lifecycle API and compile-time configuration.

Current issues include incorrect idle-based CPU accounting, cumulative task shares
presented as current CPU, a frame buffer potentially modified during DMA, encoder
history advancing before send acceptance, incomplete loss recovery, the 16-task
keyframe/15-task delta mismatch, insufficient parser bounds and outdated CI/audits.

Historical F401 evidence includes a 0.869% nominal telemetry-cycle mean, 2,543 B
static RAM attributed to older objects, and an 8 h 5 m soak. These are not portable
SDK results; static RAM excludes the additional RTOS task/stack, and the CPU metric
itself is not independently validated by clean packet transport. Preserve raw
evidence and publish new measurements separately.

The complete external `RTOSTwinF401RE_clean` project is not established as present
in the repository. A new clean-checkout firmware example must not depend on an
unrecorded local CubeIDE workspace. Missing project files/hardware are explicit
execution dependencies, not permission to fabricate build or test results.

## 6. Phase 0 — repository cleaning and structural migration

### 6.1 Required final organization

Create future directories when their owning task introduces real content. Do not
populate empty placeholders to make the tree look complete.

```text
RTOSTwin/
  README.md                         product entry point and current status
  AGENTS.md                         applicable project instructions
  CMakeLists.txt / CMakePresets.json
  pyproject.toml                    host CLI packaging
  sdk/
    include/rtostwin/               portable public API
    src/                           core, recording, health, flight, framing
    adapters/freertos/             versioned kernel integration
    ports/                         application, Cortex-M, vendor/backend ports
    compat/v1/                     relocated existing agent during transition
  host/
    cli/src/rtostwin_cli/           configure/build/generate/capture/decode/report
    bridge/                        relocated existing optional Python bridge
  protocol/
    v1/                            canonical frozen constants and golden fixtures
    v2/                            new specification fixtures and schema
  hardware/
    schema/                        configuration/profile schemas
    profiles/                      reviewed device/board/backend capabilities
    templates/                     reviewed generated bindings/initialization
  examples/
    legacy/                        relocated existing demonstration applications
    stm32f401re/                    complete reproducible reference firmware
    ti_mspm0g3507/                  second-vendor reference or recorded substitute
    diagnostic_cases/              contention, interrupt storm, fault/reset
  tests/
    legacy_c/                      relocated eight existing C suites and mocks
    unit/                          new portable C tests
    cli/                           schema, generation, build and host tests
    integration/                   stream/recovery/packaging scenarios
    hardware/                      board runners and documented fixtures
  integrations/metrics/            optional existing monitoring assets
  tools/                           maintenance, audits, measurement and test runners
  docs/
    guides/ architecture/ protocol/ reports/ design/
    superpowers/specs/             this PRD and historical specifications
    superpowers/plans/             task-level implementation plan
    learning/                      classified project learning material
    PORTABLE_SDK_HANDOFF.md         next-chat entry point
  evidence/                        immutable historical and new measured proof
  archive/                         explicitly historical nonactive material
  graphify-out/                    maintained knowledge graph
  .github/workflows/               only active GitHub Actions definitions
```

### 6.2 Migration inventory

| Current item | Destination / treatment |
|---|---|
| `vnv_final/agent/` | `sdk/compat/v1/`; one canonical compatibility implementation |
| `vnv_final/agent/tests/` | `tests/legacy_c/`; move mocks/config fixtures with tests |
| `agent/core/wire_format.h` | `protocol/v1/wire_format.h`; rewrite active includes to this definition |
| `docs/wire_format_spec.md` | Retain as a short compatibility pointer to `docs/protocol/v1.md`; preserve exact original text in that canonical document |
| `vnv_final/bridge/` | `host/bridge/`, preserving its tests and behavior initially |
| `vnv_final/examples/` | `examples/legacy/` |
| `vnv_final/docker-compose.yml`, Grafana, Prometheus, dashboard assets | `integrations/metrics/`, updating relative paths; optional workflow |
| Root and VNV semantic conventions | Compare; publish one current `docs/protocol/rtos_metrics.md`, archive the older draft with provenance |
| `PRD/`, `vnv_final/PRD/` | Inventory and archive under separate named historical directories; this PRD becomes the redesign authority |
| VNV docs/reports | Deduplicate by content; merge navigation, retain distinct historical reports and add migration pointers |
| VNV nested workflow | Archive its historical definition; consolidate runnable jobs into root `.github/workflows/` |
| `tools/stm32/` | Keep compatibility wrappers temporarily; move reusable audits into `tools/` with explicit source lists |
| `artifacts/local-validation/` tracked executables, objects and caches | Inventory/hashes; remove from tracking only when classified as reproducible build output; preserve unique source/evidence elsewhere first |
| `Pictorials/`, `origin_roadmap/`, `rtos_twin_learning/`, `roles/`, root learning/log documents | Classify individually into docs assets, learning or history; preserve unique material |
| Existing `archive/`, `evidence/`, Git metadata and worktrees | Preserve; no blanket recursive move/delete |
| Personal resume files, untracked study notes, editor/worktree/local agent data | Leave untouched unless explicitly classified/authorized; list unresolved local clutter separately |

The executor must enumerate remaining VNV children before removing that directory.
No unlisted child may be discarded. Do not create a second active copy to keep
an old command working. Use updated commands and a migration map; small forwarding
documentation/scripts are acceptable when they do not duplicate implementation.

### 6.3 Migration method and acceptance

1. Record branch/HEAD, working-tree changes and tracked/untracked inventory.
   Use an isolated branch/worktree only after preserving access to these untracked
   PRD/plan files; never assume a new worktree contains them.
2. Run and save the baseline bridge tests and all eight C suites with exact source
   lists/tool versions. Record unavailable hardware/toolchain checks separately.
3. Save `docs/architecture/repository-migration.md` with an old-to-new map, inventory
   disposition, evidence checksums and verification commands.
4. Perform small same-shell moves, updating includes, imports, audit paths,
   workflows, Compose paths, active documentation and developer instructions.
   Before recursive Windows operations, verify absolute source/destination paths.
5. Correct CI so it runs real relocated suites, not removed root paths or mocks
   masquerading as cross-compilation. Keep behavior fixes for A1.
6. Use clear generated-output ignores. Preserve source fixtures and unique proof;
   `git rm --cached` is not authority to delete a user's local files.
7. Run the same relocated suites and compare results; validate active links and
   optional metrics configuration if its tooling is available. Record historical
   links through the migration map without rewriting raw captured evidence.
8. Run `graphify update .`, record graph limitations and verify its active paths.

**Gate P0:** inventory dispositions cover every old active subtree; one canonical
v1 header remains; relocated C/bridge tests pass; supported commands/CI use the new
layout; evidence hashes are unchanged; no user changes are lost; runtime behavior
and protocol bytes have not been intentionally changed.

## 7. Architecture and shared contracts

```text
TOML + target/profile catalog -> host validation/generator -> C bindings/config
                                                         -> build manifest
Application + FreeRTOS adapter -> bounded recorder -> frame/transport state machine
                                |                        |
                                +-> optional health      +-> UART / RTT / SPI / uplink
                                +-> flight history                |
                                +-> retained panic record         v
                                                            capture/decoder
                                                       report + optional Perfetto
```

### 7.1 Public SDK contract

Use `rtostwin/...` public headers with C++ linkage guards; keep internal kernel and
vendor types out of them. The new API has its own ABI version. The old no-argument
lifecycle API remains a separate v1 compatibility target during migration; never
link both implementations into one firmware image under identical symbol names.

Required entry points:

```c
rtostwin_status_t rtostwin_init(const rtostwin_config_t *config);
rtostwin_status_t rtostwin_start(void);
rtostwin_status_t rtostwin_stop(void);
rtostwin_status_t rtostwin_record(uint16_t id, uint32_t arg0, uint32_t arg1);
rtostwin_status_t rtostwin_record_isr(uint16_t id, uint32_t arg0, uint32_t arg1);
rtostwin_poll_result_t rtostwin_poll(uint16_t max_records);
rtostwin_status_t rtostwin_trigger(uint32_t reason, uint16_t post_records);
void rtostwin_tx_complete(bool success);
void rtostwin_get_stats(rtostwin_stats_t *out);
```

The public type contract includes config fields `abi_version`, `struct_size`,
`config_fingerprint` and `enabled_categories`; capacities remain compile-time.
Poll results contain `records_processed`, `bytes_submitted` and `status`. Add
`rtostwin_clock_discontinuity(uint32_t frequency_hz, uint32_t reason)` returning
status to announce timebase/epoch breaks. Section A7 defines `rtostwin_rearm` and
panic APIs; A4 adapter integration defines ISR entry/exit wrappers.

Define status values `OK`, `INVALID`, `NOT_READY`, `BUSY`, `FULL`, `UNSUPPORTED` and
`CONFIG_MISMATCH`. `init` validates ABI/structure size and compiled configuration
fingerprint. `poll` reports records processed, bytes accepted by transport and
status; it is task-context only, processes at most its argument, submits at most
one frame per call and never waits. `stop` stops new recording; it reports BUSY
until an in-flight transfer completes or the backend confirms cancellation.
Reinitializing storage while DMA owns it is forbidden. Stats return one coherent
snapshot with separate recorder, transport and decoder loss meanings.

### 7.2 Port contract

Required link-time functions (a generated binding implements these):

```c
uint64_t rtostwin_port_time_now(void);
uint32_t rtostwin_port_lock(void);
void rtostwin_port_unlock(uint32_t saved_state);
rtostwin_status_t rtostwin_port_tx_start(const uint8_t *data, size_t length);
```

The clock has declared frequency, resolution, sleep/clock-change behavior and
epoch. A 32-bit physical counter requires a proven extension/overflow mechanism
or a documented servicing interval; silence over multiple wraps cannot be decoded
as precise elapsed time. Epoch changes are explicit. The port must make 64-bit
reads coherent on a 32-bit core. Time-read and locking costs count in benchmarks.

Initial single-core locking uses a short PRIMASK save/restore region through
portable Cortex-M support. It must restore the caller's mask, support nested IRQ
callers and contain only bounded fixed-record work. NMI/fault writers use a
separate panic mechanism. Do not advertise lock-free operation. Optional faster
locking requires its own correctness argument and measurements.

`tx_start` returns OK only when the backend owns the immutable span until exactly
one completion/error notification. BUSY takes no ownership. ERROR/unsupported
behavior is explicit. A backend must not callback success merely for queueing
unless its ownership contract guarantees safe reuse. A synchronous copied
backend may complete synchronously; test reentrancy of that completion path.

### 7.3 Recorder, transport and wire contracts

- Start with fixed 24-byte logical event slots: timestamp u64, record sequence
  u32, event ID u16, flags u16, arg0 u32, arg1 u32. Serialize fields explicitly;
  never send a native C struct. Event IDs and argument semantics are versioned.
- Default streaming overflow drops the newest event and increments a saturating
  loss counter. Flight mode overwrites oldest pre-trigger history, counts that
  separately, then preserves the configured trigger window.
- Transport buffers follow FREE -> BUILDING -> READY -> IN_FLIGHT -> FREE.
  BUSY retains READY bytes and sequence. Failed transfers count affected data;
  no mutation/reuse occurs before completion or confirmed cancellation.
- Keep v1 framing byte-for-byte and restrict its delta-capable task limit to 15
  with an explicit configuration error above that limit. Do not silently drop
  the sixteenth task. New protocol task identifiers are not four-bit indexes.
  Readers must still accept valid historical 16-task keyframes; the new emitter
  configuration limit does not retroactively invalidate old v1 captures.
- Define v2 before implementing its parser: distinct sync `AA 56`, version 2,
  24-byte little-endian header: sync[2], version u8, type u8, flags u8, header_len
  u8, payload_len u16, session_id u32, frame_sequence u32, timestamp u64; followed
  by payload and CRC16-CCITT-FALSE over version through payload. Unsupported
  flags/header lengths and oversized payloads are rejected before allocation.
- New v2 types are SESSION=1, METADATA=2, EVENTS=3, HEALTH=4, LOSS=5, TRIGGER=6,
  PANIC=7. Write exact payload schemas and independent golden byte vectors in
  `docs/protocol/v2.md` before producer/decoder code. No unversioned changes after
  that task passes. Multi-frame metadata/health uses transaction IDs, chunk
  index/count and atomic apply only after complete validated reassembly.
- EVENTS payload starts with event_count u16 and record_schema u16, followed by
  event_count explicitly serialized 24-byte events. Schema 1 is the slot layout
  above. A 128-byte frame holds four events: 24 + 4 + 96 + 2 = 126 bytes.
- Session metadata distinguishes clock epoch, task/object ID generation, firmware
  build ID, SDK/configuration ID and capabilities. Session IDs are not security
  identities or a global uniqueness guarantee. A session start, transport
  reconnect, detected reset or incompatible metadata clears derived host state.
- Any missing event range is visible. Derived scheduling/CPU intervals spanning
  loss or a clock discontinuity become unknown, not plausible-looking estimates.
- Replay session/build/clock metadata and the full object map periodically, with
  a default 1-second interval. Under a healthy receiver, stable topology and a
  declared sufficient poll/bandwidth budget, late join or reconnect must recover
  a complete baseline within 2 seconds without resetting firmware. Same-session
  replay is idempotent; only a new session/epoch or explicit reset clears current
  intervals. Missing metadata chunks cannot partially replace the old map.
  Configuration validation must reject an advertised recovery bound that cannot
  fit the declared metadata size, poll schedule and transport service capacity.
- Recorder drops, overwritten history, failed transfers, CRC failures, missing
  frames and decoder semantic failures remain separate counters.

## 8. Functional requirements and acceptance by addition

### A1 — correctness before expansion

**Requirements A1.1–A1.6**

1. Replace idle-hook invocation ratios with elapsed-time/runtime-counter
   accounting. Report idle, task and ISR accounting semantics explicitly. Task
   interval shares use counter differences and stable identity/generation;
   missing samples, task turnover and counter wrap cannot produce invented rates.
2. Implement immutable transfer ownership and backpressure tests. No stopped or
   failed transfer releases a buffer before the driver confirms it is safe.
3. Commit encoder history only for an accepted queued frame. Since accepted
   transmission is not confirmed host delivery, sequence gaps invalidate host
   delta state until a complete keyframe arrives. Suppressed unchanged snapshots
   do not consume a transmitted-frame sequence number.
4. Reject malformed or oversized frames before state changes; apply payloads
   atomically. Reject duplicate/unknown field tags and unsupported task capacity.
5. Separate loss quantities and reconnect/session lifecycle; remove stale task
   state and labels from current-state output while retaining historical reports.
6. Correct audits/CI after migration, including the real lifecycle source and
   linked objects. A grep-only allocation audit is supplemental evidence.

**Acceptance:** known-load idle/CPU test, task create/delete/wrap fixtures, DMA
completion/busy/error/cancel scenarios, dropped-delta/keyframe recovery, malformed
payload fuzz/replay and all existing suites pass. Hardware results are separate
from host mocks. Legacy v1 golden packets remain unchanged.

### A2 — portable SDK and integration

**Requirements A2.1–A2.5**

- Build the core without vendor or FreeRTOS headers; adapters compile against
  the application's actual kernel/configuration. Public types expose neither
  private TCB layouts nor vendor HAL handles.
- Implement the API and port contracts in section 7, including disabled mode,
  configuration mismatch errors, lifecycle idempotence and safe stop behavior.
- Ship explicit clock/locking capability declarations and a manual application
  port. Missing required functions are link/build errors, not weak success stubs.
- Provide versioned FreeRTOS hook integration and application-hook chaining
  instructions. Do not replace an application's idle/overflow hooks silently.
- Provide full reference firmware sources, startup/linker configuration,
  dependency versions/licenses and command-line builds. User-owned configuration
  is outside generated/vendor source.

**Acceptance:** host core tests use fake ports; all seven initial Cortex-M targets
compile; a no-DWT M0+ port and the F401 hardware path pass their required tests.
An unrelated application integrates through the documented API without editing
core source. Compile-only results never count as hardware validation.

### A3 — CLI builds and distribution

Required completed CLI surface:

```text
rtostwin configure --interactive --output rtostwin.toml
rtostwin validate --config rtostwin.toml [--json]
rtostwin generate --config rtostwin.toml --output build/generated
rtostwin build --config rtostwin.toml --output build/sdk
rtostwin inspect --artifact build/sdk/manifest.json
rtostwin capture --config rtostwin.toml --output capture.rtostwin
rtostwin decode capture.rtostwin --elf firmware.elf --output decoded.json
rtostwin report decoded.json --output report.md
rtostwin export-perfetto decoded.json --output trace.json
rtostwin doctor --config rtostwin.toml
```

`configure` and `generate` are completed under A8; A3 establishes packaging,
validation, build/inspect/doctor and the shared configuration model. Capture and
analysis are completed under A6/A7. Do not advertise a command as working before
its owner task passes.

Build output includes the target archive, installed public headers, matching
configuration, manifest, license notices and resource report. The manifest records
SDK/config versions, normalized configuration digest, exact compiler/flags,
CPU/FPU/ABI, kernel headers/config digest, port/backend version and dependency
provenance. SDK artifact identity is distinct from the final firmware ELF ID.

Commands use argument arrays rather than shell-built strings. Paths containing
spaces work on Windows and Linux. Missing tools, incompatible ABI/configuration,
unknown properties and unsupported combinations return actionable errors and
nonzero exit status. After provisioning dependencies, repeated builds/generation
are offline. Functional generated files match for identical pinned inputs;
timestamps and absolute local paths do not pollute deterministic content hashes.

**Acceptance:** clean-install CLI smoke tests, Windows/Linux path tests, repeated
generation comparison, mismatched ABI/configuration rejection, source-versus-
archive example comparison and an offline clean-build exercise pass. Validate
linked firmware sizes; archive bytes alone are not a memory measurement.

### A4 — event recording and timestamp correctness

Record application events, task switches/create/delete, interrupt entry/exit and
selected mutex/queue synchronization. Explicitly list unsupported FreeRTOS event
families rather than implying complete kernel coverage. Stable object IDs include
generation so reused handles do not merge unrelated task lifetimes.

Use one bounded single-core multi-context recorder protected by the documented
short critical region. Publish only complete records. No transport calls, string
copying, table scans, heap calls, expensive counter division or task enumeration
occur in the hook. Registration/metadata work happens outside the fast path.

Use the same clock for related event intervals. Test counter extension, nested
interrupts, existing interrupt masks, reset/epoch changes and tickless sleep.
When the port cannot maintain time across sleep/clock changes, emit a discontinuity
and mark affected intervals unknown. Do not silently appropriate SysTick.

**Acceptance:** injected preemption at reservation/publication boundaries never
exposes a torn record; recursive interrupt-mask restoration is correct; sequence
and loss counters are exact; task-handle reuse and timestamp discontinuity tests
pass; hardware event timing agrees with GPIO/logic-analyzer measurements within
the declared resolution and measured instrumentation delay.

### A5 — resource profiles and scheduling

| Profile | Required behavior |
|---|---|
| disabled | Recording macros do not evaluate arguments; no recorder/worker sections survive linking |
| minimal | Application events, 16 event slots, two 128-byte transport buffers, no task dictionary/health/panic storage and no worker |
| health | Configurable low-rate health; expensive enumeration/watermark sampling independently enabled and scheduled |
| trace | Selected task/ISR/resource events, configured dictionary/ring limits, streaming mode |
| flight | Overwriting pre-trigger ring followed by bounded post-trigger/frozen evidence and optional retained panic record |

All sizes and enabled capabilities are compile-time controlled. The optional
worker calls the same bounded poll API and uses caller-provided task/control/stack
storage. Changing sampling rate does not silently change the scheduling priority.
Startup hooks and background work are visible in the resource report.

Public disabled-mode macros provide argument-eliding zero-cost instrumentation.
Direct function-call arguments still follow C evaluation rules; do not promise
that an expression with side effects disappears from an ordinary function call.

**Acceptance:** symbol/section and allocation-interposition checks prove disabled
and minimal behavior; configured capacity boundaries return explicit errors;
optional worker startup fails clearly when static allocation support is absent;
link/RAM reports include all selected buffers, `.noinit`, task stacks and added
RTOS features, with incremental caller-stack use measured separately.

### A6 — transports, capture and application uplinks

- UART: nonblocking transfer, stable buffer lifetime, completion/error/cancel
  forwarding, explicit exclusive/shared ownership. DMA is used where supported;
  interrupt-driven operation is allowed with separate performance evidence.
- RTT: a selectable adapter with explicit nonblocking-full behavior and host
  capture instructions. Preserve third-party notices and license provenance;
  do not imply the adapter includes debug-probe hardware or commercial viewers.
- SPI: implement the full MCU-to-peer recording path. Initial reference mode is
  MCU controller, dedicated chip-select and a documented length/framing protocol
  to a second-board receiver. Record peer firmware and wiring; target mode is
  outside initial support. Do not call a peripheral transmit stub a working port.
  Specify peer readiness/backpressure, bounded timeout/error behavior and loss
  visibility. An unready/full peer returns BUSY before transfer where possible;
  failures after acceptance are surfaced. Test full, unready and interrupted peer
  transfers rather than treating completed MCU DMA as proof of host receipt.
- Application uplink: expose bounded opaque frame/chunk submission to the
  application's existing connection/gateway; demonstrate using a fake/loopback
  adapter and a disconnected/slow receiver. It does not implement Wi-Fi/LTE/OTA.

All backends satisfy the same acceptance/ownership contract. A stalled receiver
does not stall an application hook; retry/drop rules and counters are observable.
Use one backend per build initially. The CLI can capture serial/file/stdin and
decode captures from each backend; a transport-specific adapter can supply files
without pretending every debug probe has the same host API.

**Acceptance:** shared backend conformance suite, a real UART capture, a real RTT
capture where probe access exists, and a real SPI peer capture pass. RTT/SPI
hardware results remain pending if equipment is absent; A6 is not fully closed
with mocks alone. Test synchronous callback, BUSY, error, disconnect, cancel and
reconnect without reused DMA bytes or host stream corruption.

### A7 — flight recorder, crash evidence and analysis

Flight mode uses a history ring that normal polling does not consume before a
trigger. `post_records` excludes the trigger record and must be <= capacity - 1;
the retained pre-trigger capacity is therefore capacity - post_records - 1.
After the post window, freeze the ring. Export frozen data without destroying it;
an explicit `rtostwin_rearm(void)` operation resets capture only after safe
transfer completion. Streaming and retained-history modes have distinct
semantics; one consuming ring is not advertised as retaining exported history.

Use a separate bounded panic slot for fault contexts; it never takes the normal
recorder lock or calls RTOS/transport/formatting routines. Provide
`rtostwin_panic_capture(const rtostwin_fault_input_t *input)` and
`rtostwin_panic_read(rtostwin_panic_t *out)` with validity/integrity checks. Exact
record fields, limits and linker fragments are specified before coding in the
owning task. Capture is best effort when the stack or memory is damaged.

The first retention backend is validated retained RAM across supported warm
resets. Startup/linker configuration must exclude the slot from zeroing. Use a
commit marker and checksum to reject interrupted/corrupt writes. Power-loss
retention and flash programming in a fault handler are not initial guarantees.
Core-specific fault registers and exception/FPU frames are capability-gated;
validate stack-frame bounds before reading. M0+ does not inherit M4 fault registers.
Applications explicitly connect their exception/reset handlers; do not seize them.

Record firmware build ID and capabilities. Resolve addresses only against a
matching ELF GNU build ID (or an equally explicit application-provided identity).
Without a match, show raw addresses and a clear unverified-symbol warning.
Backtraces are best effort; no universal unwinding claim. Emit CLI human/JSON
reports, and export supported events to Perfetto with documented mapping limits.

**Acceptance:** three diagnostic cases show contention/priority inversion,
interrupt-driven deadline interference and a fault/watchdog reset. Each includes
reproduction, raw capture, exact firmware/config/ELF ID, independent timing or
fault evidence, explanation, fix and before/after result. Corrupt retained data,
truncated exports and mismatched ELF tests fail safely. At least one real warm
reset recovers a valid record; cold power-loss limitations are documented.

### A8 — declarative hardware-definition generator

Configuration separates target/toolchain, recorder policy and hardware resources.
Select a functional clock/transport capability before asking for an instance.
The schema identifies exact device/package or a custom port, backend/version,
ownership and validation coverage. Backend-specific fields are namespaced.

Required resource data, where relevant: peripheral instance, pin function,
source clock/rate, prescaler/counter width, UART mode/baud, SPI role/peer/framing,
DMA request/channel/memory constraints, callbacks and interrupt priorities.
Application bindings may use named application functions/handles. They do not
prove the hardware is initialized as declared; doctor/runtime checks distinguish
readback-verified data from user assertions.

Default mode generates bindings to application-owned initialized resources.
Opt-in owned mode generates initialization only for a reviewed supported
device/backend. Neither mode silently changes system clocks, SysTick, startup
vectors or another driver's callbacks. Declared shared resources need an explicit
arbiter/framing strategy; otherwise generation rejects the conflict.

Validate schema/types/unknown fields, device capability, known pin/package/clock/
DMA routes and declared reservations as coverage permits. Do not claim discovery
of undeclared resource use. Unknown targets receive a custom-port template and
an explicit unvalidated status; required unimplemented bindings fail compilation
or linking. Never guess register addresses or enable a backend by name alone.

Generated configuration, header/source, integration instructions and manifest
are deterministic, inspectable and isolated from user source. Regeneration owns
only generated files recorded by its manifest; do not delete unrelated output
files or overwrite application source. Host paths with spaces, invalid C
identifiers, missing templates and incompatible profile versions are tested.
Only selected backends and resources enter firmware; configuration catalogs and
parsers remain on the host.

**Acceptance:** valid application-owned and owned-resource examples generate,
compile and run on supported profiles; invalid pin/DMA/ownership settings are
rejected with field-level messages; custom-port gaps fail honestly; regeneration
is deterministic and preserves user files; generated hardware paths pass the same
port conformance suite as handwritten paths.

## 9. Performance and memory requirements

No universal CPU percentage or byte count applies to every MCU, toolchain,
transport and feature set. The following are **initial engineering targets** for
a defined minimal reference workload, not results or promises already achieved.
Measure early; if a target fails, optimize or propose a documented requirement
revision with evidence. Never silently relax it or mark it passed.

| Reference minimal target | Initial release target |
|---|---|
| Board/build | F401RE at 84 MHz, pinned GNU toolchain, size-optimized release, application-owned UART 921600 8N1 |
| Workload | 1,000 application events/s, two u32 arguments/event, no task dictionary, health, panic or worker; draining from an existing task at least every 2 ms |
| Ring / transport storage | 16 x 24-byte slots; two 128-byte frame buffers |
| Linked flash increase | <= 6 KiB, including newly required runtime/library code |
| Static/retained RAM increase | <= 1 KiB, including recorder/transport/control storage |
| Additional caller stack | <= 256 B measured for the enabled API/drain path; report separately from static RAM |
| Total accounted incremental RAM | <= 1,280 B for this workload; no hidden extra task or heap allocation |
| CPU | <= 1% aggregate SDK CPU under the stated workload, including drain/CRC/SDK interrupt work |
| Ordinary recorder interrupt-masked interval | Maximum observed <= 2 us on this reference; report test coverage, not a formal WCET proof |
| Disabled macro build | 0 linked SDK recorder/worker bytes and no evaluation of recording-macro arguments |

The nominal workload gate runs for at least 60 seconds after metadata/session
establishment. It requires 60,000 generated events at the stated rate, zero
recorder/transport loss and complete host reconstruction after final draining.
Measure setup separately; do not meet CPU targets by filtering or dropping these
events. The event generator and poll scheduling jitter are part of the report.

Also measure 10,000 events/s, receiver stalls, minimum/maximum capacities and
second-vendor operation. These characterize limits; do not require impossible
lossless streaming beyond transport capacity. RAM reports include compiler
padding, dictionaries, retained sections, optional stacks and relevant driver
increments. Timing reports state warm/cold/cache/debugger/optimization conditions.

For each profile, publish clock, event mix/rate, mean/distribution/observed max
record cost, interrupt-mask duration, drain cost, task latency/jitter, flash/RAM,
bandwidth, loss counters and test duration. Validate cycle instrumentation with
GPIO timing where practical and disclose the measurement overhead.

## 10. Test strategy and release gates

| Level | Required proof |
|---|---|
| Baseline/migration | Existing eight C suites and bridge suites; historical evidence hashes |
| Portable unit | Ring ownership, preemption simulation, masks, clock wrap/epochs, capacities, profiles, lifecycle |
| Protocol | Independent golden vectors, v1 compatibility, bounded fuzzing, CRC/length errors, atomic state/reassembly, loss/reset |
| CLI/generator | Schema errors, spaces/quoting, unknown targets, ABI mismatch, deterministic regeneration, offline build, preserved user files |
| Backend conformance | Async/sync completion, BUSY/error/cancel, stable bytes, disconnect and recovery |
| Cross-build | Core/adapters on documented CPU/ABI matrix, no vendor headers in core, no-DWT path |
| Hardware | F401 plus a second vendor, UART/RTT/SPI as available, nested IRQ timing, reset retention and diagnostic cases |
| Release | Clean-checkout example, source/archive integration equivalence, resource budgets, support matrix, raw evidence and user guide |

CI runs host C and Python tests, strict warnings, supported cross-builds,
configuration/generation checks and package smoke tests. Sanitizers/fuzzing run on
supported host toolchains as bounded separate jobs. Hardware runs are explicit,
reproducible manual/HIL gates; missing equipment never becomes a green mock pass.

Final product completion requires P0 and A1–A8 acceptance, both hardware vendors,
documented backend proof and the three diagnostic cases. Work may be delivered in
reviewable increments; unfinished gates stay unchecked. Retire compatibility
implementation only after a recorded migration path and equivalent proof exist.

## 11. Dependencies, risks and decisions

| Risk/dependency | Required response |
|---|---|
| Only Python and host GCC are currently detected; CMake/Ninja/cross compiler were not found | Provision exact documented dependencies during execution; do not claim cross builds now |
| External baseline firmware not present | Recover authorized sources or create a complete documented example; keep old evidence separate |
| Second board/probe/SPI receiver unavailable | Continue independent software work; list exact outstanding equipment/procedure and leave relevant hardware gates open |
| Scope grows toward a universal vendor HAL | Add reviewed adapters/profiles; do not substitute unconstrained driver generation |
| Tiny buffers lose history or bandwidth is insufficient | Expose filter/mode/capacity choices and exact loss; never block recording hooks |
| Clock changes, sleep, resets or metadata loss corrupt interpretation | Explicit epochs/session boundaries and unknown intervals; validated resynchronization |
| Fault handler faults again | Minimal capability-gated panic path, bounded accessible memory and corruption-safe recovery |
| Legacy/modern code drift | One compatibility target, shared independent wire fixtures and explicit retirement criteria |
| Historical plans/graphs contradict source/current direction | This PRD governs the redesign; source and fresh tests govern current behavior; refresh graph after changes |

## 12. Requirement traceability and execution records

Use the companion plan's task IDs. Maintain `docs/reports/portable-sdk-progress.md`
during execution with task status, commit if any, commands/results, hardware
build/config IDs, unresolved gates and next action. Update it after each accepted
increment so another chat can resume without reconstructing this conversation.

The plan must cover P0, A1–A8, the API/port/wire contracts, reference resource
targets, cross-vendor proof and the diagnostics. No task is complete merely
because its source exists. Host tests do not certify DMA, ISR timing or retention.

## 13. Sources and related documents

- [Accepted conversation requirements](../../design/RTOSTwin_Portable_SDK_Requirements.md)
- [Current architecture and evidence audit](../../reports/Architecture_Context_2026-11-06.md)
- [Historical repository cleanup proposal](2026-05-12-repo-structure-professionalization-design.md)
- [GCC ARM target/ABI options](https://gcc.gnu.org/onlinedocs/gcc/ARM-Options.html)
- [CMake cross-compilation](https://cmake.org/cmake/help/latest/manual/cmake-toolchains.7.html)
- [Arm GNU reference release](https://support.arm.com/documentation/109845/13-3-Rel1)
- [FreeRTOS task inspection contract](https://github.com/FreeRTOS/FreeRTOS-Kernel/blob/main/include/task.h)
- [Python 3.11 TOML support](https://peps.python.org/pep-0680/)
- [TI MSPM0 example inventory](https://software-dl.ti.com/msp430/esd/MSPM0-SDK/latest/docs/english/sdk_users_guide/doc_guide/doc_guide-srcs/examples_guide.html)
- [Zephyr declarative hardware bindings](https://docs.zephyrproject.org/latest/build/dts/bindings-intro.html)
- [CMSIS-Driver USART abstraction](https://arm-software.github.io/CMSIS_6/main/Driver/group__usart__interface__gr.html)
- [CMSIS-SVD scope](https://open-cmsis-pack.github.io/svd-spec/latest/index.html)

These establish constraints and prior art. They do not establish RTOSTwin's
performance, commercial uniqueness or an untested hardware support claim.

