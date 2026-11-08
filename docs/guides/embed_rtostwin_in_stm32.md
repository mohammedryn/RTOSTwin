# Integrating the v1 compatibility agent into STM32 firmware

This guide describes the existing FreeRTOS/STM32F4 agent. The portable API and command-line board examples are subsequent SDK work. Any application build system can use these explicit source and include lists; an IDE is optional.

## Include directories

Put the application's directory containing its own `rtostwin_config.h` first:

```text
<application-config-directory>
<repo>/sdk/compat/v1/include
<repo>/sdk/compat/v1
<repo>/sdk/compat/v1/core
<repo>/sdk/compat/v1/hal/stm32
<repo>/protocol/v1
<application FreeRTOS, port and STM32F4 HAL include directories>
```

Copy `sdk/compat/v1/config/rtostwin_config_template.h` into the application as `rtostwin_config.h`. For an unchanged repository baseline only, add `sdk/compat/v1/config/default` as the last configuration include directory. Do not edit repository defaults to configure an application.

## Source files

```text
sdk/compat/v1/rtostwin.c
sdk/compat/v1/core/snapshot.c
sdk/compat/v1/core/encoder.c
sdk/compat/v1/core/framer.c
sdk/compat/v1/core/measurement.c
sdk/compat/v1/core/profiler.c
sdk/compat/v1/core/transport.c
sdk/compat/v1/freertos/hooks.c
sdk/compat/v1/hal/stm32/dwt.c
sdk/compat/v1/hal/stm32/uart_dma.c
```

Do not add test mocks to a firmware build. `main.c` in the compatibility directory is an old entry-point shim, not an application startup file. With the default compatibility API enabled, `rtostwin.c` supplies `StartTelemetryAgent()` itself. Avoid duplicate implementations.

## Application integration

The application supplies FreeRTOS, its configuration/port, STM32F4 HAL, startup/linker code, initialized UART/DMA and `huart2`. Coordinate ownership of idle/overflow hooks with `freertos/hooks.c`; do not define competing hooks or overwrite application behavior. Coordinate UART callbacks and keep diagnostic text separate from binary telemetry.

The transmitter requires exclusive USART2 transmit ownership, byte-oriented framing and normal (not circular) DMA. Do not share this stream with `printf` or another transmitter. Preserve application callback bodies and forward their events:

```c
#include "uart_dma.h"
/* Inside the existing HAL_UART_TxCpltCallback: */
rtostwin_stm32_uart_tx_complete(huart);
/* Inside HAL_UART_ErrorCallback or confirmed HAL_UART_AbortTransmitCpltCallback: */
rtostwin_stm32_uart_tx_error(huart);
```

Forwarders ignore other handles and retain memory while HAL reports active TX. A receive error alone cannot release TX memory. An abort request is not completion: forward only after HAL stops DMA and releases transmit ownership. Without forwarding, subsequent sends remain BUSY. Host tests do not establish physical DMA correctness on a board.

```c
#include "rtostwin.h"

/* After required hardware initialization, with task creation permitted: */
(void)rtostwin_init();
(void)rtostwin_start();
/* The application starts/runs its scheduler. */
```

The existing implementation creates a FreeRTOS task with `xTaskCreate()`. Its startup allocation, task stack and actual platform dependencies must be accounted for. This compatibility implementation does not yet satisfy the future SDK's no-required-task contract.

Current v1 health requires `configUSE_TRACE_FACILITY=1`, `configGENERATE_RUN_TIME_STATS=1` and `INCLUDE_xTaskGetIdleTaskHandle=1` in the application's FreeRTOS configuration, a single core and a 32-bit runtime counter. The application supplies the actual runtime clock configuration and validates its frequency, wrap and sleep behavior. Capture occurs in the running telemetry task; initialization does not query an idle handle before the scheduler starts. Initial or invalid intervals are not published as measured CPU values.

Set `RTOSTWIN_ENABLE` to zero in application configuration to use the existing disabled lifecycle API. This does not prove that arbitrary separately compiled objects disappear from a firmware image; inspect the actual link map.

## Validation boundary

P0 preserves v1 bytes and runtime statements, and exercises native suites with mocks. It does not fix CPU accounting, DMA ownership or loss recovery. Read the [compatibility boundary](../architecture/compatibility-baseline.md) and the [protocol](../protocol/v1.md).

The complete external historical board project is not tracked. After updating an external project's source/include references, build and validate that project separately before treating its firmware as migration-verified. Raw historical proof remains under `evidence/`.
