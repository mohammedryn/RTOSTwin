# Portable SDK progress

> SDK execution was authorized after P0 approval on 2026-11-09. Work proceeds on `feat/portable-sdk` in focused local commits; see [commit_legder.md](../../commit_legder.md). The P0 sections below record the gate state before that authorization.

Updated 2026-11-14. P0 cleanup passed before SDK work began. Focused local implementation commits continue on `feat/portable-sdk`; nothing has been pushed or published.

New [guided project integration and terminal workspace](guided-integration-2026-11-14.md)
adds bounded CMake/PlatformIO discovery, reversible CMake application/F401 and
reviewed FreeRTOS scheduler integration, and guided/manual terminal workflows.
A generated F401 scheduler application decoded 48,460 events over 12 seconds
without diagnostics/gaps/device LOSS using explicitly disclosed 2 Mbaud and
64-record/512-byte/16-record-budget settings. Earlier overloaded runs are retained.
Automatic Teensy/PlatformIO integration remains unsupported. This host workflow
does not complete the CPU/resource or broader-device release gates below.

Latest continuation: [new F401 performance evidence](f401-sdk-performance-continuation-2026-11-13.md)
records three further SDK optimizations and a reproduced baseline. Nominal 1 ms
section sums fell from 3.01675% to 2.82706% FreeRTOS and 2.76669% to 2.57944%
bare metal; these remain partial accounting, and the under-1% target is unmet.
The changes add 148 flash bytes and no static RAM; CRC uses eight more saved-register
stack bytes, while the matched observed task extent remains 92/296 bytes.
New startup/MSP snapshots touched 136/152 bytes. The mask probe observed 421 cycles
(5.01 us), not a certified bound or proof of the 2 us goal. A normal 120-second
FreeRTOS capture decoded 121,366 events with no diagnostics/gaps/device LOSS;
bare-metal/overload boundary diagnostics are retained and investigated in the
report. Python 570/9 skipped, native 61/61, legacy 11/11 and bridge 79/79 passed.
Complete CPU/resource bounds, reset/capture handling and broader hardware gates
remain open. The older updates below retain their historical scope.

SDK optimization update: [the measurement report](f401-sdk-optimization-2026-11-13.md)
records CRC/encoding/no-copy changes, 20 bytes of linked bookkeeping RAM savings,
and the corrected direct-mode UART DMA underrun handling. Final nominal 1 ms
section sums are 3.016% FreeRTOS and 2.767% bare metal; the under-1% target is
unmet. A matched task-stack pair touched 92/296 bytes; full stack and mask bounds
remain open. Final normal-reference capture decoded 60,718 events with no CRC,
sequence gaps or device LOSS, plus one final partial-frame diagnostic. Failed
captures, overload recovery and all remaining hardware gates are retained in
the report. Final software checks: Python570passed/9skipped, CTest60/60,
legacy11/11, bridge79/79 and preservation checks passed.

Hardware update 2026-11-13: F401 UART FreeRTOS and a bare-metal measurement
example were flashed and captured via the CLI after correcting three startup
issues and a serial timeout regression. Short captures decoded events without
diagnostics; an initial 60-second run had one envelope diagnostic near capture
start and one frame-sequence discontinuity; a repeat after the deadline fix had
no observed diagnostics or sequence discontinuities. Optimized paired section measurements
and image sizes are recorded in [the F401 hardware report](f401-hardware-session-2026-11-13.md).
They do not yet satisfy the full hardware, CPU, stack or performance release gates.

