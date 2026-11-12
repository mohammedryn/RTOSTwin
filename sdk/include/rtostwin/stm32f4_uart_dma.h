#ifndef RTOSTWIN_STM32F4_UART_DMA_H
#define RTOSTWIN_STM32F4_UART_DMA_H
#include <rtostwin/types.h>
#ifdef __cplusplus
extern "C" {
#endif
/* F401xE only: exclusive USART2 TX / DMA1 stream6 channel4. Application owns
 * clock/pin/UART/NVIC initialization and explicitly forwards both IRQs below.
 * No HAL callback/vector installation or system-clock initialization here. */
rtostwin_status_t rtostwin_stm32f4_uart_dma_init(void);
rtostwin_status_t rtostwin_stm32f4_uart_dma_tx_start(const uint8_t *data, size_t length);
void rtostwin_stm32f4_uart_dma_irq(void);
void rtostwin_stm32f4_uart_dma_uart_irq(void);
/* Call repeatedly from the application task/main loop, including while stopped
 * or cancelling. Each call samples hardware without waiting. BUSY retains the
 * accepted span; a permanently stuck DMA EN never grants source reuse. */
rtostwin_status_t rtostwin_stm32f4_uart_dma_service(void);
/* Idempotent while owned; confirms failure only after DMA EN reads zero.
 * Partial bytes may already be on the wire. Never reset/reuse memory on BUSY. */
rtostwin_status_t rtostwin_stm32f4_uart_dma_cancel(void);
#ifdef __cplusplus
}
#endif
#endif
