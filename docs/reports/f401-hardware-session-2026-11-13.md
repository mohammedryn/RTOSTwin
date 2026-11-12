# NUCLEO-F401RE hardware session — 2026-11-13

This is partial hardware evidence, not whole-project or release acceptance.
The connected probe was ST-LINK V2J47M34; the target identified as STM32F401xD/E,
revision Z, with 512 KiB flash, target voltage about 3.25 V. UART used its ST-Link
virtual COM11 at 8N1. The original 512 KiB flash image was read before programming
and is retained locally as `build/hardware-session-20261113/flash-before.bin`,
SHA-256 `e2f3763a6efa917c6a5efb2adcbcbd53f6bd718fffe8b6a329d56f9b7bb`.

## Findings and corrections

1. The reference firmware's `.note.gnu.build-id` preceded the reset vector in
   both board linker scripts. The F401 reset PC was `0x14`, confirmed with Arm
   GDB and SWD. Explicitly place the build ID after the vector table; the F401
   now boots and the MSPM0 layout is compile/link checked only.
2. F401 board initialization waited for VOSRDY before enabling PLL. The physical
   board stopped at the initialization assertion with the PLL off and VOSRDY
   low. Enable PLL, wait for lock and voltage scale readiness, then select it as
   system clock. See ST RM0368 voltage scaling and clock sections.
3. Reading DWT capability before enabling trace access made the clock init
   depend on debugger state. Enable TRCENA first. The subsequent cold-start test
   reached the application; the change has a native ordering regression.
4. CLI serial capture repeatedly set the same pySerial timeout. With a continuous
   byte counter, the old CLI recorded 231 discontinuities in 460,895 bytes;
   direct pySerial without timeout changes recorded zero in 468,673 bytes. An
   independent direct pySerial experiment setting the same timeout on every read
   recorded 220 discontinuities in 462,414 bytes. Avoiding redundant settings
   reduced a CLI raw capture to two discontinuities in 466,750 bytes, both near
   its end. A further change polls already-buffered bytes near a shorter deadline
   without reconfiguring the port. A repeated hardware byte-counter run captured
   466,530 consecutive bytes with zero discontinuities. An earlier run immediately
   after changing firmware/baud began with 17 nonconsecutive stale bytes before a
   continuous sequence; open/baud-change boundaries remain worth further study.

## Captures

All raw captures, reports, binaries, temporary measurement sources, build maps,
flash logs and register-read logs are under `build/hardware-session-20261113/`.
The selected evidence is also retained in the local ignored archive
`.cleanup-preservation-2026-11-13/f401-hardware-evidence-20261113.zip`, SHA-256
`8c32bfcdee7f4ef4a23db592bd165994bc6340d899ca837a97544311cb2e7334`;
its ZIP CRC check passed for 254 files. The build directory may be cleaned by
normal build cleanup. A supplementary local archive,
`.cleanup-preservation-2026-11-13/f401-hardware-supplement-20261113.zip`, contains
the deadline captures, optimized firmware and measurements; SHA-256
`3ce81b359323db17af4cf229dd5bb1dd80010d9fd32b5218041d6bedf4d3b3bd`, ZIP CRC
check passed for 22 files. A fresh debugger session can
perturb the device; the reported capture data was collected without one attached.

| Case | Configuration | Duration | Observed result |
|---|---|---:|---|
| FreeRTOS reference after fixes | 921600 baud, nominal 1 ms application delay | 15 s | 15,156 decoded events; no CRC/envelope diagnostics, sequence discontinuities or device LOSS reports |
| FreeRTOS reference after fixes | Same | 60 s | 60,752 decoded events; one envelope diagnostic near capture start and one frame-sequence discontinuity; no record-sequence discontinuities or device LOSS reports |
| FreeRTOS reference after deadline fix | Same | 60 s | 60,734 decoded events; no observed CRC/envelope diagnostics, sequence discontinuities or device LOSS reports |
| Bare-metal measurement example | 460800 baud, nominal 5 ms loop | 15 s | 3,038 decoded events; no CRC/envelope diagnostics, sequence discontinuities or device LOSS reports |

The 60-second raw SHA-256 is
`925798d663edafb991d761d4fdc8047ffd5744e85051280a055f65f85335e29e`.
The repeat after the deadline fix is
`91787583d7883c64fe9e7fafce53ebb5005d4d5aff12e1d1c552dc21a9245771`.
An incomplete first frame can occur when joining an already-running stream; the
observed initial envelope diagnostic must not be silently removed or counted as a
clean release gate. There was no independent event generator or independent
timing reference in this session.

