# Bounded application recording

The single-core recorder stores complete records of 24 bytes in a fixed ring. The fields are
a 64 bit timestamp, 32 bit sequence, 16 bit ID/flags and two 32 bit arguments. The C slot
size is checked at compile time. Wire encoding is separate and never transmits
the native struct. Application IDs are 0x8000..0xffff; lower IDs are reserved for
versioned adapter/diagnostic meanings. Task and ordinary-IRQ entry points share
one ring; the ISR entry point sets an explicit context flag. NMI, fault and SMP
writers are excluded from this path.

The caller must initialize/start the SDK and announce a valid timestamp frequency.
Intentional category filtering returns OK before reading the clock and consumes
no sequence/storage/loss count. Invalid IDs return INVALID. Stopped or undeclared
clock contexts return NOT_READY. Once a valid recording attempt passes filtering
and clock declaration, it consumes a modulo 32 bit sequence even when capacity is
FULL or the physical clock returns unknown. Those unpublished attempts increment
the saturating recorder_dropped count; successfully published slots increment
records_written. Status distinguishes capacity and unusable-clock rejection.

Default streaming overflow rejects the newest record and preserves every queued
slot. Lifecycle init resets indices/sequence under the lock without clearing the
whole slot array. Unpublished/old bytes remain inaccessible; each publication
overwrites a complete slot. Stop prevents new recording while queued records can
remain available to the later drain path.

The outer saved-mask region covers lifecycle/filter checks, timestamp, sequence,
fixed-size slot publication and counters. The ring also supports safe nested
locking for its internal consumer interface. Count is published after the slot
copy, so an ordinary IRQ sees the previous complete queue or the new complete
queue. Index wrapping uses a branch, without run-time modulo/division. Metadata
registration, transport starts, formatting, allocation and task enumeration are
outside recording. Application clock/lock bindings remain part of the measured
cost; software tests cannot prove a physical masking-time bound.

Tests cover 16 slot capacity, seventeenth-event rejection, saturated counters,
filter-before-clock behavior, explicit unknown timestamps and ISR flags. A fake
single-core interrupt model requests an IRQ at nine lock/timestamp/publication
boundaries for both initially enabled and already masked callers. Protected
requests are deferred until restoration, and no partial record is observed.
A deterministic 10000 operation reference queue verifies overflow and repeated
index wraps. These are software invariants, not hardware preemption/timing proof.
The Windows compiler lacks ASan/UBSan runtime libraries. The three original suites and
the queued-epoch regression also
pass under Ubuntu 22.04 in WSL with GCC 11.4 and ASan/UBSan, using
`bash tools/verify_recorder_sanitized.sh`. CI repeats that check on Linux.

Each slot also has a private 32 bit acquisition-epoch tag, adding 4 bytes per
configured slot without changing the logical/wire record. The clock keeps two
12-byte contexts. Old queued records retain their epoch across frequency changes;
if its context has been evicted, its frequency is unknown rather than replaced
with the current frequency. The producer announces the selected epoch before its
event frame. This storage is included in later footprint measurements.

Complete polling/replay, kernel event families, profiles and retained flight
history remain subsequent work. They must preserve these publication/ownership
rules and keep missing intervals explicit.
