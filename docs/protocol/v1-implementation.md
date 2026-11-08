# Current v1 implementation notes

The [frozen v1 specification](v1.md) and header remain byte-preserved. This document records subsequent implementation corrections without rewriting historical proof.

## Emitter capacity

The v1 task delta tag has four task-index bits; high nibble `0xF` is reserved for system fields. Current emitters therefore accept at most 15 tasks. `RTOSTWIN_V1_MAX_TASKS` defaults to 15; values outside 1–15 fail compilation. A snapshot whose task count exceeds the configured capacity is rejected before task-array access or serialization. It is never silently truncated by the encoder.

Historical 16-task keyframes remain valid decoder inputs. Restricting a current emitter does not change historical framing or golden bytes. Stable identity and expanded capacity require the separately versioned protocol, not reinterpretation of v1 tags.

## Encoder acceptance

`encoder_encode()` prepares a candidate against the last accepted snapshot. The producer calls `encoder_commit()` only after a nonempty framed packet is accepted by the transport. A refused send, unchanged snapshot or insufficient output buffer cannot advance the baseline. Preparing another candidate invalidates the previous candidate's commit token.

Acceptance establishes buffer ownership, not receiver delivery. A later transfer failure can still create a receiver gap; host reconstruction must wait for a complete keyframe after loss. This adds fixed candidate storage to the compatibility agent and requires new resource attribution; historical RAM figures are not reused.

The telemetry producer now assigns one sequence number per accepted frame, using the same value in the header and keyframe payload. Invalid/unchanged snapshots and refused starts do not consume a wire sequence. Sequence numbering remains 16-bit and wraps naturally; capture IDs/timestamps do not substitute for transmission acceptance.

## Transport ownership

The single task producer copies an accepted frame into a fixed 512-byte transport buffer. That span remains immutable until the driver calls `transport_tx_complete(success)` after completion or confirmed cancellation. BUSY takes no ownership; initialization while busy cannot clear ownership. Inline completion is supported. Invalid/oversized input is rejected before copying.

`transport_get_drop_count()` counts refused nonempty valid submissions; `transport_get_error_count()` counts accepted transfers later reported failed. Neither implies confirmed host delivery. The application must forward its UART completion/error/abort events after DMA releases memory. This copy adds fixed RAM and task-context copy cost, so historical footprint/timing figures are not inherited.

`rtostwin_stop()` returns the appended `RTOSTWIN_STATUS_BUSY` value while a transfer owns memory; it does not delete the telemetry task or pretend cancellation completed. Existing status values retain their numeric values. The application can retry after completion or a confirmed abort. No blocking peripheral wait or implicit hardware abort is introduced.

## Runtime accounting and valid samples

The compatibility sampler uses differences of the same FreeRTOS runtime counter and the actual idle task's cumulative runtime. Idle-hook invocation counts are not elapsed time and no longer feed CPU output. The idle task is identified by its handle and RTOS task number, not its name. The task list and borrowed task names are copied while scheduling remains suspended; this extends scheduler suspension, not a global IRQ mask, and remains part of low-rate health cost.

The first sample establishes a baseline. Zero elapsed time, a missing/replaced idle task, capacity overflow, an idle delta larger than total time, or an elapsed delta greater than half the 32-bit counter range is invalid. Such samples are counted and suppressed by the telemetry loop, and the next valid sample forces a keyframe. No invented validity byte or sentinel is added to v1. Counter servicing must occur within half a wrap; resets/sleep/clock changes need application validation. This rejects common discontinuities but cannot prove elapsed time after an arbitrary unobserved number of wraps.

This is the non-idle fraction under the configured runtime-clock semantics. It does not independently measure ISR CPU or prove application deadline impact. Real-board clock/CPU validation remains open. Extra task-identity metadata is internal and never serialized as native structures.
