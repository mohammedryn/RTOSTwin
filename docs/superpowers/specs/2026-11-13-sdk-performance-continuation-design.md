# SDK performance continuation

The requested result is lower SDK cost at the unchanged F401 84 MHz, minimal
profile, MinSizeRel, 921600-baud, nominal 1 ms application workload: one event per
iteration, poll(4) every other iteration, transport service every iteration.
The under-1% total CPU goal remains open. No application slowdown, discarded
functionality, compiler-level change, enlarged buffer or hidden denominator
change is allowed. Work stays in the existing checkout on feat/portable-sdk.

## Approach

First reproduce a8667bf with fresh labels and preserve exact firmware/maps.
Use a separate temporary firmware copy to locate preparation costs. Improve
accounting by distinguishing inclusive foreground time, overlapping measured
SDK IRQ bodies and the application's baseline clock validation. Calibration
and exception/boundary omissions must remain visible; an adjusted section sum
is not certified total CPU. Preserve raw observations before interpreting them.

Then evaluate one source change at a time. Candidate directions are avoiding
unchanged LOSS workspace construction/repeated head copies and comparing CRC
implementations. The former preserves RAM/flash budgets but needs queue/lifecycle
proof; a table trades read-only flash for cycles and must be measured on F401.
Caching dynamic providers or batching across service calls would need stronger
invalidation or a latency trade-off, so neither is selected for this pass.

Keep only candidates with meaningful regression coverage and measured benefit.
No API, wire format, capacity, DMA ownership, epoch, loss or flight semantics
change is authorized by this design. Runtime masking and stack impact are part
of acceptance. Existing hardware gates remain explicit.

## Verification and record

Focused failing regression, minimal implementation, focused tests, actual Arm
build/disassembly and same-workload hardware comparison for each candidate.
Run required repository checks at the final accepted-source checkpoint. Preserve
successful and failed evidence with hashes, report cost/benefit and limitations,
update Graphify, and make focused local commits with commit_legder.md entries.
Leave the board running documented normal firmware. No push/publication.

The user's continuation request authorizes these routine implementation and
measurement choices; this records the approach without reopening approval.