| Task | Current status | Verification |
|---|---|---|
| P0-1/P0-2/P0-3 | Complete | Inventory, physical migration, preservation and baseline automation passed; historical details below |
| A1-1 MCU correctness | Software gate passed | 11/11 legacy suites; physical DMA/CPU validation remains open |
| A1-2 host recovery | Software gate passed after review correction | 79 bridge tests, frozen raw replay and production reconnect/fragmentation coverage |
| A1-3 audit attribution | Software gate passed after two review rounds | 26 resource tests including real Arm link/objdump; modern source coverage explicit; runtime interposition unmeasured |
| A2-1 API/lifecycle | Software gate passed | Configuration/ownership tests and C++ link smoke; separate modern target |
| A2-2 clock/ports | Software gate passed | Saved PRIMASK nesting, wrap/guard/epoch tests; M0+/M4 actual compiler probes |
| A2-3 kernel/reference builds | Compile/link and public event/poll integration passed | Actual FreeRTOS11.1.0; fresh F401 UART/SPI and MSPM0 SPI peer ELF builds; existing task records/services without a new telemetry task; physical backend gates remain open |
| A3-1 packaging | Local software gate passed | Seven core archives installed and external consumers linked; ABI/configuration rejection and deterministic archive checks passed |
| A3-2 CLI foundation | Local software gate passed after review corrections | Offline install, validate/doctor/build/inspect; actual repeat builds agree; output/input protection and Arm object attributes checked |
| A4-1 recorder | Local software gate passed | Fixed-slot task/ISR recording, overflow, queue model and 18 IRQ boundary cases; three real ASan/UBSan suites passed |
| A4-2 v2 protocol/recovery | Local codec/replay gate passed after review corrections | Frozen seven-type schemas/goldens, actual C-to-Python replay at frame54/128, epoch/context loss, atomic host recovery; service-budget configuration and hardware gates remain later work |
| A4-3 kernel events | Local software gate passed after review corrections | Bounded identities/maps, opt-in supported task/queue/mutex hooks, nested ordinary ISR events and conservative schedule reconstruction; pinned kernel compile and real C-to-host replay passed |
| A5-1 profiles | Local software gate passed for all five profiles | Disabled/minimal/health/trace/flight select real behavior/storage and guarded CLI packages; runtime resource certification remains open |
| A5-2 service/health | Local software gate passed after recovery review fixes | Bounded poll, opt-in static worker, independent health schedules, interval runtime and bounded static watermark source pass; no mandatory task or physical CPU/stack certification |
| A6-1 transfer/UART/capture | Local software gate passed after review fixes | Bounded capture, immutable core queue, F401 DMA quiescence/cancel/error tests and actual reference link pass; physical UART capture and performance remain open |
| A6-2 RTT/uplink | Local software gate passed | Copied/deferred token-checked uplink; dedicated nonblocking RTT; actual SEGGER host ring execution and seven Cortex-M links pass; physical probe/network evidence remains open |
| A6-3 SPI | Local software gate passed; two-board hardware gate open | F401 SPI2 interrupt controller (opt-in; UART stays default) and MSPM0G3507 bare-metal capture peer cross-build; focused SPI tests and full peer backpressure image build pass; no physical capture/analyzer evidence |
| A7-1 flight | Local software gate passed after failure-order review fix | Shared-ring11pre+trigger+4post window, immutable cursor, safe rearm, terminal/loss order, real C-to-host and guarded packages pass |
| A7-2 fault retention | Local software gate passed after package-inspection review fix | Bounded fault capture/read/clear, independently committed history, opt-in package identity and pinned startup/entry checks pass; physical reset, cache and runtime budgets remain open |
| A7-3 reports/diagnostics | Tooling and three native flows reviewed; physical diagnostic gate open | Bounded decode/report/Perfetto, matched/mismatched Arm ELF, contention/IRQ models and actual C panic-to-host chunks pass; physical before/after and fault/watchdog demonstrations remain open |
| A8-1 hardware validation | Local software gate passed after review fixes | Narrow cited profiles, strict complete extension, declared resource conflicts and canonical package inspection pass; installed venv/user wheel catalogs work; no live hardware proof |
| A8-2 binding generation | Local software gate passed after path-safety corrections | Deterministic application bindings, native conformance, pinned vendor-header compile/link, and populated/junction/build-tree refusal tests pass |
| A8-3 configuration/owned init | Local software gate passed | Guided interactive/noninteractive configuration and exact-grant owned initialization templates pass software checks; CLI does not scan application source or insert instrumentation calls |

Current software checkpoint (2026-11-12): full Python suite 563 passed/9 skipped; bridge tests 79/79; legacy C suites 11/11; host-debug CTest 59/59; focused SPI CTest 5/5; `tools/check_repository.py` passed. Fresh cross-builds linked F401 UART (text 15,600/data 16/BSS 5,048), F401 SPI (text 18,364/data 16/BSS 5,176), MSPM0 normal peer (text 6,776/data 0/BSS 2,376), and MSPM0 full-peer test image (text 6,460/data 0/BSS 2,376). These are build results, not measured execution or hardware proof. No two-board capture, logic-analyzer trace, physical timing/CPU/stack measurement, or generated-initializer hardware run has been performed. The reviewed profiles and board bindings remain device-specific; selecting a Cortex-M core does not establish support for every MCU in that core family. Users still place the SDK observation calls in their application code.


