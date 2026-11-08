# RTOSTwin architecture reading record

Reviewed on 2026-11-06 at `main`, HEAD `4751a49`.
This is an orientation record for subsequent architecture and pivot discussions,
not an approved redesign or a claim that every historical requirement is met.

**Current contribution ownership, clarified by the user on 2026-11-06:** the
user owns the overall project and the full embedded/firmware side, including the
MCU agent, protocol, integration, and validation. The user did not implement the
Python or dashboard side. Earlier RYN/VNV role assignments below are historical
and must not be used as the current contribution boundary. Resume wording may
describe the Python bridge and dashboards as system components, without
attributing their implementation to the user.

## Reading scope and evidence rules

The review covered the Graphify report and graph structure, active MCU and bridge
runtime sources, public API/configuration, agent and bridge tests, example apps,
dashboard queries, Docker/provisioning configuration, canonical protocol,
requirements/architecture documents, milestone and hardware reports, integration
guide, relevant implementation plans, ownership documents, historical audit,
selected study-guide sections, and architectural commit diffs.

All 30 locally available commits were inspected as a timeline; 29 are reachable
from the current HEAD. Key architectural changes were inspected beyond their
commit titles. No remote history was fetched. Historical duplicate sources and
learning material were sampled for context rather than treated as active code.
The external STM32CubeIDE firmware project was not independently rebuilt or
audited during this review.

Keep four kinds of evidence distinct:

1. The byte contract: [wire format](../wire_format_spec.md) and
   [canonical constants](../../agent/core/wire_format.h).
2. Actual software behavior: current sources under `vnv_final/` and fresh tests.
3. Hardware results: saved evidence for the specific external firmware build.
4. Intended behavior: PRD, plans, old role documents, reports, and study notes.

The PRD and reports contain both historical targets and later addenda. An old
unimplemented claim does not become true because a newer paragraph reports an
end-to-end demonstration. Conversely, old audit failures do not automatically
apply to the later validated implementation.

## Product and repository model

RTOSTwin observes FreeRTOS task, heap, stack, and runtime state and translates it
into standard host-side metrics. The current "twin" is a reconstructed live
state/dashboard view. The runtime contains no simulator, control channel,
actuation loop, scheduler event trace, or durable event-replay engine.

- `vnv_final/` is the active implementation root, despite its historical name.
- Root `agent/core/wire_format.h` remains an active dependency of that subtree.
- Root `docs/` holds protocol, architecture context, reports, and plans.
- `evidence/` holds saved proof, including raw telemetry and 97 soak snapshots.
- `archive/legacy/root-runtime-snapshot-2026-05-10/` preserves the old root stack.
- `archive/legacy/digitaltwin-main-nested/` contains an earlier duplicated tree.
- `roles/` and `log.md` explain historical ownership and problems; some paths
  and status statements there predate consolidation.

The supported hardware evidence is for `NUCLEO-F401RE`, firmware project
`RTOSTwinF401RE_clean`, USART2 DMA through ST-LINK VCP, observed as COM11.
ESP32-P4 and Teensy 4.1 remain planned; the ESP32 directory is a README placeholder.
Historical market/literature claims were read as project context and were not
independently revalidated as current market facts.

## Runtime architecture

```text
Application firmware + FreeRTOS
  -> rtostwin_init() / rtostwin_start()
  -> telemetry task
     -> snapshot_capture()
     -> encoder_encode()
     -> frame_packet()
     -> transport_send() -> STM32 UART DMA
  -> host serial stream / stdin
  -> PacketDecoder
  -> DeviceRegistry -> StateManager -> DeviceState
  -> OOMAnalyzer
  -> Prometheus gauges -> scrape -> Grafana
  -> optional OTLP observable gauges -> periodic HTTP export
```

### MCU responsibilities

| Surface | Actual responsibility and coupling |
|---|---|
| `agent/include/rtostwin.h` | Public init/start/stop/status/version API; disabled mode has inline no-op entry points. |
| `agent/rtostwin.c` | Singleton lifecycle, task creation, static snapshot/payload/frame buffers, complete telemetry loop. |
| `core/snapshot.c` | Calls FreeRTOS introspection and heap APIs, owns snapshot sequence, copies task records, derives CPU field. |
| `core/encoder.c` | Stateful comparison against the last encoded snapshot; emits absolute field patches or a complete keyframe. |
| `core/framer.c` | Explicit little-endian serialization, sync/header/CRC; receives sequence and timestamp from caller. |
| `core/transport.c` | Calls STM32 backend directly; counts failed DMA starts and returns immediately. |
| `hal/stm32/uart_dma.c` | Depends on STM32F4 HAL and application-owned global `huart2`. |
| `core/profiler.c`, `measurement.c` | DWT timing, min/max/mean statistics; profiler is coupled to the STM32 DWT layer. |
| `freertos/hooks.c` | Owns idle counters and stack-overflow hook; integration must coordinate application hook ownership. |

