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
