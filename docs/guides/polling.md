# Servicing telemetry

Call `rtostwin_poll(max_records)` from the bare-metal main loop or an application
task after SDK initialization/start. It requires no additional RTOS task or heap.
An optional static worker and health sampling are later A5 integration work.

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
