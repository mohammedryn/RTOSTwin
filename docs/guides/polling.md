# Servicing telemetry

Call `rtostwin_poll(max_records)` from the bare-metal main loop or an application
task after SDK initialization/start. It requires no additional RTOS task or heap.
An optional static worker and health sampling require explicit configuration.

```c
/* After init, clock declaration and start; run on the chosen service schedule. */
rtostwin_poll_result_t result = rtostwin_poll(4u);
```

Each call prepares at most one frame, processes at most the supplied record
budget and attempts at most one transport start. It never waits for UART/DMA,
a receiver or another poll call. The application backend must also return
promptly under the port contract. Record hooks only publish fixed-size records;
they do not run polling, CRC, transport or health enumeration.

`records_processed` counts records moved into immutable READY storage.
`bytes_submitted` counts bytes accepted by the backend during this call, which
may belong to a frame prepared earlier. Neither means the host received them.
BUSY can therefore have processed records and zero submitted bytes. Retried frames
keep the same bytes and sequence. Completion updates successful/failed transport
statistics independently. A zero budget performs no clock or transport work.

Calls from multiple task contexts are serialized with a short saved-mask guard;
an overlapping/reentrant call returns BUSY. Initialization cannot reset an active
service call. Stop disables new recording immediately; polling may still submit
existing READY frames while stopped. Once those complete, a stopped idle poll
returns NOT_READY. An initialized running idle poll returns OK with zero counts.
A stopped-to-running transition after the first start creates a same-frequency
observation epoch with reason `RTOSTWIN_CLOCK_REASON_RECORDING_PAUSE`. Earlier
queued records retain their original epochs; intervals across the pause are
unknown. Repeated start while running is idempotent. If no clock has been
declared, recording remains unavailable until a clock is declared. If the
epoch is exhausted, restart returns FULL and recording remains stopped; a new
initialization is required. Stopped calls and category filtering do not count as
recorder drops. ISR nesting observed before stop is discarded: an exit for an
entry that straddled the pause is invalid after restart, and new entries begin
at depth one. Polling is not an ISR API.

Choose the service interval from event rate, records/frame, metadata overhead,
buffer capacity and actual transport capacity. With 128-byte frames, four events
fit in 126 bytes; the tested software model uses a 2 ms service interval and
921600 baud/8N1 at 1000 events/s. A 54-byte frame carries one event, so the same
service interval cannot sustain that rate. Overload drops are counted and timing
across missing records becomes unknown. These figures describe the deterministic
model, not measured MCU CPU time, interrupt latency or physical UART throughput.

See the [producer contract](../architecture/protocol-producer.md),
[runtime requirements](../design/runtime-integration-clarifications.md) and
[software evidence](../../evidence/portable-sdk/builds/2026-11-09-a4-protocol.json).

An optional FreeRTOS worker can invoke this same bounded API at a caller-chosen
period and priority. It is compiled and started explicitly; see the
[FreeRTOS worker contract](freertos-integration.md#optional-static-service-worker).

## Opt-in health sampling

Choose the `health` profile (default compiled category mask 16) or select bit 16
in `trace`. Configure `rtostwin_health_config_t` after init and before start;
its source callback table and context remain valid for the session. The default
sample, enumeration and watermark periods are 1000 ms, 10000 ms and zero
(disabled). Set each explicitly to zero to disable that phase. At most one
callback executes per nonzero poll, outside SDK masks. BUSY or an error waits
until the next period; an incomplete watermark step retries after at least one
clock tick. Each successful watermark step advances one task, so the time to
refresh all tasks can be the configured period multiplied by their count.
Callbacks must be bounded and nonblocking. `poll(0)` does no source work.
A provider with multi-step watermark work must capture
`rtostwin_health_context_generation()` at the start of a scan and check it before
and after each step; discard partial results whenever it changes or returns zero.
This also applies across stop/resume, clock changes and failed snapshots.

The source returns coherent snapshots and known task identities, each bounded by
object capacity. Unknown fields and flags must be zero. Task IDs and generations
must match the announced object map. Runtime counters require a nonzero source
epoch, width 32 or 64, a maximum rate, and a sampling-skew bound in counter ticks.
The rate bounds counter advancement per second; skew covers the total separation
between SDK clock timestamps and the provider's individual reads. A source must
increment the epoch atomically with every counter reset or incompatible change;
resets that leave no observable trace cannot be inferred. Invalid clock context,
missed service beyond a single counter wrap, incompatible lifetime/epoch,
zero or unrepresentable interval, and inconsistent idle/task deltas yield unknown.
The first compatible reading only establishes a baseline. Heap is unknown unless
supplied; no allocator is linked for telemetry. CPU represents the provided total
and idle counter interval, not proof of physical CPU utilization.

A successful source is advertised in SESSION only when runtime/heap sampling or
watermark work is configured. Frames use the existing immutable queue and HEALTH
chunk schema; task maps and clock context are checked before publication. READY
and IN_FLIGHT frames survive stop, while unencoded health and interval baselines
are invalidated. Transaction IDs never wrap within a session. No hardware timing,
interrupt latency, memory budget or stack high-water claim follows from this API.
