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
