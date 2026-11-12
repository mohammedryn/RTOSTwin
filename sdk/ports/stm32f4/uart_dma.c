#include <rtostwin/rtostwin.h>
#include <rtostwin/port.h>
#include <rtostwin/stm32f4_uart_dma.h>
#ifndef RTOSTWIN_F401_DMA_DEVICE_HEADER
#define RTOSTWIN_F401_DMA_DEVICE_HEADER <stm32f4xx.h>
#endif
#include RTOSTWIN_F401_DMA_DEVICE_HEADER
#ifndef STM32F401xE
#error "This UART DMA backend requires the reviewed STM32F401xE resources"
#endif

#define DMA_FLAGS6 (DMA_HISR_FEIF6 | DMA_HISR_DMEIF6 | DMA_HISR_TEIF6 | DMA_HISR_HTIF6 | DMA_HISR_TCIF6)
/* Fixed direct-mode, byte-wide TX cannot have a FIFO/burst configuration
 * mismatch. An FEIF underrun only holds its request until memory is ready;
 * aborting it would create partial frames (RM0368 rev 6, section 9.3.18). */
#define DMA_ERRORS6 (DMA_HISR_DMEIF6 | DMA_HISR_TEIF6)
#define DMA_INTERRUPTS (DMA_SxCR_TCIE | DMA_SxCR_TEIE | DMA_SxCR_DMEIE)
/* Defaults are the F401xE SRAM region, exclusive end. The native register
 * fixture overrides the address window and side-effect operations explicitly. */
#ifndef RTOSTWIN_F401_DMA_RAM_BEGIN
#define RTOSTWIN_F401_DMA_RAM_BEGIN UINT32_C(0x20000000)
#endif
#ifndef RTOSTWIN_F401_DMA_RAM_END
#define RTOSTWIN_F401_DMA_RAM_END UINT32_C(0x20018000)
#endif
#ifndef RTOSTWIN_F401_DMA_REQUEST_DISABLE
#define RTOSTWIN_F401_DMA_REQUEST_DISABLE() (DMA1_Stream6->CR &= ~DMA_SxCR_EN)
#endif
#ifndef RTOSTWIN_F401_DMA_CLEAR_FLAGS
#define RTOSTWIN_F401_DMA_CLEAR_FLAGS(flags) (DMA1->HIFCR = (flags))
#endif

typedef enum { UNCONFIGURED, IDLE, ACTIVE, QUIESCING, WAIT_UART_TC, COMPLETING } dma_state_t;
static dma_state_t s_state;
static bool s_success;

rtostwin_status_t rtostwin_stm32f4_uart_dma_init(void)
{
    uint32_t saved = rtostwin_port_lock();
    rtostwin_status_t result;
    if (s_state != UNCONFIGURED && s_state != IDLE) result = RTOSTWIN_STATUS_BUSY;
    else if ((RCC->AHB1ENR & RCC_AHB1ENR_DMA1EN) == 0u ||
        (USART2->CR1 & (USART_CR1_UE | USART_CR1_TE)) != (USART_CR1_UE | USART_CR1_TE))
        result = RTOSTWIN_STATUS_NOT_READY;
    else if ((DMA1_Stream6->CR & DMA_SxCR_EN) != 0u ||
        (USART2->CR1 & (USART_CR1_TXEIE | USART_CR1_TCIE)) != 0u ||
        (USART2->CR3 & USART_CR3_DMAT) != 0u) result = RTOSTWIN_STATUS_BUSY;
    else { s_state = IDLE; result = RTOSTWIN_STATUS_OK; }
    rtostwin_port_unlock(saved);
    return result;
}

