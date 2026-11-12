#include <assert.h>
#include <string.h>
#include <rtostwin/rtostwin.h>
#include <rtostwin/stm32f4_uart_dma.h>
#include "core/transfer.h"
#include "fakes/stm32f4_dma.h"

fake_dma_stream_t test_dma_stream;
fake_dma_t test_dma;
fake_usart_t test_usart;
fake_rcc_t test_rcc;
static uint32_t depth, disables;
static bool delayed_disable;
static uint32_t inject_on_clear, inject_on_disable;
uint32_t rtostwin_port_lock(void) { return depth++; }
void rtostwin_port_unlock(uint32_t saved) { assert(depth == saved + 1u); depth = saved; }
uint64_t rtostwin_port_time_now(void) { return 100u; }
rtostwin_status_t rtostwin_port_tx_start(const uint8_t *data, size_t size)
{ return rtostwin_stm32f4_uart_dma_tx_start(data, size); }
void test_request_disable(void)
{ disables++; if (!delayed_disable) test_dma_stream.CR &= ~DMA_SxCR_EN; test_dma.HISR |= inject_on_disable; inject_on_disable = 0u; }
void test_clear_dma_flags(uint32_t flags) { test_dma.HISR |= inject_on_clear; inject_on_clear = 0u; test_dma.HIFCR = flags; test_dma.HISR &= ~flags; }
static void dma_write_byte(void) { assert(test_dma_stream.NDTR > 0u); test_usart.DR = 0xaau; test_dma_stream.NDTR--; test_usart.SR &= ~USART_SR_TC; }

