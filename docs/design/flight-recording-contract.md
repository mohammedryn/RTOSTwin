# Flight capture implementation contract

This records the approved A7-1 implementation decisions before changing the
recorder. Flight behavior is not implemented yet. The existing ring, epoch
sidecar, frame queue and wire schemas remain the storage/protocol authorities.

The flight profile uses numeric ID4 (minimal0, disabled1, trace2, health3). It
retains recent events in the same ring. Minimal/disabled/trace/health behavior
and fingerprints remain unchanged. Public trigger/rearm/query calls outside
flight return UNSUPPORTED without flight state/storage.

In ARMED, a full ring overwrites one oldest event and increments the saturating
history_overwritten count. It does not increment recorder_dropped. Before freeze,
polling sends and consumes nothing, including metadata. Recording hooks never
call transport, format frames or enumerate objects.

`rtostwin_trigger(reason, post_records)` is task/main-loop work. It requires
initialized/running capture, a usable timestamp and ARMED state, and rejects
post_records>=capacity without mutation. Under the existing short lock it keeps
at most capacity-post_records-1 newest pre-trigger events, inserts one reserved
trigger event0x4001 with arg0=reason and arg1=its own record sequence, and enters POST_TRIGGER or immediately
FROZEN for post=0. Trimmed records count as history_overwritten. For16slots/post4,
the maximum window is11pre+1trigger+4post. An early trigger contains only available
history; no padding or fabricated events.

Only successfully recorded eligible events consume the post quota. Filtered,
unavailable, invalid-time and failed attempts do not. After freeze, record/ISR
entry/exit paths reject new work without changing capture, sequence or loss
totals. Repeated triggers return BUSY. Existing ordinary IRQ and saved-state
locking rules apply; NMI/fault handling belongs to the separate panic mechanism.

FROZEN exports the immutable snapshot using a separate cursor rather than
consuming ring slots. Encoding still copies one fixed event at a time under short
locks and builds frames outside them. Cursor progress advances only after frame
commit. Protocol's defensive head check validates sequence and epoch. The TRIGGER
wire summary describes actual pre/post counts under the existing frozen schema;
its exported state means local export completion, not host receipt.

EXPORTING preserves every retained event and epoch while frames are READY or
owned by a backend. BUSY retries preserve exact bytes. Failure remains observable;
accepted failures are not automatically resent as if delivery were known.
During export, a failed completion requires a fresh LOSS snapshot and terminal
summary. Rearm remains BUSY while the failure is pending or either frame is
unresolved; repeated transport failures can therefore delay rearm indefinitely.
`rtostwin_rearm()` serializes with active poll/service and rejects BUILDING,
READY and IN_FLIGHT frames. The existing transfer_owned query does not include
READY, so rearm needs an explicit all-slots-quiescent predicate. Rearm clears
capture indexes/cursor only after the export has resolved; it never resets
sequence/statistics or overwrites an accepted span.

Stop preserves an armed or partial post-trigger capture. Resume follows the
existing observation-epoch break, and later successful records continue the
post quota. Export follows the existing running-service requirement. Init may
start a new capture only under the existing lifecycle exclusion rules. Old
retained epochs whose frequency has left the bounded clock cache remain unknown;
no frequency is inferred from the latest epoch.

Required verification includes every post boundary, early trigger, overwrite
and trimming totals, unknown time, filtered/IRQ attempts, paused windows,
mixed/evicted epochs, no pre-trigger polling, multi-frame immutable export,
rearm during service/READY/DMA, failed/inline completions, actual C-to-host replay
and feature-off linked storage. Physical timing, fault retention and reset
evidence remain separate gates. See the approved implementation plan A7-1 and
[v2 trigger schema](../protocol/v2.md).