Current defaults are a 100 ms `vTaskDelay`, priority `tskIDLE_PRIORITY + 2`,
512 stack words, 512 payload bytes, 540 frame bytes, and profiling reports every
100 loops. Some architecture prose says priority +1; current config and code use
+2. The delay is relative to completion of work, so it does not enforce an exact
10 Hz release schedule. Disabling profiling reports does not remove all timing
calls from the loop.

Static working buffers avoid hot-path allocation. `rtostwin_start()` still calls
`xTaskCreate()`: startup task/stack allocation is distinct from hot-path allocation
and from static `.data + .bss` accounting. Disable mode compiles out public
lifecycle behavior; removing every separately compiled core object also depends
on build selection/linking.

### Protocol and state ownership

- Sync `AA 55`, version 1; types: delta 1, keyframe 2, reserved device-info 3.
- Header: 12 bytes, followed by payload and 2-byte CRC.
- CRC-16-CCITT-FALSE: polynomial `0x1021`, initial `0xFFFF`, no reflection/final XOR;
  covers version through payload, excluding sync. Standard vector is `0x29B1`.
- Snapshot-owned 16-bit sequence and raw 32-bit RTOS tick timestamp are passed to
  the framer. Keyframes repeat sequence/timestamp inside the payload.
- Keyframe payload is `16 + 24 * task_count` bytes; total frame is
  `30 + 24 * task_count`. Names occupy 16 wire bytes, at most 15 visible bytes.
- Delta tag: `(task_index << 4) | field_id`; high nibble F denotes system fields.
  Entries carry replacement values, not arithmetic increments.
- Keyframes occur initially, every 50 telemetry loops, and on task-count or
  indexed-name changes. At the nominal cadence the periodic interval is about 5 s.
- Host state is indexed by task position; there is no stable task handle/generation
  identifier on the wire. Renames/reordering therefore affect synchronization.
- Device identity comes from the bridge CLI/port, not an implemented device-info
  exchange. Tick frequency, runtime-counter units, boot/session ID, and stack-word
  size are not negotiated by the current protocol.

Changing the frozen header, tag meanings, or serialization requires an explicit
compatibility/versioning decision. Changing host-only analysis or internal module
organization does not inherently require changing the wire contract.

### Host behavior and deployment

`run_bridge()` opens one serial port or stdin, creates one decoder, registry,
OOM analyzer, Prometheus exporter, and optional OTLP exporter. It synchronously
reads 256-byte chunks. The registry can store multiple device states, but this
entry point is a single-stream, single-device process.

The decoder is a five-state byte parser. It validates protocol version and CRC,
then emits a packet containing raw payload bytes. Payload interpretation belongs
to `StateManager`. Deltas before the first accepted keyframe are ignored by that
manager, although packet bookkeeping and downstream export still occur.

OOM analysis uses host receive time, a 600-sample bounded window, and a 30-sample
minimum. Negative regression slope with R-squared >= 0.7 produces a positive
time-to-OOM. The rolling-minimum detector compares the first-half minimum to the
whole-window minimum against 10% of configured total heap. Results are `-1`
for stable/insufficient data and `-2` for a rolling-minimum alarm without a slope
projection. The main logger only warns on positive projections.

Prometheus serves eight metric families on port 8000. OTLP is disabled by default;
`RTOSTWIN_ENABLE_OTLP=1` enables periodic OTLP/HTTP export, default interval 30 s.
Docker Compose runs Prometheus and Grafana, not the bridge or an OTLP collector.
Prometheus scrapes `host.docker.internal:8000` every 5 s. Grafana is configured
for anonymous local administration. Its six provisioned panels query CPU, heap,
OOM, task CPU share, stack watermark, and packet loss. The dashboard copies are
identical. The device template variable is present but its panel queries do not
filter on that variable.

The newer experimental semantic proposal is
`vnv_final/semantic-conventions/rtos_metrics.md`. It proposes `device.id`,
`task.name`, and one-hot state points, while implementation attributes remain
`device_id` / `task_name`. The root semantic draft is older and differs. Formal
external submission/acceptance was not verified.

## Architectural distinctions that matter for a pivot

These are source observations and evidence limits, not implemented fixes.