int main(void)
{
    const rtostwin_config_t config = RTOSTWIN_CONFIG_INIT;
    const uint8_t frame[] = {0xaau, 0x56u, 0x12u, 0x34u};
    rtostwin_stats_t stats;
    const uint8_t *owned;
    unsigned i;
    assert(rtostwin_stm32f4_uart_dma_init() == RTOSTWIN_STATUS_NOT_READY);
    test_rcc.AHB1ENR = RCC_AHB1ENR_DMA1EN;
    test_usart.CR1 = USART_CR1_UE | USART_CR1_TE;
    test_dma_stream.CR = DMA_SxCR_EN;
    assert(rtostwin_stm32f4_uart_dma_init() == RTOSTWIN_STATUS_BUSY);
    test_dma_stream.CR = 0u;
    assert(rtostwin_stm32f4_uart_dma_init() == RTOSTWIN_STATUS_OK);
    assert(rtostwin_stm32f4_uart_dma_cancel() == RTOSTWIN_STATUS_NOT_READY);
    assert(rtostwin_stm32f4_uart_dma_tx_start(NULL, 1u) == RTOSTWIN_STATUS_INVALID);
    assert(rtostwin_stm32f4_uart_dma_tx_start(frame, 0u) == RTOSTWIN_STATUS_INVALID);
    assert(rtostwin_stm32f4_uart_dma_tx_start(frame, RTOSTWIN_FRAME_BYTES + 1u) == RTOSTWIN_STATUS_INVALID);
    assert(rtostwin_init(&config) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_transfer_queue(frame, sizeof(frame), 2u) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_transfer_send() == RTOSTWIN_STATUS_BUSY); /* Previous UART drain. */
    test_usart.SR = USART_SR_TC;
    assert(rtostwin_transfer_send() == RTOSTWIN_STATUS_OK);
    owned = (const uint8_t *)test_dma_stream.M0AR;
    assert(memcmp(owned, frame, sizeof(frame)) == 0 && test_dma_stream.NDTR == sizeof(frame));
    assert(test_dma_stream.PAR == (uintptr_t)&test_usart.DR);
    assert((test_dma_stream.FCR & DMA_SxFCR_FEIE) == 0u);
    assert((test_dma_stream.CR & (DMA_SxCR_CHSEL_2 | DMA_SxCR_DIR_0 | DMA_SxCR_MINC | DMA_SxCR_EN)) ==
           (DMA_SxCR_CHSEL_2 | DMA_SxCR_DIR_0 | DMA_SxCR_MINC | DMA_SxCR_EN));
    assert(rtostwin_stop() == RTOSTWIN_STATUS_BUSY);
    assert(rtostwin_init(&config) == RTOSTWIN_STATUS_BUSY);
    assert(rtostwin_stm32f4_uart_dma_init() == RTOSTWIN_STATUS_BUSY);
    /* Direct-mode TX may request a byte before the memory prefetch is ready.
     * RM0368 9.3.18: FIFO underrun holds the request without losing data. */
    test_dma.HISR = DMA_HISR_FEIF6;
    rtostwin_stm32f4_uart_dma_irq();
    assert(rtostwin_transfer_owned());
    assert(test_dma_stream.CR & DMA_SxCR_EN);
    assert(test_dma_stream.NDTR == sizeof(frame));
    assert(memcmp(owned, frame, sizeof(frame)) == 0);
    test_dma.HISR = DMA_HISR_HTIF6;
    rtostwin_stm32f4_uart_dma_irq();
    assert(rtostwin_transfer_owned());
    dma_write_byte();
    delayed_disable = true;
    test_dma.HISR = DMA_HISR_TCIF6 | DMA_HISR_FEIF6;
    rtostwin_stm32f4_uart_dma_irq();
    for (i = 0u; i < 100u; ++i) {
        assert(rtostwin_stm32f4_uart_dma_service() == RTOSTWIN_STATUS_BUSY);
        assert(memcmp(owned, frame, sizeof(frame)) == 0 && rtostwin_transfer_owned());
    }
    assert((test_usart.CR1 & USART_CR1_TCIE) == 0u); /* No level IRQ storm while EN stuck. */
    test_dma_stream.CR &= ~DMA_SxCR_EN;
    assert(rtostwin_stm32f4_uart_dma_service() == RTOSTWIN_STATUS_BUSY);
    assert(test_usart.CR1 & USART_CR1_TCIE);
    test_usart.SR |= USART_SR_TC;
    rtostwin_stm32f4_uart_dma_uart_irq();
    rtostwin_stm32f4_uart_dma_uart_irq();
    assert(!rtostwin_transfer_owned());
    rtostwin_get_stats(&stats);
    assert(stats.records_sent == 2u && stats.transport_failed_frames == 0u);

    delayed_disable = false;
    assert(rtostwin_transfer_queue(frame, sizeof(frame), 3u) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_transfer_send() == RTOSTWIN_STATUS_OK);
    dma_write_byte();
    test_dma.HISR = DMA_HISR_TEIF6 | DMA_HISR_TCIF6; /* Error wins. */
    rtostwin_stm32f4_uart_dma_irq();
    assert(!rtostwin_transfer_owned());
    rtostwin_get_stats(&stats);
    assert(stats.records_sent == 2u && stats.transport_failed_frames == 1u && stats.transport_failed_records == 3u);
    assert(rtostwin_transfer_queue(frame, sizeof(frame), 1u) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_transfer_send() == RTOSTWIN_STATUS_BUSY); /* Partial wire bytes still drain. */
    test_usart.SR |= USART_SR_TC;
    assert(rtostwin_transfer_send() == RTOSTWIN_STATUS_OK);
    delayed_disable = true;
    assert(rtostwin_stm32f4_uart_dma_cancel() == RTOSTWIN_STATUS_BUSY);
    assert(rtostwin_stm32f4_uart_dma_cancel() == RTOSTWIN_STATUS_BUSY);
    assert(rtostwin_transfer_owned());
    test_dma.HISR = DMA_HISR_TCIF6; /* Disable completion is not a success. */
    test_dma_stream.CR &= ~DMA_SxCR_EN;
    assert(rtostwin_stm32f4_uart_dma_service() == RTOSTWIN_STATUS_OK);
    rtostwin_get_stats(&stats);
    assert(stats.records_sent == 2u && stats.transport_failed_frames == 2u && stats.transport_failed_records == 4u);
    assert(!rtostwin_transfer_owned() && depth == 0u && disables >= 3u);

    /* No data reached DR: cancellation must preserve idle TC for restart. */
    delayed_disable = false;
    assert(rtostwin_transfer_queue(frame, sizeof(frame), 1u) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_transfer_send() == RTOSTWIN_STATUS_OK);
    assert(rtostwin_stm32f4_uart_dma_cancel() == RTOSTWIN_STATUS_OK);
    assert(rtostwin_transfer_queue(frame, sizeof(frame), 1u) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_transfer_send() == RTOSTWIN_STATUS_OK);
    test_dma.HISR = DMA_HISR_TEIF6; /* Zero-byte failure also permits restart. */
    rtostwin_stm32f4_uart_dma_irq();
    assert(rtostwin_transfer_queue(frame, sizeof(frame), 1u) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_transfer_send() == RTOSTWIN_STATUS_OK);

    /* Error arrives after HT snapshot but before its W1C acknowledgement. */
    test_dma.HISR = DMA_HISR_HTIF6;
    inject_on_clear = DMA_HISR_TEIF6;
    rtostwin_stm32f4_uart_dma_irq();
    rtostwin_stm32f4_uart_dma_irq();
    assert(!rtostwin_transfer_owned());

    /* A final error arriving as the stream stops overrides completion. */
    assert(rtostwin_transfer_queue(frame, sizeof(frame), 1u) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_transfer_send() == RTOSTWIN_STATUS_OK);
    dma_write_byte();
    test_dma.HISR = DMA_HISR_TCIF6;
    inject_on_disable = DMA_HISR_TEIF6;
    rtostwin_stm32f4_uart_dma_irq();
    assert(!rtostwin_transfer_owned());
    rtostwin_get_stats(&stats);
    assert(stats.records_sent == 2u && stats.transport_failed_frames == 6u);

    return 0;
}