A1-1 now limits new delta emitters to 15 tasks, preserves accepted DMA bytes, commits encoder history and wire sequence only after acceptance, handles task generation reuse, and derives CPU from valid runtime intervals. Invalid/startup/reset observations are suppressed. See [implementation contracts](../protocol/v1-implementation.md) and [commit ledger](../../commit_legder.md). Host mocks do not prove physical DMA, clock accuracy or CPU overhead.

Latest combined checkpoint at5456db0 passed Python388 tests (one Windows directory-symlink privilege skip), CTest36/36 minimal,40/40 trace(mask15),12/12 disabled, seven actual Arm archive/install/consumer links, and eight Ubuntu22.04 WSL ASan/UBSan recorder/epoch/builder/protocol/poll suites. Application uplink and RTT integration subsequently passed39/39 minimal native suites. Actual SEGGER source executes the ring fixture on the host and links with the SDK/adapter for M0/M0+/M3/M4/M7/M23/M33 (8/8 cases); uplink also passes actual M0+ strict compilation. A separate metadata-boundary test covers symlink rejection. Actual pinned FreeRTOS tasks.c/queue.c compile with selected supported categories, and a C hook producer with a nonempty map decodes into the expected host schedule. These fixtures do not execute a kernel on hardware.

[Initial reference image hashes/build IDs](../../evidence/portable-sdk/builds/2026-11-09-a2-initial.json) record compile-only provenance and whole-image sizes; these include kernel/application/stacks and are not incremental SDK cost. [CLI repeat-build evidence](../../evidence/portable-sdk/builds/2026-11-09-a3-cli.json) records identical fresh plain/spaced package identities. [Protocol software evidence](../../evidence/portable-sdk/builds/2026-11-09-a4-protocol.json) records the declared UART service model and recovery results. These dated receipts describe their recorded commits, rather than every later source revision. The default modern allocation-source audit covers34files, including the FreeRTOS adapter, static worker, profile/shared-clock sources application uplink, RTT and modern F401 UART DMA, with zero call-like allocation findings. Linked/runtime evidence and future modules must be evaluated separately. Hardware captures, physical time accuracy, DMA, retention and numerical budgets remain open.

The public bounded [poll API](../guides/polling.md) drains events into owned frames with periodic metadata and never waits for a receiver. Bare-metal maps remain empty; an explicitly attached FreeRTOS provider publishes bounded unnamed identities. [FreeRTOS integration](../guides/freertos-integration.md) lists required trace-field ownership and supported/unsupported hook families. The CLI supplies package and capture commands, including health builds; hardware generation and the proposed source advisor are later work. [Runtime integration clarifications](../design/runtime-integration-clarifications.md) preserve the user's requirements from questions during the run.

The fresh controlled [profile verifier](../../tools/verify_profiles.py) links actual M0+/M4 synthetic consumers with16slots and two128-byte buffers: incremental flash5358/4906bytes respectively and static RAM968bytes each. It checks linked storage composition and explicit6144-byte flash/1024-byte static limits. Disabled macros pull in zero SDK bytes; whole-library disabled direct consumers link with no mutable SDK storage or port dependency. Trace capacity2 links a32-byte registry and26-byte map buffers. These are compiled fixture results, not release certification. A local union of mutually exclusive protocol temporaries reduced the M0+ preparation compiler frame200to152bytes (M4:144) without more static RAM. The corresponding partial nested poll/prepare/event/put64 sum fell296to248bytes; other port/library/interrupt costs and runtime high-water still require verification. Extra flash is24/28bytes, with one bounded additional ring peek per event frame. The256-byte measured caller-stack target remains open, as do physical interrupt-mask duration, CPU overhead and allocation interposition.

Stop/resume now announces a same-frequency observation epoch break, preserving queued records and accepted bytes. ISR nesting also resets at stop: unmatched exits after resume are rejected, and fresh pairs recover at observed depth one. Real C-to-host regressions prove the host leaves pause-spanning intervals unknown and recovers later observations. See [lifecycle semantics](../guides/polling.md).

The CLI now validates/builds/inspects disabled, minimal, health, trace and flight. Minimal rejects
capacities other than16/128 and non-application categories; trace supports configured
ring/frame sizes and1..32dictionary entries. Health and flight are implemented with their declared source/capture contracts. Default minimal fingerprints and prior schema1 minimal packages
remain compatible; current trace/disabled require complete generated guards and
normalized capacity metadata. See [profile policy](../guides/profiles.md).