| Area | Current behavior / consequence |
|---|---|
| Overall CPU meaning | The idle hook increments both counters, and capture resets only the idle numerator while retaining the denominator. This does not establish a valid elapsed-total versus idle-time measurement. Stable transport of CPU=100% does not validate load accuracy. |
| Per-task CPU meaning | Both exporters divide cumulative runtime by the sum of current tasks' cumulative runtimes; this is a cumulative share, not a recent-window CPU rate. Counter wrap and task turnover matter. |
| Task capacity | Keyframes allow 16 tasks; the encoder stops task deltas at index 15 because F is reserved. Task index 15 is only refreshed by keyframes. |
| Delta recovery | Encoder history advances before transmission success. Host state is not invalidated on a sequence gap. A missed changed field may remain stale until another update or keyframe. |
| DMA ownership | A single static frame buffer is rewritten before transport checks readiness. Static lifetime alone does not prevent modifying bytes an in-flight DMA transfer still owns. No host unit test proves DMA safety. |
| Loss metric | Decoder counts gap events, not missing-packet quantity. Exported drop ratio uses manager drop count / received packet count. CRC failures and MCU transport drops are not comprehensively propagated into that number; suppressed unchanged snapshots can also create sequence gaps. |
| Parser boundary | Decoder does not enforce the canonical maximum packet size. Delta parsing can stop after partially applying a malformed payload and does not enforce duplicate-field prohibitions. CRC validity is separate from semantic validity. |
| Device lifecycle | Offline-purge helper exists but the main loop does not call it. There is no implemented reconnect loop, session reset, or complete exporter cleanup on device/task disappearance. |
| Multi-device scale | Registry and exporter dictionaries support labels, but transport discovery, independent decoders, per-device analyzers, lifecycle isolation, and shared endpoint ownership are not implemented by `run_bridge()`. |
| Export semantics | Prometheus task state is one-hot; OTLP task state is a numeric enum. Prometheus retains labels for removed tasks. The negative OOM sentinels need explicit dashboard interpretation. |
| Portability | Transport directly names STM32 functions; profiler directly uses ARM DWT; stack conversion is hardcoded as words * 4. The HAL folder is not yet a fully injected platform boundary. |
| Measurement tooling | No-allocation audit still lists `main.c`, after the loop moved to `rtostwin.c`. RAM parser lists `telemetry_agent.o`, not `rtostwin.o`. Current packaging needs fresh attribution before inheriting old measurements. |
| Automation | Root CI references removed root `bridge/` / runtime paths and `digitaltwin-main`. The nested workflow also contains root-relative assumptions and incomplete C link commands. Local passing tests do not prove active remote CI is healthy. |
| Mock fidelity | Mock emits keyframes every cycle, not realistic delta/loss behavior. Leak mode subtracts 10 bytes per 0.1 s iteration, approximately 100 B/s despite help text describing 10 B/s. |
| Bandwidth rationale | At 16 tasks, 414-byte full frames at 10 Hz consume about 35.94% of 115200 8N1 capacity. Deltas save bandwidth, but these numbers alone do not prove full snapshots are impossible at this baseline rate. |

Primary source anchors for these observations:
`vnv_final/agent/core/{snapshot,encoder,transport}.c`,
`vnv_final/agent/freertos/hooks.c`, `vnv_final/agent/rtostwin.c`,
`vnv_final/agent/hal/stm32/uart_dma.c`,
`vnv_final/bridge/{decoder,state_manager,main,prometheus_exporter,otlp_exporter,oom_analyzer,mock_device}.py`,
`tools/stm32/`, and both workflow files.

## How the architecture arrived here

| Date / commit | Architectural significance |
|---|---|
| Feb 18-21, `96933b5` through `c7d0708` | Embedded-C foundations and learning roadmap. |
| Mar 1-2, `d2bbdf7`, `c800ee3` | Product framing, three-layer architecture, technical specifications and task queue. |
| Mar 9, `06be25f` | RYN/VNV responsibility split and integration contracts. RYN: protocol, snapshot/profiler, decoder, analysis; VNV: encoder/framer/transport and host plumbing. |
| May 2-4, `811f99e`, `98d5eda`, `1530784`, `0958510` | Observability provisioning, frozen v1 contract, golden vectors, aligned constants. |
| May 4, `8602197`, `88cfd9f`, cleanup commits | Separate VNV release/import explains the `vnv_final/` subtree and earlier duplication. |
| May 4, `b5e5de3` | Large alignment of VNV encoder, framer, mock, decoder, and state manager to root v1 truth; duplicate protocol files removed. |
| May 9, `4193cfc` | Reproducible mock-to-metrics bridge, isolated Prometheus registry, smoke and reconstruction tests, explicit OTLP opt-in. |
| May 10, `e524ad0` | Old root runtime archived, VNV promoted, hardware validation recorded; identical-time OOM regression guard added. |
| May 10-11, `7d7fdf2`, `e86107b` | STM32 closure criteria, cycle statistics, allocation audit and RAM tooling. |
| May 14, `aa654cb` | Despite its hero-image title, this commit also adds the embeddable lifecycle API, config headers, tests, integration guide, and expanded validation evidence. |
| May 14, `89257c2`, `4751a49` | Evidence-link and README presentation changes; current HEAD. |

## Verification and hardware evidence boundary

