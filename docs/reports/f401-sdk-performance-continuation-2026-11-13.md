# F401 SDK performance continuation — 2026-11-13

The under-1% total SDK CPU target remains **unmet**. This continues the
[earlier optimization report](f401-sdk-optimization-2026-11-13.md); its historical
results and unresolved diagnostics are retained. Fixed-workload SDK comparisons use the
existing minimal profile, Arm GNU 13.3.1 MinSizeRel, configured 84 MHz F401,
921600-baud UART DMA, one record per nominal 1 ms iteration, poll(4) every other
iteration and transport service each iteration. Production examples are unchanged.

## Reproduction and head workspace reuse

ST-LINK was initially absent; after reconnection the probe identified the same
NUCLEO-F401RE, serial 066FFF3433524B3043041619, revision Z, at 3.25 V.
Fresh unchanged a8667bf runs reproduced the old section sums:

| Revision/experiment | FreeRTOS section sum | Bare-metal section sum |
|---|---:|---:|
| Fresh a8667bf baseline | 3.01675% | 2.76669% |
| Preserve head when loss counters are unchanged | 2.95690% | 2.70553% |
| Also reuse the current epoch clock snapshot | 2.92218% | 2.67336% |
| Also fold four CRC bytes per loop | 2.82706% | 2.57944% |

The three production commits are `754df2d`, `8d7339f` and `85e88d7`.
The final section sums are about 6.3% / 6.8% lower than the fresh baseline.
Total additional linked flash is 148 bytes, with unchanged static RAM. This
pass makes no static-RAM saving claim. No compiler optimization level or
per-function optimization attribute changed.

No record-call failures occurred in these approximately six-second windows.
Exact profiling ELFs and maps are retained for all compared revisions. These inclusive sums
still contain the application's clock validation and can include overlapping
IRQ work; they are not total CPU certification.

The accepted head change compares the four loss counters under the existing
lock before constructing a LOSS payload. If unchanged, it leaves the union's
selected event intact and omits the redundant head peek. Ordinary producers only
append, and the service guard excludes another consumer/reset. A changed LOSS
snapshot still forces the reread when events must proceed despite further loss.
Flight always retains its original cursor/head-sequence check. No dynamic
provider is cached, no buffer/capacity changes and no additional masked batch copy
is introduced. Linked profiling images grow eight flash bytes with unchanged
data/BSS. This is a small improvement, not a route by itself to under 1%.

The new native regression failed on the old implementation's duplicate copies.
It passes with one read per event at the fixed two-event workload, an ISR append
after head selection, unchanged sequence/payload bytes, and further drops after
a LOSS report without starving/corrupting event delivery. Native CTest passed
61/61; ten focused Python storage/protocol/health/flight regressions passed.

Commit `754df2d` contains the head change. Its normal FreeRTOS reference capture
decoded 30,324 events/15,162 frames in 30 seconds, with no diagnostics, sequence
gaps or device LOSS; metadata was current. Raw SHA-256:
`446ac50b9b59e69b876ddfdbfecab2db286951968f295c72ae1e2968cda53c64`.
Full Python at that checkpoint passed 570 tests with 9 skips.

The next change avoids the historical clock lookup when the selected event's
epoch equals the coherent current snapshot. Older queued epochs still use the
history and announced-context fallback. This adds another eight linked flash
bytes and no static RAM. Its regression failed before the change and passes
with zero redundant current-epoch lookups and a verified historical frequency
after an epoch change. All 61 native and eight protocol/health/flight integration
checks passed. The approximately 0.03 percentage-point whole-section difference
includes code-placement effects in otherwise unchanged functions.

## Temporary stage probe

An ignored SDK copy adds ten stage counters; production source has no profiler.
In its FreeRTOS baseline sample, approximate mean cycles per prepare call were:

