# Single-core ports

Applications implement the four functions in `rtostwin/port.h`. No weak success
bindings are supplied. A manual binding must provide a coherent monotonic clock,
save/restore locking, and one nonblocking backend with explicit memory ownership.
The application owns peripheral initialization, vectors, callbacks and clocks.

The optional Cortex-M lock uses CMSIS `__get_PRIMASK`, `__disable_irq` and
`__set_PRIMASK`. It restores the saved mask rather than unconditionally enabling
interrupts. Ordinary IRQ callers may nest; NMI/fault and SMP writers are outside
this contract. Select `RTOSTWIN_CMSIS_HEADER` for the application's CMSIS header;
the default is `cmsis_gcc.h`. This source belongs to the application port and is
not automatically linked into the freestanding core archive.

Native tests replace only the CMSIS register access, exercising the actual lock
implementation for initially enabled/disabled masks and nested restoration.
Arm GNU 13.3.Rel1 compile probes for Cortex-M0+ and Cortex-M4 produce PRIMASK
read/disable/restore instructions without atomics or runtime helper calls.
Those probes are compile/inspection evidence; masked duration remains a hardware
measurement with the selected clock and recorder configuration.

Reference: [Arm CMSIS core register access](https://arm-software.github.io/CMSIS_6/main/Core/group__Core__Register__gr.html).

## Clock extension and epochs

`rtostwin/clock.h` supplies a bounded 32-bit counter extension. Its caller holds
the port lock around sampling and reading the 64-bit state. Unsigned raw-counter
subtraction covers one wrap. A second, independently monotonic guard detects
missed servicing: a gap exceeding the configured bound, a backward guard or an
unknown guard latches invalidity and returns `RTOSTWIN_TIME_UNKNOWN`. Only an
explicit reset makes that port clock usable again. A raw counter alone cannot
detect multiple missed wraps; using that same counter as the guard is invalid.

The guard's units are declared by the application. Choose a maximum gap strictly
shorter than one counter wrap, including guard quantization, drift and read jitter.
For an 84 MHz 32-bit DWT counter, a wrap is about 51 seconds; a separately extended
millisecond guard with a conservative one-second service bound is one possible
contract. The guard itself must remain coherent and monotonic across the relevant
sleep interval. A stopped/reset counter, changed frequency or invalid guard must
be reported explicitly; a frequent service guarantee alone does not detect resets.

After successful SDK init the clock epoch/frequency are unknown (zero). The
application announces the actual frequency with `rtostwin_clock_discontinuity`.
Each accepted announcement increments the epoch and saturating discontinuity
counter; epoch exhaustion returns `FULL` rather than silently reusing an epoch.
Sleep/clock changes require another announcement and any necessary physical-clock
reset. `get_clock_info` returns a coherent snapshot. These APIs establish the
epoch contract; wire replay and treatment of queued records arrive with framing.

## Choosing a physical clock and application bindings

The timer port (`clock_timer.c`) wraps an application-owned, free-running 32-bit
up-counter and the independent service guard. It works on no-DWT cores such as
M0+, assuming those bindings meet the declared clock contract. It initializes no
timer or interrupt. The optional DWT port (`clock_dwt.c`) requires explicit
`RTOSTWIN_DWT_AVAILABLE=1` and `RTOSTWIN_DEVICE_HEADER`; compilation fails without
the reviewed capability. Its opt-in init checks NOCYCCNT, enables trace/counting,
preserves CYCCNT and checks enable readback. Device-specific debug unlocking and
sleep behavior remain the board's responsibility. It does not assume all M-series
parts have a cycle counter or that a debugger keeps it running.

Select one `time_now` implementation and one lock. Each timer/DWT read holds the
saved-mask lock across guard/raw sampling and 64-bit extension, so IRQ updates
cannot tear software state. The application must also make the physical guard
read coherent. After an invalid interval: stop recording, reset the physical
clock extension, announce its frequency/reason, then resume. Automatic recovery
without an epoch announcement would conceal the unknown interval.


For a fully application-owned port, compile `sdk/ports/application/port.c` with
`RTOSTWIN_APPLICATION_HEADER` selecting the application's header. Start from
`bindings.example.h` and implement its four callbacks. Missing headers/functions
fail compilation/linking. This forwarding layer has no success stubs and does
not claim to initialize hardware. Applications may instead implement the four
port functions directly. An inline backend completion must mean its span is
already safe to reuse; `BUSY` means it owns nothing.
