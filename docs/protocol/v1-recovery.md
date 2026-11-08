# v1 host recovery and current metrics

This note describes the host bridge's recovery contract. The authoritative byte
layout remains [v1.md](v1.md) and `protocol/v1/wire_format.h`; historical evidence
and golden vectors are unchanged. This work updates bridge behavior and does not
claim authorship of the original Python bridge or dashboards.

## Framing and payload validation

The decoder accepts the v1 version and delta, keyframe, and reserved device-info
types. A frame is at most 512 bytes: 12 header bytes, at most 498 payload bytes,
and two CRC bytes. Impossible lengths are rejected when the header completes,
before payload accumulation. Header and CRC rejections count as observed loss
events. A rejected candidate's bounded suffix is rescanned so a following frame
whose sync was consumed by truncated input can still be recovered. Complete valid
outer frames retain arbitrary binary payload bytes, including embedded sync.

An incomplete candidate must complete or expire before embedded sync can be
distinguished from valid binary payload. The serial loop's offline timeout clears
partial candidates. `feed_bytes()` drains all recovered packets in wire order;
byte-at-a-time clients can drain a recovery backlog with `feed_bytes(b"")`.

Keyframes require the exact task-count-dependent payload length and agreement
between their repeated sequence/timestamp and the outer header. Historical
16-task keyframes remain accepted, although the current v1 producer is capped at
15 tasks because task-index nibble `0xF` is reserved for system delta fields.

Every delta entry is validated before any telemetry changes: field/tag namespace,
width, known task slot, uniqueness, and complete consumption. Unknown tags,
duplicate fields, absent task slots, and truncated values reject the whole
payload. Empty deltas remain valid. Rejection may update reception/loss diagnostics
and currentness, but leaves historical heap/task/timestamp telemetry unchanged.
Reserved device-info payload semantics remain ignored.

## Continuity and connection boundaries

A state manager checks sequence continuity per packet, modulo 65536. Forward gaps,
duplicates, and backward transitions invalidate its baseline. CRC/header rejection
provenance travels with each packet, so a later error in the same read cannot be
mistakenly assigned to an earlier packet. Trailing corruption also invalidates
current state when a read emits no decoded packet.

After invalidation, deltas cannot restore currentness. The next valid keyframe
restores a complete baseline. Historical values remain available in the state
object with `is_current=False`; exporters remove current task, heap, CPU, and OOM
samples until recovery. Only loss diagnostics remain observable during that wait.
Reserved device-info packets do not create fresh heap samples.

Serial read failure removes registry state and all device metrics, discards
partial framing and sequence history, and clears OOM history. The loop retries
opening the port every 0.5 seconds. Offline timeout applies the same retirement
even when reads return no bytes. A first partial input read starts a pending
device's timeout at registration time; immediate following fragments preserve
the candidate, while a genuinely stalled candidate still expires. Completed
decoded packets refresh that clock thereafter. Returning deltas require a keyframe. A connection
starts fresh diagnostic counts. Normal shutdown retires values, closes the serial
transport, and shuts down the bridge-owned OTLP provider. Stdin EOF ends replay.

## Corrected metric meanings

Existing metric names remain, with these intentional contract changes:

| Metric or label | Meaning |
|---|---|
| Task `task_index` label | Added to Prometheus and OTLP task metrics alongside device ID and task name; distinguishes simultaneous duplicate names by current v1 snapshot slot. |
| `rtos_task_cpu_ratio` / `rtos.task.cpu_ratio` | Share of observed runtime-counter increments among tasks in one contiguous interval, rather than a lifetime-counter fraction. |
| `rtos_telemetry_packet_loss_ratio` / `rtos.telemetry.packet_loss_ratio` | Observed loss events divided by decoded packets plus observed loss events, bounded in `[0,1]`; a diagnostic event fraction rather than exact physical packet loss. |

Runtime increments use unsigned 32-bit subtraction, supporting an observed wrap.
Zero-duration, zero-total-runtime, backward, or half-range-ambiguous intervals emit
no task share. Every keyframe and loss/reconnect boundary discards interval shares.
Valid subsequent deltas establish the next interval. Removed or renamed task
labels and obsolete share samples are retired from both exporters.

Loss events count detected sequence discontinuities and framing/payload rejections.
One corrupted packet and its later observed sequence gap can therefore contribute
two events. Undetected loss, a reboot, duplicate delivery, and out-of-order traffic
cannot be separated precisely with v1. The ratio does not estimate missing-frame
cardinality or infer a boot ID.

V1 carries neither runtime-counter frequency nor task-handle generations. Runtime
share is not calibrated CPU utilization, and slot/name labels are not durable
task identities. Identity changes invisible on the wire remain unobservable; the
producer must keyframe topology changes. The stack byte metrics retain the
existing four-byte stack-word assumption because v1 does not encode word size.
The system CPU metric still reports the producer's utilization field divided by
100. OTLP task state retains the raw v1 enumeration; Prometheus exposes named
one-hot state labels.

OOM history is cleared at keyframe and loss boundaries, preventing forecasts from
crossing uncertain identity/continuity boundaries. Samples use host monotonic
receipt time, so forecasts remain host-side estimates and require sufficient
contiguous samples after recovery. Exporter retirement stops new observations;
backend retention and dashboards determine how older stored samples are shown.

## Software evidence

The bridge tests exercise real framing, state reconstruction, Prometheus sample
generation, OTel SDK collection with an in-memory reader, and OOM behavior. Fixed
literal golden keyframe/delta/corrupt vectors replay across 1-, 7-, 54-, and
512-byte read boundaries. Labelled serial/HTTP boundary replacements exercise
the actual reconnect and timeout loop. These results are host software evidence;
they do not establish physical UART reconnect behavior or hardware timing bounds.