Fresh local checks during this review:

- `python -m pytest vnv_final/bridge/tests -q -p no:cacheprovider`:
  **15 passed in 16.16 s**.
- Eight C test executables compiled with `gcc -std=c99 -Wall -Wextra -Werror`
  and ran with exit code 0: CRC, framer, encoder, profiler, measurement,
  snapshot, disabled API, and lifecycle API. Temporary executables are under
  `tmp/architecture-review-2026-11-06/`.

The snapshot tests use mocked counters and do not establish real idle-hook CPU
measurement correctness. Lifecycle tests mock the data path. Bridge smoke tests
use a recording exporter, not a real OTLP collector. These tests are valuable
software checks but are not full firmware, DMA, fault-recovery, or fleet tests.

Historical STM32 evidence, read directly and cross-checked:

- Recorded cadence: 600 packets / 63 s = **9.52 Hz**.
- Recorded mean full telemetry cycle: 72,987 cycles / 84 MHz = **868.9 us**,
  corresponding to **0.869%** at nominal 10 Hz.
- Snapshot mean: 58,998 / 84 = **702.36 us**; recorded snapshot maximum:
  70,770 / 84 = **842.5 us**. Saved full-cycle maxima reach **1,176.39 us**.
  These observations exceed the original **150 us WCET** target. The mean
  overhead pass and original WCET gate must remain separate.
- Recorded agent static RAM: **2,543 bytes**, attributed to the then-tested
  objects. This excludes startup task/stack allocations and is not a fresh
  measurement of the later packaging.
- Soak metadata: **2026-05-12 03:06:58 to 11:12:40**, **8 h 5 m 42 s**.
- All **97** saved metric snapshots have heap free and minimum-ever **12,568 B**,
  OOM projection **-1**, packet-loss ratio **0**, and overall CPU ratio **1**.
- All **2,804** saved bridge-log entries have `drops=0`, `seq_gaps=0`; the last
  recorded packet total is **280,222**.
- Saved mock, real-board, and leak OTLP collector outputs contain all eight
  expected metric names. OOM OTLP proof is in `terminal1txt`; the separately named
  `05_mock_leak_otlp_collector.txt` only records a later collector-log failure.
- Replaying the separate **8,467-byte profiler binary capture** through the
  current decoder yields **240 accepted packets** (235 deltas, 5 keyframes),
  **1 CRC rejection**, and **1 sequence-gap event**. The rejected frame does not
  contain an ASCII profiler marker. Cause was not established. This is a
  different capture from the clean soak and must not be merged with its result.

Evidence sources: [Objective 1 report](Objective_1_STM32_Validation_Report.md),
[hardware report](../../vnv_final/docs/reports/hardware_validation_2026-05-10.md),
[completion boundary](../../vnv_final/docs/vnv_repo_completion_status.md), and
[`evidence/`](../../evidence/).

## Graphify interpretation

The report dated 2026-09-01 lists **529 nodes**, **775 edges**, and **38
communities**. Raw JSON has the same node/edge totals but **88 distinct community
IDs**. Edge confidence counts are **677 EXTRACTED** and **98 INFERRED**.

There are **327 active-subtree nodes**, **112 archive nodes**, and **90 other
nodes**. **37 nodes reference missing source paths**, including removed root
runtime files and `vnv_final/agent/core/wire_format.h`. The graph contains 431
code nodes and 98 rationale nodes; it is not a complete model of the design docs.
There is no `graphify-out/wiki/index.md`; root `wiki/` only contains Obsidian config.

Useful areas: bridge orchestration/registry/exporters (community 0), agent
lifecycle/measurement (1), decoded state (2), parser (3), OOM (4), framing (5),
encoding (6), profiling (7), snapshots (8), mock (9), OTLP (10), transport (13),
disabled API (18), and hooks/DWT (22/23).

Graph queries/explanations and a shortest-path lookup were exercised. Duplicate
symbol names can resolve to archived implementations or mocks: the queried
snapshot-to-encoder path passed through a lifecycle test file. Some inferred
edges refer to removed functions such as `framer_reset_sequence()`. The graph is
a navigation aid; source provenance must accompany any architectural conclusion.
No graph rebuild was performed because runtime code was not changed.

## Context for subsequent decisions

Evaluate any pivot against product scope, observation fidelity, real-time
intrusion, wire compatibility, identity/session semantics, DMA and loss ownership,
per-device lifecycle, platform boundaries, deployment shape, and repeatable
hardware evidence. Existing binary interoperability and saved evidence are assets;
their current limitations are explicit above.

This review changed no runtime source and made no commits. Pre-existing local
changes were left intact. The user's Ponytail opt-in restriction was saved in
`C:/Users/rayan/.codex/AGENTS.md`: do not initialize or use Ponytail unless the
user explicitly requests activation. Discussing the restriction does not activate it.
