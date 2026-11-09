# Triggered flight recording

Select the `flight` profile to retain recent events in the existing recorder ring
instead of streaming them immediately. The default application category and16slot
ring can be configured; the same known category bits and1..32dictionary capacity
apply. No second event array or background task is introduced.

Initialize the SDK, establish its clock, start recording and record ordinary
application/kernel/IRQ events as usual. In ARMED, a full ring replaces the oldest
event. Poll does not send frames or consume retained history before freeze.
If health sampling is explicitly selected, nonzero polls can still perform one
bounded optional health callback. Poll with zero budget performs no clock/source
or transport work.

From task/main-loop context, call `rtostwin_trigger(reason, post_records)` and
check its result. post_records must be smaller than the configured ring capacity.
The trigger keeps the newest capacity-post_records-1 pre-events and inserts
event0x4001 (reason and its record sequence). It then captures exactly the requested
number of subsequent successfully recorded eligible events. With16slots/post4,
the maximum window is11pre+1trigger+4post. An early trigger has fewer pre-events.
post=0 freezes immediately; post=15 in a16slot ring keeps no pre-events.

Invalid/stopped/unknown-clock triggers leave history unchanged. Repeated triggers
return BUSY. Filtered or failed recording attempts do not consume the post quota.
After freeze, record and IRQ-entry/exit calls return NOT_READY without changing
the snapshot, sequence or loss totals. Ordinary recording remains valid in tasks
and maskable IRQs; trigger/rearm are task work. NMI/fault capture is a separate
retention feature and is not provided by this API.

Call bounded `rtostwin_poll(max_records)` to export the frozen capture. It sends
the normal SESSION/BUILD/MAP context, loss totals and a frozen TRIGGER summary,
then serializes the retained records using a separate cursor. Ring slots and epoch
sidecars remain unchanged. BUSY keeps exact queued bytes. After every record span
has resolved, a terminal TRIGGER summary describes local export completion.
Failed accepted transfers remain visible in loss counters; a terminal marker
does not certify receipt by the peer or host.

`rtostwin_get_flight_info()` reports state, retained/pre/post counts, reason,
trigger sequence and records committed to frames. exported_records is a serialization
count, not a delivery count. `rtostwin_rearm()` returns BUSY until the terminal
summary and all BUILDING/READY/IN_FLIGHT frames resolve, and while a poll/service
is active. It never cancels a driver or overwrites an owned span. On success it
clears capture indexes/cursor and IRQ nesting, preserving sequence/statistics and
requesting a complete context prelude for the next capture.

Stop preserves a partial post window or frozen capture; resume announces the
existing observation-epoch break and continues the remaining quota. Export requires
running service. A successful init deliberately opens a new SDK session/capture
under the existing lifecycle rules. Retained clock epochs whose frequency has
left the two-entry clock cache export raw ticks with unknown frequency, never
with the latest clock substituted. A current dictionary may lack historical
deleted identities; missing lifetime/context evidence remains unknown on the host.

history_overwritten counts intentional prehistory eviction and trigger trimming;
recorder_dropped counts failed recording attempts. Both saturate since init and
must remain separate from CRC/gap/transport losses. No synthetic pre-events fill
an early capture. A new rearm does not reset these totals.

The feature adds bounded flight state/cursor and code; event/epoch/frame storage
is shared. Other profiles expose stateless UNSUPPORTED trigger/rearm/query APIs
without flight mutable storage. CLI packages check the distinct profile/fingerprint,
complete canonical flight/config headers, generated guards and real defined
flight implementation symbols. Known older worker/health header contracts remain
explicitly versioned.

Build the native flight profile and its tests with:

```text
cmake -S . -B build/flight -G Ninja -DRTOSTWIN_PROFILE=flight -DRTOSTWIN_COMPILED_CATEGORIES=1
cmake --build build/flight
ctest --test-dir build/flight -R flight --no-tests=error --output-on-failure
python -m pytest tests/integration/test_flight_recovery.py tests/cli/test_flight_config.py -q
```

Tests cover capacity1/16, post0/4/15/rejected16, overwrite saturation, filtering,
unknown time, pause, immutable BUSY/DMA spans, active-service rearm, repeated
captures and real C-to-host exports with mixed/evicted epochs. Cross-links and
host sanitizers are software evidence. Physical latency, total stack, trigger
timing and hardware capture remain open. Panic/history retention across reset is
separate work; ordinary flight RAM is not a warm-reset retention claim.