## Preliminary on-board comparison

Four temporary F401 builds used the same clock, UART/DMA initialization and
measurement scaffolding with SDK recording/polling on or off. Both workloads
used a nominal 5 ms iteration; the enabled version records every iteration and
polls up to four records every other iteration. The bare-metal loop services its
transport on each iteration; the FreeRTOS example uses an existing task. Arm GNU
13.3.1, hard-float M4, minimal SDK profile, empty CMake build type (unoptimized)
and 460800 baud were used. The configured 84 MHz HSI/PLL clock was not measured
independently. Linked `size` output includes each complete image, the common
reserved 2048-byte main stack in BSS and measurement scaffolding.

| Workload | SDK calls | text / data / BSS bytes | Iterations | Mean measured section | Observed maximum | Section cycles / elapsed cycles |
|---|---|---|---:|---:|---:|---:|
| FreeRTOS | off | 8200 / 12 / 4136 | 1235 | 0.18 µs | 0.18 µs | 0.0036% |
| FreeRTOS | on | 15720 / 16 / 5064 | 1233 | 147.55 µs | 438.62 µs | 2.95% |
| Bare metal | off | 2976 / 8 / 2168 | 1236 | 0.18 µs | 0.18 µs | 0.0036% |
| Bare metal | on | 10900 / 12 / 3096 | 1231 | 146.87 µs | 436.79 µs | 2.94% |

The measured section wraps `rtostwin_record` and, every other iteration,
`rtostwin_poll`; it includes measurement overhead and any interrupts that occur
within the window. It excludes SDK work outside that section, including transport
service and interrupt work at other times. It is not total SDK CPU utilization,
an independent elapsed-time measurement, a worst-case execution time, or a stack
high-water result. The enabled-minus-baseline linked differences are 7,524 flash
bytes (text+data) and 932 static RAM bytes (data+BSS) for FreeRTOS; 7,928 and 932
bytes respectively for bare metal. The baseline still includes the common board,
clock and UART/DMA initialization, so these are differences between these paired
builds, not universal SDK costs. Both flash differences exceed the plan's 6 KiB
minimal threshold in this unoptimized experiment; a correctly configured release
measurement remains necessary before judging the formal budget.

The same paired sources were rebuilt with `CMAKE_BUILD_TYPE=MinSizeRel` and run
for approximately six seconds each. The configured clock and instrumentation
boundaries were unchanged:

| Workload | SDK calls | text / data / BSS bytes | Iterations | Mean section | Observed maximum | Section cycles / elapsed cycles |
|---|---|---|---:|---:|---:|---:|
| FreeRTOS | off | 5284 / 12 / 4128 | 1237 | 0.083 µs | 0.083 µs | 0.0017% |
| FreeRTOS | on | 10004 / 16 / 5064 | 1235 | 55.22 µs | 156.58 µs | 1.10% |
| Bare metal | off | 1912 / 8 / 2160 | 1233 | 0.083 µs | 0.083 µs | 0.0017% |
| Bare metal | on | 6840 / 12 / 3096 | 1233 | 55.12 µs | 156.19 µs | 1.10% |

The optimized enabled-minus-baseline differences are 4,724 flash bytes and 940
static RAM bytes for FreeRTOS, and 4,932 flash bytes and 940 static RAM bytes
for bare metal. These are linked-image differences under this particular paired
setup, with shared board/transport initialization in both baselines. The measured
section alone is about 1.10% of configured elapsed cycles and includes any
interruptions during the section; it omits service and IRQ work outside that
section. It therefore cannot establish the plan's whole-SDK CPU budget of 1%.
The 6 KiB/1 KiB static targets cannot be certified from these partial accounting
figures without the specified release setup and remaining stack/timing evidence.

The board was left running the flashed F401 UART reference image, ELF SHA-256
`be82f71542165c8ba84e8f631dc2d499b41bfb8a447d0e0a03f00aac72c0da58`.
After the fixes, the full Python suite passed 568 tests with 9 skips; the legacy
C runner passed 11/11, bridge pytest passed 79/79, host-debug CTest passed 59/59,
and the repository integrity check passed. The test results are software
evidence and do not replace the physical gates described above.
The examples demonstrate actual event recording and host decoding rather than a
measured improvement to application performance. A before/after diagnostic case
with independently confirmed bottleneck/fix, optimized builds, whole-system CPU,
stack high-water, masked interrupt duration, physical RTT/SPI and additional MCU
tests remain open. Pwndbg was not installed; the available Arm GDB was used.
