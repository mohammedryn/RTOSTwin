# F401 UART DMA integration

The modern UART backend targets STM32F401xE USART2 TX using DMA1 stream6/channel4.
It is separate from the retained v1 HAL compatibility adapter. Other STM32 devices
or DMA routes are not inferred from their Cortex-M core name.

Compile `sdk/ports/stm32f4/uart_dma.c` with the selected SDK and pinned ST/CMSIS
headers, defining `STM32F401xE`. The application owns the USART2 clock, PA2 AF7 TX,
8N1 baud setup, DMA1 clock, stream reservation and interrupt priorities. It calls
`rtostwin_stm32f4_uart_dma_init()` after initialization and forwards its port's
TX function to `rtostwin_stm32f4_uart_dma_tx_start()`. No HAL callback, interrupt
vector, GPIO or clock initialization is installed by this helper.

Explicitly call `rtostwin_stm32f4_uart_dma_irq()` from the DMA1 stream6 handler and
`rtostwin_stm32f4_uart_dma_uart_irq()` from the USART2 handler. Also call bounded
`rtostwin_stm32f4_uart_dma_service()` regularly from an existing application
task/main loop, including when recording has stopped. Do not use another logger,
printf, HAL UART operation or DMA owner on this TX stream. The helper acknowledges
only stream6 DMA flags and controls only its TX-related UART bits. It does not
clear a shared NVIC pending bit or service unrelated receive causes.

Submission validates a nonempty complete frame and a span entirely within F401xE
SRAM, [0x20000000,0x20018000). It configures byte/direct/normal DMA, fences old
stream flags, reads idle UART TC, publishes ownership before enabling the reader, and
returns immediately. A prior active stream or unfinished UART drain returns BUSY
without ownership. The SR read followed by the first DMA write to DR clears TC
(RM0368 section 19.3.2). If no byte is written, idle TC remains set so a cancelled
or failed transfer can restart. SDK recording hooks never touch the peripheral.

On DMA completion/error the helper disables requests/interrupt sources and asks
the stream to stop. Disabling DMA is asynchronous: **the buffer stays owned until
EN reads zero**. Each service/IRQ call samples state once, with no waiting loop.
A stuck EN can retain ownership indefinitely; a timeout or `stop()` does not
make that memory safe to reuse. Application reset/escalation policy must respect
this constraint. Initialization is BUSY while ownership remains.

After normal DMA quiescence, success waits for USART TC (the final stop bit), then
notifies the SDK once outside the state lock. DMA FIFO/direct/transfer errors win
over a simultaneous completion flag and errors sampled after DMA EN clears. `rtostwin_stm32f4_uart_dma_cancel()` latches
failure and returns BUSY until DMA quiesces; repeated cancellation is safe. An
error/cancel can complete after reader quiescence even while the UART shifts a
last partial byte. The next transfer waits for TC, preserving wire ordering.
Partial transmission is not rolled back, and success does not prove host receipt.
The host retains malformed/truncated bytes and recovers using the normal protocol.

The reference [F401 application](../../examples/stm32f401re/README.md) explicitly
owns these resources and forwards both IRQs. Its existing task services the
backend every iteration and polls the SDK every second iteration. No telemetry
task is mandatory. Register operations occur under the SDK's saved interrupt-state
lock; mask duration, total DMA/CRC/IRQ CPU cost and hardware behavior are unmeasured.
Native tests inject delayed/stuck EN clearing, W1C flags and UART TC, verify exact
core ownership/failure counts, repeated BUSY/cancel and SRAM boundaries. A compiled
device fixture or linked reference firmware does not replace physical validation.

See the [hardware procedure](../../tests/hardware/uart_capture/README.md) and common
[capture command](capture.md). Run native checks with
`ctest --preset host-debug -R uart_dma --output-on-failure` after building.

Resources and disable/TC behavior follow
[ST RM0368](https://www.st.com/resource/en/reference_manual/rm0368-stm32f401xb-c-d-e-mb-reference-manual-stmicroelectronics.pdf),
DMA table28 and sections9.3.13–17/19, the pinned
[ST device definitions](https://github.com/STMicroelectronics/cmsis-device-f4/blob/5f41fb29d22773896c780052bf61e47fc924d524/Include/stm32f401xe.h),
and [NUCLEO UM1724](https://www.st.com/resource/en/user_manual/dm00105823-nucleo-f401re-user-manual-stmicroelectronics.pdf).
Verify actual board revision, solder bridges, supply/ground and receiver voltage.
