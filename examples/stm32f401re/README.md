# STM32F401RE reference firmware

Status: UART example flashed and captured on a NUCLEO-F401RE; see the
[hardware session report](../../docs/reports/f401-hardware-session-2026-11-13.md).
Full hardware, performance and release gates remain open.
The application exercises SDK lifecycle, static FreeRTOS tasks, clock servicing,
an LED and application event0x8000. Its existing application task records once per
iteration and calls bounded poll(4) every second iteration, with no telemetry
task. It delays one tick per iteration at the configured1kHz tick; this is nominal
spacing, not a measured1kHz workload or a guaranteed2ms service deadline.
A compiled UART backend alone is not evidence of a captured stream or the release
CPU budget.

Provision the exact dependencies in [the lock](../../dependencies.lock.json)
using [the dependency guide](../../docs/guides/dependencies.md). With CMake/Ninja
on PATH, substitute absolute paths for `<repo>`, `<tools>` and `<deps>`:

```text
cmake -S examples/stm32f401re -B build/stm32f401re -G Ninja -DCMAKE_BUILD_TYPE=MinSizeRel "-DCMAKE_TOOLCHAIN_FILE=<repo>/cmake/toolchains/arm-none-eabi.cmake" "-DRTOSTWIN_TOOLCHAIN_BIN=<tools>/bin" -DRTOSTWIN_CPU=cortex-m4 -DRTOSTWIN_FLOAT_ABI=hard -DRTOSTWIN_FPU=fpv4-sp-d16 "-DFREERTOS_KERNEL_PATH=<deps>/FreeRTOS-Kernel" "-DCMSIS_ROOT=<deps>/CMSIS_5" "-DSTM32_DEVICE_ROOT=<deps>/cmsis-device-f4"
cmake --build build/stm32f401re
```

Outputs: `firmware.elf`, `firmware.bin`, `firmware.map` and a GNU build ID. Startup
and system initialization are the pinned ST sources; the linker script and board
configuration are application-owned. No CubeIDE workspace, generated private
path or network access is required after provisioning. The linker reserves a
2048-byte main-stack allowance; actual stack high-water use remains unmeasured.

The board code assumes a fresh-reset NUCLEO-F401RE, 2.7-3.6V supply and default
HSI16 source. It configures PLL84, APB1=42MHz, PA5 LED and PA2/AF7 USART2 TX.
Clock-ready loops have finite iteration budgets and fail into the assertion
marker; a bootloader clock handoff is rejected rather than silently reconfigured.
USART2 TX/vector belong exclusively to this example. Use common ground and a
compatible 3.3V UART receiver; target baud921600,8N1. Integer baud division and
HSI tolerance require actual capture validation. Do not flash automatically.

The UART backend now uses exclusive DMA1 stream6/channel4 and explicitly forwarded
DMA/USART IRQs. Its existing application task also services disable progress each
iteration. It returns BUSY before another acceptance and retains bytes until DMA
is quiescent, then waits for UART TC on success. Cancellation/error reports failure
only after DMA stops reading. See the [DMA ownership guide](../../docs/guides/uart-dma.md).
The session captured and decoded UART frames on the F401. Broader DMA error,
cancellation, timing and hardware validation remain open. No host acknowledgment
is inferred from the UART completion flag.

UART remains the CMake default. The opt-in reference SPI controller is selected
with `-DRTOSTWIN_REFERENCE_TRANSPORT=SPI`; it uses SPI2 mode 0, MSB-first at
APB1/256, bounded SPI interrupts plus service from the existing application task,
and PC0/PC1/PC2 as
READY/DONE/ACCEPT inputs with pull-downs for a disconnected-safe low state. It
does not use DMA. Pair it with the
[MSPM0G3507 SPI peer](../spi_receiver/ti_mspm0g3507/README.md); that guide documents
the duplicate CS wire, board pin mapping, calculated SCK and host export. The
images cross-compile, but no SPI hardware capture or measured timing is claimed.

The event arguments are the iteration counter and nominal service spacing in
ticks. FULL and transport backpressure do not halt the application. Inspect
rtostwin_example_record_status, rtostwin_example_poll_result and SDK statistics
for refusals/drops; UART completion remains interrupt-driven. Actual capture,
overload recovery, timing and stack use must be measured on the board.

DWT timestamps are active CPU cycles at84MHz; no tickless/deep sleep is enabled.
The separate64bit RTOS millisecond guard is read coherently under PRIMASK and
serviced every application tick, with a one-second bound. The contract assumes
tick interrupts are serviced and no unannounced clock/reset/debug/sleep interval.
Hardware validation must check that assumption and missed-interrupt behavior;
an interrupt-derived guard cannot prove time during arbitrary prolonged global
masking. Reset the clock extension and announce a new epoch after discontinuity.

References: [ST RM0368](https://www.st.com/resource/en/reference_manual/rm0368-stm32f401xbc-and-stm32f401xde-advanced-armbased-32bit-mcus-stmicroelectronics.pdf),
[ST device/startup sources](https://github.com/STMicroelectronics/cmsis-device-f4/tree/v2.6.10),
and [port contract](../../docs/architecture/ports.md). Upstream notices remain
with the provisioned source; retain them when redistributing firmware.