| Stage | Cycles |
|---|---:|
| Current clock/running/time snapshot | 265 |
| Initial head peek | 94 |
| Historical-context lookup/fallback | 85 |
| Replay scheduling | 58 |
| Transfer failure check | 40 |
| LOSS snapshot/change detection | 83 |
| Frame selection and transfer begin | 130 |
| Payload construction, including event rereads/encoding | 644 |
| Frame header and CRC | 1184 |
| Commit, state updates and consumption | 183 |

Markers change timing and code placement. These values locate work; they are
not exclusive calibrated costs or a sum to substitute for the normal workload.
The detail block was read after the outer counters, so their sample endpoints
differ. Both raw blocks remain preserved.

## Rejected CRC table experiment

A separate isolated RAM-input microbenchmark compares the retained folded CRC
with a 16-entry nibble table and 256-entry byte table, all under MinSizeRel.
Every measured result was checked against the retained CRC. At 74 input bytes,
mean cycles across 1000 calls were approximately 993 / 1590 / 1255 respectively.
The const tables occupy read-only flash (32/512 bytes), confirmed by exact ELF
symbols/disassembly. Neither table was selected: both were slower on this F401.
This is a target-specific rejection, not a claim about every MCU.

The first microbenchmark accidentally retained board-service section counters,
which contaminated the nibble candidate's zero-length slot. The isolated repeat
removes that counter writer in temporary benchmark firmware; it is not a change
to the application workload used for SDK comparisons. Both runs are retained.
The reused runner prints a meaningless `upper_section_percent` for these CRC
arrays; that field has no CPU-accounting interpretation and is not used here.

A subsequent branch-amortization comparison retained the same algebraic byte
operation. Two-byte unrolling measured approximately 927 cycles at 74 bytes;
four-byte unrolling measured approximately 827 cycles. The selected production
four-byte version measured 828 cycles, passing an experimental 900-cycle budget
that the old 993-cycle function failed. It grows the profiling images by 132
flash bytes with no data/BSS; disassembly saves four registers instead of two,
adding eight bytes to this function's stack. This explicit memory trade-off
is kept for its measured CPU benefit. No compiler settings/attributes change.
All 61 native and eight protocol/health/flight checks passed, including the
independent reference, frozen frames, overlap tests, all two-byte inputs and
327,680 additional unaligned full-block/tail checks. The complete pipeline
section improvement is approximately 0.095 percentage points, far smaller than
the reduction needed to achieve under 1%.

## Overlap-aware accounting probe

A different temporary fixture atomically samples CYCCNT and a cumulative IRQ
body counter at each foreground boundary. It wraps UART, DMA and SysTick bodies;
nested measured IRQ cycles are subtracted from the outer handler before adding
them to the aggregate. This avoids summing the same measured body twice. The
application clock check has its own column and is not included in the SDK-body
sum. The workload cadence and compiler settings are unchanged.

With the head change, raw overlap-adjusted instrumented body sums were 2.86777%
FreeRTOS and 2.86736% bare metal. Empty stamp-pair calibration over 1000 samples
was approximately 26 cycles (range 26–30 / 26–28). No calibration subtraction is
presented as exact: the wrappers add work and alter code placement. The separate
FreeRTOS application clock section was 0.25119%, including its instrumentation.

This improves accounting coverage but does **not** close complete CPU accounting.
Exception entry/exit, wrapper prologues/epilogues, PendSV, startup attribution,
instrumentation perturbation and SWD snapshot consistency remain limitations.
The observed foreground overlap was only 189 measured IRQ cycles in the
FreeRTOS run and zero in the bare-metal run; overlap was not the main cause of
the previous approximately 3% result. No independent timing instrument was used.

On final production source the raw overlap-adjusted probe body sums were
2.73830% FreeRTOS and 2.75770% bare metal. Empty-pair calibration remained about
26 cycles; it is retained as evidence rather than silently subtracted. The
FreeRTOS application clock section was separately 0.25123%. Its raw call count
differs from the iteration snapshot by one: SWD reads are not an atomic capture
of all foreground counters. These are approximate instrumented measurements.
The SysTick vector and SDK IRQ wrappers are in the saved exact probe ELF.

