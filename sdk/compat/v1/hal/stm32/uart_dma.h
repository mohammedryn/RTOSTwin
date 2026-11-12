/**
 * @file uart_dma.h
 * @brief STM32 HAL UART + DMA low-level driver interface.
 *
 * Provides a hardware-specific abstraction for non-blocking DMA-driven
 * UART transmission. Only this file (and uart_dma.c) should ever call
 * STM32 HAL functions directly. All other agent modules go through
 * transport.h instead.
 */

#ifndef RTOSTWIN_UART_DMA_H
#define RTOSTWIN_UART_DMA_H

#include <stdint.h>
#include "stm32f4xx_hal.h"

/**
 * @brief Initialize USART2 + DMA for telemetry output.
 *
 * Hardware initialization remains application-owned; this hook does not
 * reconfigure clocks, pins, UART or DMA.
 */
void stm32_uart_init(void);

/**
 * @brief Non-blocking transmit via DMA.
 *
 * Hands the buffer to the DMA controller and returns immediately.
 * The caller must ensure the buffer remains valid until the DMA
 * transfer completes (i.e., it must be a static or persistent buffer).
 *
 * @param buf  Pointer to the data to send.
 * @param len  Number of bytes to send.
 * @return  0  on success (DMA transfer started).
 * @return -1  if DMA is already busy with a previous transfer.
 */
int stm32_uart_send_dma(const uint8_t *buf, uint16_t len);

/**
 * @brief Check if the DMA UART peripheral is currently busy.
 *
 * @return 1 if busy (transfer in progress), 0 if idle.
 */
/* Forward application callbacks only after HAL releases the DMA span. */
void rtostwin_stm32_uart_tx_complete(UART_HandleTypeDef *uart);
void rtostwin_stm32_uart_tx_error(UART_HandleTypeDef *uart);

#endif /* RTOSTWIN_UART_DMA_H */
