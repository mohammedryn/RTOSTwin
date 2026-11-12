# F401 SDK optimization measurements — 2026-11-13

Status: the 1 kHz CPU target is **not met**. This record distinguishes SDK source
changes from temporary measurement firmware. The application workload and compiler
settings are fixed for each before/after comparison. No per-function optimization
attributes or new compiler optimization level were used to claim an improvement.

## Production changes

- `c8d035f`: replace eight CRC bit iterations per byte with the algebraically
  equivalent CCITT byte update. No lookup table or additional static storage.
  Every two-byte input and lengths 0 through 257 are checked against a separate
  bitwise implementation; existing frozen wire fixtures remain in use.
- `9e91670`: use fixed shifts for 32-bit wire stores and two fixed halves for
  64-bit stores. No native-layout or unaligned-access assumption was introduced.
- `5c44a2c`: use signed byte indices for the two transmit slots and their -1
  sentinel, plus a byte next-slot index. Both full DMA frame buffers remain.
  Actual Arm object-symbol sizes and native ownership/lifecycle tests cover it.
- `a27eaba`: extend clock edge-case coverage. A shared-clock arithmetic experiment
  was measured and rejected: its small speed difference did not justify eight
  additional flash bytes. Production clock arithmetic is unchanged.
- `ee6426b`: keep direct-mode UART DMA running through a recoverable FIFO
  underrun instead of aborting a valid frame. Genuine transfer errors and
  cancellation still fail after DMA quiescence. See the investigation below.
- `67b6e4e`: retain only four loss-change counters, rather than a full wire loss
  snapshot, in the replay cache. This saves another eight linked RAM bytes
  without changing the LOSS payload, capacities or cumulative-counter semantics.
- `38a0322`: skip `memmove` only when the payload already occupies
  `out+24`. Disassembly confirmed that the pinned nano C library otherwise copies
  each byte onto itself. Other overlapping sources still use `memmove`. A
  measured-copy fixture checks byte-identical frames and overlapping input in
  both directions for all lengths 1 through 64, including unaligned output.

## Workload and measurement scope

The F401 is configured for 84 MHz, Cortex-M4 hard-float, Arm GNU 13.3.1 and the
minimal profile. All compared optimized images use the existing MinSizeRel
settings. A record is submitted every application iteration; poll(4) runs every
other iteration. Transport service runs each iteration. Temporary builds add
separate cycle sums for record, poll, application clock validation, transport
service, and UART/DMA handler bodies. They also retain call-error counts.

The sums are **measured section accounting, not certified whole-SDK CPU**. An
interrupt that lands inside a foreground section can be counted twice; exception
entry/exit and code outside the measurement boundaries are omitted. SysTick-derived
elapsed time and the cycle counter share the configured clock assumption. No
independent external timing instrument was used. The JSON field inherited from
the temporary script is called `upper_section_percent`; that name must not be
interpreted as an upper bound on all SDK CPU work.

## Results

At 460800 baud and the same 5 ms loop, FreeRTOS measured-section accounting fell
from 1.220% before the encoder changes to 0.661% afterward; bare metal fell from
1.168% to 0.609%. No record-call failures were observed in those short runs.
At the 1 ms loop, 460800 baud reported rejected calls and is an overload case;
its percentages cannot establish a successful nominal run.

With 921600 baud, after the final changes, the fixed 1 ms loop measured
3.016% for FreeRTOS and 2.767% for bare metal, with zero record-call failures in
the approximately six-second samples. These results do not achieve the requested
under-1% target. Slowing the application is not counted as meeting that target.
At the 5 ms loop, the latest 921600-baud section sums are 0.606% and 0.556%.
Immediately before the no-copy change, with the same 921600-baud workload, the
1 ms sums were 3.249% and 3.000%; the improvement costs four linked flash bytes
and no static RAM in those profiling images.

The optimized 1 kHz FreeRTOS capture after the encoder changes decoded 60,712
events over 60 seconds, with no observed decoder diagnostics, frame/record
sequence gaps or device LOSS reports. Its raw SHA-256 is
`f827442cc380571ca5b0c6f49263c444cb66ab23cb3ede744ea7be95cd2c65b6`.
There is still no independent event-count reference.

Linked paired-image results after the final changes:

| Image | text | data | BSS | Difference in flash / static RAM |
|---|---:|---:|---:|---|
| FreeRTOS baseline | 5284 | 12 | 4128 | baseline |
| FreeRTOS with recording | 10004 | 12 | 5048 | 4720 / 920 bytes |
| Bare-metal baseline | 1912 | 8 | 2160 | baseline |
| Bare metal with recording | 6832 | 8 | 3080 | 4920 / 920 bytes |

These paired images retain common board, clock and UART/DMA initialization in
the baseline. They are not complete standalone SDK attribution. The bookkeeping
change alone saves 12 linked RAM bytes and costs 16 flash bytes in the FreeRTOS
pair (8 bytes in the bare-metal pair), compared with the preceding encoder-only
builds. The later loss-cache reduction saves eight further RAM bytes at four
additional linked flash bytes. Public capacities, protocol bytes and DMA payload
ownership are unchanged. These are small storage reductions, not a large RAM
improvement: the recording and double-buffered DMA payload arrays remain intact.

## DMA underrun investigation

The final uninstrumented reference initially failed: its 60-second capture had
1,381 envelope errors and frame gaps plus cumulative device LOSS reports. The raw
SHA-256 is `eb0345894d04cd9f8c582475a113b0b0853566d2f8ec49c65913c3cf87bc2b0c`.
Widening the private queue indices back to the previous types still produced
three envelope errors in five seconds. Those experimental edits were restored;
the index reduction alone was not the failure's explanation.

Temporary DMA counters changed the timing enough to hide the aborts. A hardware
breakpoint on the uninstrumented driver's actual failure branch captured FEIF6
(`r5=0x10000`), with 76 DMA bytes remaining and source address `0x200008b6`.
The raw stream repeatedly contained two leading magic bytes followed by a
reannounced SESSION: the driver aborted after an initial byte request.