The less intrusive final FreeRTOS section breakdown is record 0.53342%, poll
1.71214%, transport service 0.11902%, application baseline clock 0.21610%, and
UART/DMA bodies 0.24639%. Removing the application's clock column alone leaves
about 2.611%; it does not establish complete SDK attribution or meet 1%.
The inclusive sum is about 2,374 cycles/event versus the 840-cycle/event budget
at configured 84 MHz and 1,000 events/s. Frame preparation remains the main
optimization opportunity. Neither this evidence nor rejection of a few
candidates proves the target impossible.

## Other rejected candidate

An ignored encoder copy assembled four explicitly little-endian bytes in a
local array and copied them with fixed-size memcpy. On M4 it saved 12 linked
flash bytes and approximately 0.016 percentage points of section time, but the
actual wire-store function reserved another eight stack bytes and used a native
word store. M0+ compiled to byte stores. The small measured benefit did not
justify another helper stack frame in this pass; production encoding remains
the fixed-shift implementation. The candidate's exact source/ELFs/maps and
`profile-results-portable-store.json` are retained; they are not accepted results.

## Final memory, stack and masking

A matched nominal 1 ms FreeRTOS pair uses identical measurement scaffolding,
with event recording/polling compiled out/on. Shared board, clock and UART DMA
initialization remain in the baseline:

| Image | text | data | BSS |
|---|---:|---:|---:|
| Baseline | 5284 | 12 | 4128 |
| Recording enabled | 10152 | 12 | 5048 |
| Increment | 4868 | 0 | 920 |

These are paired-image deltas, not universal standalone SDK costs. Both task
stacks have 1024-byte capacity. The baseline touched 92 bytes and enabled image
296 bytes, an observed difference of 204. The CRC function's additional eight
saved-register bytes do not increase this observed whole-task maximum; another
path already sets the peak. This observation is not proof for arbitrary callers.

A further temporary startup copy fills the actual top-of-RAM 2048-byte MSP
region before SystemInit or any C call, without changing production startup.
After six seconds of the same 1 ms matched workload, baseline/recording touched
136/152 bytes: an observed 16-byte difference including startup and observed
interrupts. This improves the prior missing MSP evidence; arbitrary interrupt
nesting, other profiles, unusual call sites and worst-case bounds remain open.
Do not equate these fill-pattern snapshots with a certified stack limit.

The runtime-only masked-region probe observed 421 cycles, approximately 5.01 us,
after clearing startup counters. It includes instrumentation and omits some
boundary instructions. It does not establish the 2 us goal, an exact maximum
or WCET; the four-cycle difference from the older 425-cycle probe is not claimed
as a meaningful mask improvement.

## Final captures, recovery and early-diagnostic investigation

| Capture | Decoded events / frames | Gaps and LOSS | Diagnostics |
|---|---:|---|---|
| Normal FreeRTOS, 120 s | 121366 / 60683 | No frame/record gaps or device LOSS | None observed; metadata current |
| Normal bare metal, 60 s | 60646 / 30323 | One frame gap; no record gap or device LOSS | One early CRC, ending truncation; final metadata not current |
| Deliberate drain stall, 10 s | 10020 / 5007 | One frame gap and expected record gap; cumulative drops 94 | One early CRC, ending truncation; final metadata not current |

The temporary overload fixture keeps recording during a 100-iteration drain
stall. The SWD counter reads 0x5e (94 rejected calls); cumulative LOSS snapshots
progress from 92 to 94 drops with zero failed DMA frames/records. Recording
continues afterward. The diagnostics mean this is recovery evidence, not a clean
soak pass. The stall is absent from production SDK and example sources.

Raw SHA-256 values, in table order:

- `1f600c307bdc0d6fb5d2742ad9d6112e9a59e1ae5f8f3e19217747400541041f`
- `da36fc49b0e5ac076d7a8d9a71842e032dc51e802c2e4caac6929d7d729c83bd`
- `6ad6cd5cbf4a29471e8d10f74d5c8aa28f0652e654065caf93afc4a9668f5cc3`