The optional static worker is implemented with caller-owned TCB/stack, validated minimum depth, one bounded poll followed by a relative delay, and no heap fallback. It is never started automatically. Worker-enabled packages verify complete header/configuration contracts and a real defined Arm text symbol. Pinned-kernel static-on/off and linked-storage fixtures pass; runtime stack measurement remains open.

[Capture](../guides/capture.md) now supports bounded file/stdin and optional pyserial3.5 sources with exclusive new output bundles, exact raw bytes, hashes and streamed diagnostics. Windows binary/idle-pipe and real serial loopback tests pass; no physical COM capture was performed. The [application uplink](../guides/application-uplink.md) supports complete copies or token-checked deferred ownership without a network stack or extra task. Local acceptance does not establish host delivery.

Next work: retained panic/history and reports, SPI reference board bindings, then hardware configuration/generation. No unsupported feature is advertised as complete.

The common reference application now records event0x8000 once per iteration and
calls poll(4) every second iteration from its existing task. FULL/BUSY/UNSUPPORTED
remain visible in debugger status fields and SDK statistics without halting work.
Actual pinned F401 and MSPM0 images link (text/data/bss9476/16/5064 and9020/12/5040
bytes respectively); those whole-image sizes include the kernel/application/stacks.
The MSPM0 backend remains explicitly UNSUPPORTED until A6. Relative one-tick
delays give nominal spacing; hardware must establish rate, deadlines and overhead.
The [reference-service build receipt](../../evidence/portable-sdk/builds/2026-11-09-a4-reference-service.json)
records source/compiler/artifact hashes and GNU build IDs for this revision;
owned inputs remained stable during the final incremental builds.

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

The [RTT guide](../guides/rtt.md) specifies exclusive channel ownership, one-time configuration, no partial copy, dependency licensing and capture limitations. Seven CPU variants have compiled/link evidence; M55/M85 and every-vendor device bindings have not been checked. A core name does not identify peripheral clocks, pins or DMA routes.

The modern [F401 DMA backend](../guides/uart-dma.md) passed41/41 native suites and actual pinned reference linking, including delayed/stuck disable, late DMA errors and zero-byte cancel/error restart regressions. DMA-owned bytes are never released merely because a deadline expired. Updated whole-image text/data/bss are9940/16/5048 for F401 and9060/12/5040 for the common-service MSPM0 build; physical capture and numerical budgets remain open.

Health integration checkpoint (after b7628aa, with category-aware uplink test92c59d6): full Python408 passed/9 skipped; eight skipped optional RTT cases separately passed with the real pinned source, leaving one Windows directory-symlink privilege skip. Native minimal45/45, trace with health(mask31)53/53, health-only42 applicable tests passed (seven application-event suites explicitly disabled), disabled13/13, legacy11/11 and bridge79/79 passed. Seven actual Arm archive/install/consumer links, profile resource verifier and eight WSL ASan/UBSan suites passed. Graph/path/evidence checks cover394original paths,262immutable files and89active links. These are local results, not remote CI or hardware execution.