[ST RM0368 revision 6, section 9.3.18](https://www.st.com/resource/en/reference_manual/DM00096844-.pdf)
describes memory-to-peripheral direct-mode FIFO underrun while memory access is
pending. The request waits without data loss; software need not disable the
stream. This backend fixes byte widths, direct mode and single transfers, so a
FIFO/burst configuration mismatch is excluded by construction. It now clears
FEIF when sampled, leaves its interrupt disabled, and retains TEIF/DMEIF as fatal.
This rule is specific to this TX configuration and must not be copied blindly
to RX, FIFO or burst configurations.

The native regression failed on the original driver at the ownership assertion,
then passed with the fix, including a transient FEIF and FEIF alongside transfer
completion. Existing transfer-error/cancel/quiescence cases still pass.
The first post-fix 60-second capture had one early CRC diagnostic (reported by
the first 1,986 bytes); its cause has not been established. A subsequent 30-second
capture decoded 30,338 events with no decoder errors, sequence discontinuities or
device LOSS reports. Its SHA-256 is
`1e80d110c4e449d14ca86eefa3a6dd841e4c1913fe6c20af9e9315e83da17d50`.
Both failed and successful captures are retained. A clean repeat does not erase
the unresolved early CRC observation.

## Stack and masking checks

A physical read of the 1024-byte FreeRTOS application stack found a 932-byte
untouched prefix in the optimized baseline (92-byte touched extent) and a 720-byte
prefix in the profiling/recording image (304-byte touched extent). The 212-byte
difference includes differences in measurement code. It is not a certified SDK
stack increment, and interrupt/main-stack usage has not been measured this way.

A later matched 5 ms measurement pair uses the same measurement wrapper with
recording compiled out/on, rather than comparing it with the separate profiling
wrapper. The final enabled task touched 296 bytes; its paired baseline touched
92 bytes, a 204-byte observed difference. These are stack fill-pattern snapshots,
not worst-case bounds. Initialization/main-stack usage, nesting, different
profiles and arbitrary user call sites remain separate requirements. The earlier
304-byte result is retained rather than silently replaced.

A separate temporary lock port measured 1163 cycles including startup, then 425
cycles (5.06 microseconds at the configured clock) after clearing startup counts.
The probe includes its own bookkeeping and omits a few boundary instructions.
It is not a certified maximum masked interval or WCET. The 2 microsecond goal
is not established by these measurements.

## DMA and remaining checks

The F401 UART backend already uses DMA1 stream 6/channel 4, retains source buffers
until DMA quiescence, and handles final UART transmission completion. This pass
does not replace it with CPU byte polling or add DMA to the short in-memory CRC
and encoder operations. Their setup/completion and ownership costs would need
measurement before such a change could be justified.

The normal bare-metal 60-second run before the no-copy change decoded 60,718
events, with no frame/record sequence gaps or device LOSS reports. It retained
one CRC diagnostic in the first 2,200 bytes and a final truncated frame.
The FreeRTOS 120-second run decoded 121,458 events, with no record gaps or device
LOSS reports, but one frame gap, one CRC diagnostic in the first 2,113 bytes,
and a final truncated frame. Raw hashes and complete reports remain in the local
session. These are not error-free captures. Timed capture can stop within a
frame; the early diagnostics still require investigation rather than dismissal.
The 120-second report required `--max-events 200000`, because its event count
exceeds the offline decoder's default bound. The initial report refusal did not
alter the completed raw capture.

A deliberately stalled drain (100 application iterations, while recording and
the task continue) exercised overload and recovery. The target rejected 94
record calls. The capture's cumulative LOSS snapshot also reached 94 recorder
drops, with zero failed DMA frames/records; 10,022 events decoded over ten seconds
and recording continued after the stall. A record sequence discontinuity is
expected from the rejected calls. One early envelope diagnostic, one frame gap
and the final truncation were also observed, so this is recovery evidence with
those limits, not a clean soak pass. The deliberate stall exists only in the
temporary overload fixture, not in production SDK or reference example sources.

After the no-copy change, the final normal FreeRTOS reference decoded 60,718
events in a 60-second capture: no CRC/envelope diagnostics, frame/record gaps or
device LOSS reports. The capture ended in a partial frame (`truncated: 1`), so
it is not described as wholly diagnostic-free. SHA-256:
`dc87cc2bb93f9d69b5c09fe284825055d47a368a5889e3dab8d7f39e6b53e21e`.
The exact ELF and map are saved as `inplace-reference.elf/.map`. The board is left
running that normal reference, rather than the overload or timing probe.

The six requested checks remain tracked as follows:

1. 1 kHz SDK hotspot measurement: section breakdown recorded; CPU target unmet.
2. Complete CPU accounting: overlap/entry/exit and independent time remain open.
3. Stack: task snapshots recorded; matched full attribution and MSP remain open.
4. Masked duration: instrumented estimate recorded; external confirmation open.
5. Long capture/overload/recovery: bare-metal 60-second and FreeRTOS 120-second
   captures and matching target/LOSS overload counts recorded. Boundary/early
   diagnostics and the full disconnect/reset/error/soak matrix remain open.
6. Other hardware: RTT, two-board SPI, physical fault retention and another MCU
   remain open; the connected F401 alone cannot establish them.

Local raw counters, sources, scripts, maps and logs are under
`build/hardware-session-20261113/` (profile-results-before/crc/encoding/normal921/
smallindices/clockfast/final-dma-cache/inplace JSON, stack-comparison JSON, mask
result JSON and captures).
The clockfast result describes the rejected experiment only.

## Verification and preservation

Final source verification:

- `python -m pytest -q -p no:cacheprovider`: 570 passed, 9 skipped.
- `python tools/run_legacy_tests.py`: 11/11 passed.
- `python -m pytest host/bridge/tests -q -p no:cacheprovider`: 79 passed.
- `cmake --preset host-debug`, `cmake --build --preset host-debug`,
  `ctest --preset host-debug --no-tests=error`: 60/60 passed.
- `python tools/check_repository.py`: passed; 394 original paths, 262 immutable
  files, 96 active links and 11 native source lists checked.
- `graphify update .`: refreshed 319 files, 1,941 nodes and 3,783 edges.
- `git diff --check`: passed.

The completed evidence archive is local and ignored:
`.cleanup-preservation-2026-11-13/sdk-optimization-final-evidence-20261113.zip`.
Its 605 entries include a member SHA-256 manifest; the ZIP CRC check passed.
Archive SHA-256:
`116d23ceb0f83c9f24c6aef8de4d059182af41deac9227c92583f0d337db8355`.
The earlier `sdk-optimization-measurements-20261113.zip` was made while a capture
was in progress and is not the final capture authority. The final archive keeps
the failed normal-reference captures as well as the successful repeats.

All production changes are in the SDK; temporary workload/measurement fixtures
are labeled under the ignored build session. No application/reference sources
were optimized to improve the reported SDK numbers. Personal untracked files
were not staged. No branch cleanup, push or publication was performed.
