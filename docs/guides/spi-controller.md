# SPI controller application binding

The portable controller implements the [SPI capture link](../protocol/spi-link.md).
It does not configure a device, pins, SPI mode, DMA, interrupts or a target board.
The repository includes an opt-in Nucleo-F401RE controller binding and a
MSPM0G3507 LaunchPad peer firmware example; their wiring and configured clocks are
listed in the [peer board guide](../../examples/spi_receiver/ti_mspm0g3507/README.md).
The application selects `spi_bindings.example.h` as its application port binding,
configures the controller once the callbacks and context are ready, and calls
`rtostwin_spi_service()` from its existing task or main loop. Select only one
transport owner. The context and callbacks must remain valid until idle.

The signal callback samples READY, DONE and ACCEPT coherently. The CS callback
asserts or releases the dedicated chip select. The start callback receives three
immutable segments (length, original complete frame, CRC) and a nonzero token.
An OK return owns all segments until `rtostwin_spi_complete(token, success)`
confirms DMA and the SPI shifter have stopped; any other return retains nothing.
The cancel callback requests cancellation and must return promptly; it does not
itself release ownership. Completion can be inline or from an ordinary IRQ and
only latches a result. Service performs at most one phase per call, outside the
SDK interrupt mask. Application callbacks must be nonblocking and must not call
service recursively. The clock callback supplies a valid monotonic 64-bit tick
count at a fixed frequency; configure a finite timeout in those same ticks. A
clock failure, rollback or deadline expiry fails the transaction. A stuck driver
can retain the source indefinitely until it confirms quiescence.

READY reserves a peer slot before the controller accepts a frame. The controller
waits for READY and DONE both low after CS assertion before starting the shift;
only fresh DONE/ACCEPT after CS release completes successfully. A failure after
acceptance may nevertheless have committed at the peer. The SDK does not blindly
retry that frame. Success means the peer queued it, not that a host received it.
The F401/MSPM0 images cross-compile and link with the pinned toolchains; no
physical capture, logic trace or measured timing has been produced for this binding.
