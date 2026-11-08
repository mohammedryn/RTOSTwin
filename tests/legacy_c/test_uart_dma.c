#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include "stm32f4xx_hal.h"
#include "transport.h"

void rtostwin_stm32_uart_tx_complete(UART_HandleTypeDef *uart);
void rtostwin_stm32_uart_tx_error(UART_HandleTypeDef *uart);
UART_HandleTypeDef huart2 = {HAL_UART_STATE_READY};
static const uint8_t *dma;
HAL_UART_StateTypeDef HAL_UART_GetState(UART_HandleTypeDef *uart) { return uart->state; }
HAL_StatusTypeDef HAL_UART_Transmit_DMA(UART_HandleTypeDef *uart, uint8_t *data, uint16_t length)
{
    assert(length == 1u);
    dma = data;
    uart->state = HAL_UART_STATE_BUSY_TX;
    return HAL_OK;
}
int main(void)
{
    UART_HandleTypeDef other = {HAL_UART_STATE_READY};
    uint8_t frame = 42;
    transport_init();
    assert(transport_send(&frame, 1) == 0);
    rtostwin_stm32_uart_tx_complete(&other);
    assert(transport_is_busy());
    rtostwin_stm32_uart_tx_complete(&huart2);
    assert(transport_is_busy());
    /* A receive-side error must not free an active transmit DMA span. */
    rtostwin_stm32_uart_tx_error(&huart2);
    assert(transport_is_busy() && *dma == 42);
    huart2.state = HAL_UART_STATE_READY;
    rtostwin_stm32_uart_tx_complete(&huart2);
    assert(!transport_is_busy());
    assert(transport_send(&frame, 1) == 0);
    huart2.state = HAL_UART_STATE_READY;
    rtostwin_stm32_uart_tx_error(&huart2);
    assert(!transport_is_busy() && transport_get_error_count() == 1u);
    return 0;
}
