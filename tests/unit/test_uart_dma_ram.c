#include <assert.h>
#include <rtostwin/stm32f4_uart_dma.h>
#include "fakes/stm32f4_dma.h"
fake_dma_stream_t test_dma_stream;
fake_dma_t test_dma;
fake_usart_t test_usart;
fake_rcc_t test_rcc;
static uint32_t completions;
uint32_t rtostwin_port_lock(void) { return 0u; }
void rtostwin_port_unlock(uint32_t saved) { (void)saved; }
void rtostwin_tx_complete(bool success) { assert(!success); completions++; }
void test_request_disable(void) { test_dma_stream.CR &= ~DMA_SxCR_EN; }
void test_clear_dma_flags(uint32_t flags) { test_dma.HISR &= ~flags; }
int main(void)
{
    assert(rtostwin_stm32f4_uart_dma_service() == RTOSTWIN_STATUS_NOT_READY);
    test_rcc.AHB1ENR = RCC_AHB1ENR_DMA1EN;
    test_usart.CR1 = USART_CR1_UE | USART_CR1_TE;
    test_usart.SR = USART_SR_TC;
    assert(rtostwin_stm32f4_uart_dma_init() == RTOSTWIN_STATUS_OK);
    assert(rtostwin_stm32f4_uart_dma_tx_start((const uint8_t *)0x1fffffffu, 1u) == RTOSTWIN_STATUS_INVALID);
    assert(rtostwin_stm32f4_uart_dma_tx_start((const uint8_t *)0x20018000u, 1u) == RTOSTWIN_STATUS_INVALID);
    assert(rtostwin_stm32f4_uart_dma_tx_start((const uint8_t *)0x20017fffu, 2u) == RTOSTWIN_STATUS_INVALID);
    assert(rtostwin_stm32f4_uart_dma_tx_start((const uint8_t *)UINTPTR_MAX, 2u) == RTOSTWIN_STATUS_INVALID);
    assert(rtostwin_stm32f4_uart_dma_tx_start((const uint8_t *)0x20017fffu, 1u) == RTOSTWIN_STATUS_OK);
    assert(test_dma_stream.M0AR == 0x20017fffu);
    assert(rtostwin_stm32f4_uart_dma_cancel() == RTOSTWIN_STATUS_OK);
    assert(completions == 1u);
    return 0;
}
