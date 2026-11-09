# v2 producer and metadata replay

The task-side producer builds at most one frame per call in one of the two owned
static transport slots. Reservation marks BUILDING under a short saved-mask lock;
serialization and CRC run unmasked. Commit publishes READY, then consumes exactly
the records copied into that immutable frame. A full queue consumes nothing.
Retry retains its bytes and frame sequence. Successful backend completion counts
sent records; failed completion counts the affected frame/records separately.
An independent coalescing failure notification requests a fresh SESSION even
when the public counters have saturated. Frames already READY remain immutable.
The receiver therefore also distrusts clock context after a frame gap or decoder
diagnostic, until a valid SESSION arrives. Raw events remain available but cannot
establish interval anchors while context is untrusted.

Startup and each default one-second replay send SESSION, chunked BUILD and the
complete object map. The current bare-metal map is empty; the kernel object
registry is an A4-3 integration. Replays keep transaction IDs/content unchanged.
The producer announces a different queued acquisition epoch before those events,
and never mixes epochs in one event frame. If cached old clock information is
unavailable, it advertises an unknown frequency while retaining raw timestamps.

The application may set its session ID and firmware/SDK identities after init
and before start/first queued frame. NULL identity pointers mean unknown; a
provided all-zero ID is invalid. IDs cannot change after a frame was published,
even after stop. Reinitialization opens a new local session. This prevents one
wire session from silently changing its symbol/build identity. The default local
generation is not a persistent boot counter or globally unique identifier.

Loss reports coalesce changed saturating totals, with at most one report per
replay cycle. This prevents continuous overflow from starving event frames.
Record sequences expose missing ranges between reports. Metadata replay and
recording retain bounded work under backpressure; no code waits for a receiver,
UART completion or DMA. A zero record budget performs no work.

The internal prepare function queues bytes; it does not call a backend or claim
host receipt. The public bounded polling/worker contract is implemented in A5.

The deterministic integration model uses the actual C producer and Python host,
a 1 MHz timestamp, 2 ms service interval and UART 921600 baud/8N1. It checks 54
and 128-byte capacities, late joins, missing metadata chunks and complete-stream
continuity. At 54 bytes, one event per frame and one service call per 2 ms cannot
carry 1000 events/s: tests require visible drops and unknown affected intervals.
At 128 bytes the same model carries the declared workload without record gaps.
This establishes software behavior under that declared model, not physical
throughput, worst-case IRQ duration or the 60-second hardware performance gate.

See the [wire contract](../protocol/v2.md), [recorder storage](recorder.md),
[integration test](../../tests/integration/test_v2_recovery.py) and
[runtime integration requirements](../design/runtime-integration-clarifications.md).
