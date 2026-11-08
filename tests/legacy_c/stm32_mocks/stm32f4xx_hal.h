#ifndef TEST_STM32F4_HAL_H
#define TEST_STM32F4_HAL_H
#include <stdint.h>
typedef enum { HAL_OK = 0, HAL_ERROR = 1, HAL_BUSY = 2 } HAL_StatusTypeDef;
typedef enum {
    HAL_UART_STATE_READY = 0x20, HAL_UART_STATE_BUSY_TX = 0x21,
    HAL_UART_STATE_BUSY_RX = 0x22, HAL_UART_STATE_BUSY_TX_RX = 0x23
} HAL_UART_StateTypeDef;
typedef struct { HAL_UART_StateTypeDef state; } UART_HandleTypeDef;
HAL_UART_StateTypeDef HAL_UART_GetState(UART_HandleTypeDef *uart);
HAL_StatusTypeDef HAL_UART_Transmit_DMA(UART_HandleTypeDef *uart, uint8_t *data, uint16_t length);
#endif