rtostwin_status_t rtostwin_stm32f4_uart_dma_tx_start(const uint8_t *data, size_t length)
{
    uintptr_t address = (uintptr_t)data;
    uint32_t saved;
    if (data == NULL || length == 0u || length > RTOSTWIN_FRAME_BYTES || length > UINT16_MAX ||
        address < RTOSTWIN_F401_DMA_RAM_BEGIN || address >= RTOSTWIN_F401_DMA_RAM_END ||
        length > RTOSTWIN_F401_DMA_RAM_END - address) return RTOSTWIN_STATUS_INVALID;
    saved = rtostwin_port_lock();
    if (s_state == UNCONFIGURED) {
        rtostwin_port_unlock(saved);
        return RTOSTWIN_STATUS_NOT_READY;
    }
    if (s_state != IDLE || (DMA1_Stream6->CR & DMA_SxCR_EN) != 0u ||
        (USART2->SR & USART_SR_TC) == 0u) {
        rtostwin_port_unlock(saved);
        return RTOSTWIN_STATUS_BUSY;
    }
    RTOSTWIN_F401_DMA_CLEAR_FLAGS(DMA_FLAGS6);
    /* The SR read above arms TC clearing on the first DMA write to DR.
     * Leaving idle TC set allows a zero-byte abort to restart. */
    USART2->CR1 &= ~USART_CR1_TCIE;
    DMA1_Stream6->CR = DMA_SxCR_CHSEL_2 | DMA_SxCR_DIR_0 | DMA_SxCR_MINC | DMA_INTERRUPTS;
    DMA1_Stream6->FCR = 0u; /* Direct/normal mode; no IRQ for recoverable underrun. */
    DMA1_Stream6->PAR = (uintptr_t)&USART2->DR;
    DMA1_Stream6->M0AR = address;
    DMA1_Stream6->NDTR = (uint32_t)length;
    s_state = ACTIVE;
    s_success = false;
    __DMB(); /* Publish RAM bytes before enabling the peripheral reader. */
    DMA1_Stream6->CR |= DMA_SxCR_EN;
    USART2->CR3 |= USART_CR3_DMAT;
    rtostwin_port_unlock(saved);
    return RTOSTWIN_STATUS_OK;
}

static void quiesce(bool success)
{
    s_success = success;
    s_state = QUIESCING;
    USART2->CR3 &= ~USART_CR3_DMAT;
    USART2->CR1 &= ~USART_CR1_TCIE;
    DMA1_Stream6->CR &= ~DMA_INTERRUPTS;
    DMA1_Stream6->FCR &= ~DMA_SxFCR_FEIE;
    RTOSTWIN_F401_DMA_REQUEST_DISABLE();
}

rtostwin_status_t rtostwin_stm32f4_uart_dma_service(void)
{
    uint32_t saved = rtostwin_port_lock();
    uint32_t flags;
    bool complete = false, success = false;
    rtostwin_status_t result;
    if (s_state == UNCONFIGURED) {
        rtostwin_port_unlock(saved);
        return RTOSTWIN_STATUS_NOT_READY;
    }
    flags = DMA1->HISR & DMA_FLAGS6;
    if (flags != 0u) RTOSTWIN_F401_DMA_CLEAR_FLAGS(flags);
    if (s_state == ACTIVE && (flags & (DMA_ERRORS6 | DMA_HISR_TCIF6)) != 0u)
        quiesce((flags & DMA_ERRORS6) == 0u);
    else if ((s_state == QUIESCING || s_state == WAIT_UART_TC) && (flags & DMA_ERRORS6) != 0u)
        quiesce(false);
    if (s_state == QUIESCING && (DMA1_Stream6->CR & DMA_SxCR_EN) == 0u) {
        __DMB();
        /* Capture errors raised while the stream was stopping. */
        flags = DMA1->HISR & DMA_FLAGS6;
        if ((flags & DMA_ERRORS6) != 0u) s_success = false;
        if (flags != 0u) RTOSTWIN_F401_DMA_CLEAR_FLAGS(flags);
        if (s_success) {
            s_state = WAIT_UART_TC;
            USART2->CR1 |= USART_CR1_TCIE;
        } else complete = true;
    }
    if (s_state == WAIT_UART_TC && (USART2->SR & USART_SR_TC) != 0u) complete = true;
    if (complete) {
        success = s_success;
        USART2->CR1 &= ~USART_CR1_TCIE;
        s_state = COMPLETING;
    }
    result = s_state == UNCONFIGURED ? RTOSTWIN_STATUS_NOT_READY :
        s_state == IDLE || complete ? RTOSTWIN_STATUS_OK : RTOSTWIN_STATUS_BUSY;
    rtostwin_port_unlock(saved);
    if (complete) {
        rtostwin_tx_complete(success);
        saved = rtostwin_port_lock();
        s_state = IDLE;
        rtostwin_port_unlock(saved);
    }
    return result;
}

rtostwin_status_t rtostwin_stm32f4_uart_dma_cancel(void)
{
    uint32_t saved = rtostwin_port_lock();
    if (s_state == UNCONFIGURED || s_state == IDLE) {
        rtostwin_port_unlock(saved);
        return RTOSTWIN_STATUS_NOT_READY;
    }
    if (s_state == COMPLETING) {
        rtostwin_port_unlock(saved);
        return RTOSTWIN_STATUS_BUSY;
    }
    quiesce(false);
    rtostwin_port_unlock(saved);
    return rtostwin_stm32f4_uart_dma_service();
}
void rtostwin_stm32f4_uart_dma_irq(void) { (void)rtostwin_stm32f4_uart_dma_service(); }
void rtostwin_stm32f4_uart_dma_uart_irq(void) { (void)rtostwin_stm32f4_uart_dma_service(); }