Byte-level inspection narrows the early CRC observation. The bare capture
starts with a valid frame 60,809 and partial frame 60,810 from the preceding run,
then valid frame 119 from the reset run; its bad candidate begins at byte 78.
Overload starts with valid frames 30,442/30,443 and partial frame 30,444, then
valid frame 148; its bad candidate begins at byte 156. Thus the saved prefixes splice pre-reset high-sequence bytes
into the new low-sequence stream. The chunk-level diagnostics at 2,154/2,392 bytes
are not the exact bad-frame offsets. Which adapter/driver layer retained or
lost those boundary bytes has not been established; no independent wire analyzer
was used. This is narrower evidence than assuming ongoing CRC corruption, but
does not justify removing the diagnostics or declaring a reset/capture fix.

Two later 10-second captures reopen COM11 without flashing or resetting the
restored normal reference. They decode 10,084/10,096 events, with no CRC, envelope,
sequence gaps or device LOSS; both retain an ending truncation and final
metadata_current false. Their hashes are
`547afa3b433d61d553a82e1a7d35aaf2427042a6cc4b5778e9b14c8734853b93`
and `c43be8ae41bc698efedd4f2a5bf4b9311adec4a48fb33d718da10c2d4a0bac30`.
Both clean and failing prefixes are preserved. No input flush, raw-byte deletion,
decoder relaxation or unreported warmup exclusion was used.

After the MSP experiments the exact normal reference was restored again and
the reopen captures observed it running. Final ELF SHA-256:
`fb4cee893d6ddbdb8c4c77d63d684288a1bf0cd0f7ed29fde41ca9845705bc6a`.
Artifact: `final-reference-120s.elf/.map`; production source is unchanged after
85e88d7 (266bf97 only corrects tests). The board is left in normal FreeRTOS UART
operation, not profiling, masking, overload or stack-fill firmware.

## Verification and open gates

- Full Python: 570 passed, 9 skipped at the final production-source checkpoint.
- Explicit legacy C: 11/11; explicit bridge pytest: 79/79.
- Final host-debug configure/build/CTest: 61/61, with no empty selections.
- Repository preservation: 394 paths, 262 immutable files, 96 active links and 11
  native source lists passed. Whitespace checks passed.
- Independent review of the three production commits found no runtime defect.
  Its capacity 32 test finding was reproduced and corrected in 266bf97, with
  explicit fixture guards and real minimal/trace 32/trace 54 verification.

Remaining gates include total calibrated CPU (and the still-unmet under-1%
goal), independent timing/event-count evidence, stack/masking bounds, the full
disconnect/reset/cancel/error and long-soak matrix, and physical RTT/two-board
SPI/fault retention/another MCU. The 2 us mask goal is not established.
This pass improves software and F401 evidence; it does not complete release
acceptance or establish that only hardware work remains.

## Local evidence

New artifacts live under `build/hardware-session-20261113-next/`, separate from
all older labels and archives. `profile-results-resume-baseline.json` and
`profile-results-steady-head.json` contain the fixed-workload section runs;
`detail-*-detail-baseline-detail.bin` contains stage observations;
`profile-results-crc-isolated.json` contains the CRC comparison;
`profile-results-steady-account.json` contains overlap/calibration counters.
Setup/run scripts and temporary source copies are retained alongside them.

Final local archive:
`.cleanup-preservation-2026-11-13/sdk-performance-continuation-evidence-20261113.zip`.
It contains 816 entries, including the exact SDK/example source snapshot,
per-experiment firmware/maps, build recipes, raw counters, successful and failed
captures, scripts and a per-member SHA-256 manifest. ZIP CRC and every member's
hash were verified. Archive SHA-256:
`585c89ba7a982286a017fbfd477b102ad6fdc875be5eae8b350b9440f159c26d`.
The earlier final optimization archive's hash was checked unchanged. Final report
and ledger documentation live in Git outside this archive to avoid a
self-referential archive hash. Nothing was pushed or published, no worktree or
branch was removed, and personal untracked files were not staged.