The health provider executes one optional bounded callback per nonzero poll, with independent runtime/enumeration/watermark schedules. FreeRTOS known-task/runtime reads are lifetime checked; optional static stack scans read at most64words per step, outside the SDK mask, and restart after context changes. Fresh complete SESSION/BUILD/MAP plus two compatible health anchors are required after loss. An actual old worker-v1 package from675f050 remained inspectable under the new canonical contract. See [health integration](../guides/freertos-integration.md#health-provider-and-static-stack-ranges).

Health adds optional storage and stack costs outside the minimal budget. At32objects the compiler object shows task cache1024bytes, runtime scratch768, IDs256 and encoded body536, plus configuration/scheduling state; the kernel provider has its own registration storage. Refreshed health service compiler frames are232bytes on M0+ and216 on M4, excluding called functions/interrupt frames and not measured high-water. Minimal remains5358/4906flash and968static bytes in the controlled M0+/M4 fixture. Physical timing, source accuracy, CPU/mask/stack budgets and board captures remain open.

Flight/SPI integration checkpoint at6edb961: Python430passed/1Windows directory-symlink privilege skip with actual RTT dependency enabled; minimal49/49native, trace+health57/57, disabled14/14, flight+health14/14 (11legacy+3flight), separate legacy11/11 and bridge79/79 passed. Seven actual default Arm archive/install/consumer links and eight baseline WSL ASan/UBSan suites pass. Flight-specific native cases pass for masks1/31 and capacity1, actual C-to-host5fixtures cover small frames/mixed epochs and failed-last-span loss ordering, seven full producer Arm links and flight ASan/UBSan pass. The controlled minimal5358/4906flash and968static bytes remain unchanged. A real preserved worker-v1 package is still accepted by the canonical-v4 inspector unchanged. Physical gates remain open.

[Flight capture](../guides/flight-recording.md) retains the existing ring, freezes an exact bounded window and exports without consuming it. A failed event/LOSS/terminal completion forces updated loss evidence and a fresh terminal before rearm; repeated failures may keep rearm BUSY. [SPI controller](../guides/spi-controller.md) and [peer core](../../examples/spi_receiver/README.md) use the frozen reserved-slot link, with actual raw-frame software replay. The peer is not yet complete board firmware, and compile/link or fake GPIOs are not physical capture evidence.

Analysis checkpoint at5a13cee: the full Python suite passed456tests with one Windows directory-symlink privilege skip, including actual pinned SEGGER source. Separate legacy11/11, bridge79/79, host-debug49/49 and repository preservation checks passed. The new analysis/symbol/report/Perfetto/command suite passed25tests after test repartition, including actual Arm ELF identity matching and mismatch rejection. The independent review's one capture-provenance finding was corrected by a fresh fixer and accepted on scoped re-review. Graph refresh covered269source files,1633nodes and3043edges. Later hardware-validation draft tests are separate from that456-test checkpoint.

The [offline analysis guide](../guides/offline-analysis.md) documents raw capture hashing, bounded deterministic recovery, unverified capture-source provenance, unsupported fault fields, and exclusive output files. Raw PC/LR remain visible when symbols are absent or incompatible. Perfetto output uses instant observations and independently rebased clock domains; it does not invent scheduler durations or cross-domain synchronization. No GUI, upload or physical timing result is implied. At that analysis checkpoint, the retained panic work had not yet been integrated.

Panic integration checkpoint at eb88158: all36files in the reviewed donor series match the integrated committed source. Root host-debug configure/build and58/58CTest passed; repository preservation checks cover394original paths,262immutable files and95active links. The independent review accepted retention/stack/history boundaries and found one package-completeness defect; the fix rejects rehashed archives missing public API or support objects (9package regressions,18existing flight/worker checks passed). The pinned CMSIS/startup/NOLOAD/entry suite passed10/10 in the donor. An independently compiled C body passed the current host validator and raw fault decoder. No physical fault/reset or automatic transport export is implied.

The [retention guide](../guides/panic-retention.md) explains application-owned vectors/emergency stack, explicit configuration and read-before-rearm flow. The panic slot is256retained bytes; full history is a separate44+40*N allocation plus ordinary state. Normal publication checks metadata and one slot with capacity-independent work; fault inline recovery checks at most four selected members. Full reads are linear and require serialization. These algorithmic bounds do not certify mask duration, CPU cost or measured stack. Application code owns normal storage/export of a validated body; the later diagnostic example demonstrates that flow with repository-private production C wire helpers.

A8-1 checkpoint at8f600d8: the [hardware schema guide](../guides/hardware-schema.md) and catalogs distinguish static capability checks, user assertions and unavailable physical checks. Existing configuration normalization/core fingerprint stays unchanged when the extension is absent. Real M4/M0+ extended and legacy packages have identical archive hashes/core fingerprints and different full artifact identities; both inspect. The covering configuration/inspection set passed125tests after three review findings were corrected. An actual wheel installed under an isolated user base outside the checkout loaded both profiles, imported without optional serial/scientific modules and inspected the preserved worker-v1 artifact unchanged. Separate venv catalog loading also passed. Generation and interactive/owned initialization are subsequent tasks; a valid resource grant alone does not initialize hardware.

Combined checkpoint at04e231f: full Python521passed/1Windows directory-symlink privilege skip, with actual pinned SEGGER source; separate legacy11/11 and bridge79/79 passed. Root host-debug58/58 and repository preservation checks also passed after panic integration. Graph refresh covers301source files,1798nodes and3399edges. The [three native diagnostic flows](../../examples/diagnostic_cases/README.md) are reviewed software demonstrations, not physical timing or reset proof. The fault flow emits six real C-produced v2 frames, retains one committed history record, rejects mismatched firmware reads without altering output, and rejects a lost final PANIC chunk. Its exact stream/body/source receipt is saved separately from the earlier contention/IRQ evidence. Final board, performance, generator/interactive workflow and whole-branch release gates remain open.
