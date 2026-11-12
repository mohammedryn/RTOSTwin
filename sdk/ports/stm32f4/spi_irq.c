#include <rtostwin/port.h>
#include <rtostwin/rtostwin.h>
#include <rtostwin/stm32f4_spi_irq.h>

#ifndef RTOSTWIN_F401_SPI_DEVICE_HEADER
#define RTOSTWIN_F401_SPI_DEVICE_HEADER <stm32f4xx.h>
#endif
#include RTOSTWIN_F401_SPI_DEVICE_HEADER

#ifndef STM32F401xE
#error "This SPI controller binding requires the reviewed STM32F401xE resources"
#endif

#define SPI2_GPIO_AF 5u
#define SPI2_CS_PIN 12u
#define SPI2_SCK_PIN 13u
#define SPI2_MISO_PIN 14u
#define SPI2_MOSI_PIN 15u
#define READY_PIN 0u
#define DONE_PIN 1u
#define ACCEPT_PIN 2u
#define HANDSHAKE_PINS ((1u << READY_PIN) | (1u << DONE_PIN) | (1u << ACCEPT_PIN))
#define SPI2_IRQ_ENABLES (SPI_CR2_RXNEIE | SPI_CR2_ERRIE)

typedef enum { UNCONFIGURED, IDLE, ACTIVE } state_t;

static struct {
    const rtostwin_spi_segment_t *segments;
    uint32_t token;
    size_t total, tx_index, rx_count;
    uint8_t segment_index;
    uint16_t segment_offset;
    state_t state;
    bool cancelled, failed;
} s;

static void write_next_byte(void)
{
    while (s.segment_index < 3u &&
           s.segment_offset >= s.segments[s.segment_index].length) {
        ++s.segment_index;
        s.segment_offset = 0u;
    }
    if (s.segment_index < 3u) {
        const uint8_t value = s.segments[s.segment_index].data[s.segment_offset++];
        *(volatile uint8_t *)(void *)&SPI2->DR = value;
        ++s.tx_index;
    }
    if (s.tx_index >= s.total) SPI2->CR2 &= ~SPI_CR2_TXEIE;
}

rtostwin_status_t rtostwin_stm32f4_spi_irq_init(void)
{
    uint32_t saved = rtostwin_port_lock();
    uint32_t pin;
    if (s.state == ACTIVE || (s.state == UNCONFIGURED && (SPI2->CR1 & SPI_CR1_SPE) != 0u)) {
        rtostwin_port_unlock(saved);
        return RTOSTWIN_STATUS_BUSY;
    }
    if (s.state == IDLE) {
        rtostwin_port_unlock(saved);
        return RTOSTWIN_STATUS_OK;
    }

    RCC->AHB1ENR |= RCC_AHB1ENR_GPIOBEN | RCC_AHB1ENR_GPIOCEN;
    RCC->APB1ENR |= RCC_APB1ENR_SPI2EN;
    (void)RCC->APB1ENR;

    /* Hold CS inactive before connecting its output driver. */
    GPIOB->BSRR = 1u << SPI2_CS_PIN;
    pin = SPI2_CS_PIN;
    GPIOB->MODER = (GPIOB->MODER & ~(3u << (2u * pin))) | (1u << (2u * pin));
    GPIOB->OTYPER &= ~(1u << SPI2_CS_PIN);
    GPIOB->PUPDR = (GPIOB->PUPDR & ~(3u << (2u * SPI2_CS_PIN))) |
                   (1u << (2u * SPI2_CS_PIN));

    for (pin = SPI2_SCK_PIN; pin <= SPI2_MOSI_PIN; ++pin) {
        GPIOB->MODER = (GPIOB->MODER & ~(3u << (2u * pin))) | (2u << (2u * pin));
        GPIOB->OSPEEDR = (GPIOB->OSPEEDR & ~(3u << (2u * pin))) | (2u << (2u * pin));
        GPIOB->PUPDR &= ~(3u << (2u * pin));
        GPIOB->AFR[pin >> 3u] = (GPIOB->AFR[pin >> 3u] &
            ~(15u << (4u * (pin & 7u)))) | (SPI2_GPIO_AF << (4u * (pin & 7u)));
    }

    GPIOB->PUPDR = (GPIOB->PUPDR & ~(3u << (2u * SPI2_MISO_PIN))) |
                   (2u << (2u * SPI2_MISO_PIN));

    GPIOC->MODER &= ~(0x3fu << (2u * READY_PIN));
    GPIOC->PUPDR = (GPIOC->PUPDR & ~(0x3fu << (2u * READY_PIN))) |
                   (0x2au << (2u * READY_PIN));

    SPI2->CR1 = SPI_CR1_MSTR | SPI_CR1_BR_0 | SPI_CR1_BR_1 | SPI_CR1_BR_2 |
                SPI_CR1_SSM | SPI_CR1_SSI;
    SPI2->CR2 = 0u;
    SPI2->CR1 |= SPI_CR1_SPE;
    NVIC_SetPriority(SPI2_IRQn, 6u);
    NVIC_EnableIRQ(SPI2_IRQn);
    s.state = IDLE;
    rtostwin_port_unlock(saved);
    return RTOSTWIN_STATUS_OK;
}

void rtostwin_stm32f4_spi_irq_signals(void *context, bool *ready, bool *done, bool *accept)
{
    uint32_t pins;
    (void)context;
    pins = GPIOC->IDR;
    *ready = (pins & (1u << READY_PIN)) != 0u;
    *done = (pins & (1u << DONE_PIN)) != 0u;
    *accept = (pins & (1u << ACCEPT_PIN)) != 0u;
}

void rtostwin_stm32f4_spi_irq_chip_select(void *context, bool asserted)
{
    (void)context;
    GPIOB->BSRR = asserted ? (1u << (SPI2_CS_PIN + 16u)) : (1u << SPI2_CS_PIN);
}

rtostwin_status_t rtostwin_stm32f4_spi_irq_start(void *context,
    const rtostwin_spi_segment_t segments[3], uint32_t token)
{
    uint32_t saved;
    size_t total;
    (void)context;
    if (segments == NULL || token == 0u || segments[0].data == NULL ||
        segments[0].length != 2u || segments[1].data == NULL ||
        segments[1].length == 0u || segments[2].data == NULL ||
        segments[2].length != 2u || segments[1].length > RTOSTWIN_FRAME_BYTES)
        return RTOSTWIN_STATUS_INVALID;
    total = (size_t)segments[0].length + segments[1].length + segments[2].length;
    saved = rtostwin_port_lock();
    if (s.state == UNCONFIGURED) {
        rtostwin_port_unlock(saved);
        return RTOSTWIN_STATUS_NOT_READY;
    }
    if (s.state != IDLE || (SPI2->SR & SPI_SR_BSY) != 0u ||
        (SPI2->SR & SPI_SR_RXNE) != 0u) {
        rtostwin_port_unlock(saved);
        return RTOSTWIN_STATUS_BUSY;
    }
    s.segments = segments;
    s.token = token;
    s.total = total;
    s.tx_index = 0u;
    s.rx_count = 0u;
    s.segment_index = 0u;
    s.segment_offset = 0u;
    s.cancelled = false;
    s.failed = false;
    s.state = ACTIVE;
    write_next_byte();
    SPI2->CR2 = SPI2_IRQ_ENABLES | (s.tx_index < s.total ? SPI_CR2_TXEIE : 0u);
    rtostwin_port_unlock(saved);
    return RTOSTWIN_STATUS_OK;
}

void rtostwin_stm32f4_spi_irq_cancel(void *context, uint32_t token)
{
    uint32_t saved;
    (void)context;
    saved = rtostwin_port_lock();
    if (s.state == ACTIVE && s.token == token) {
        s.cancelled = true;
        SPI2->CR2 &= ~SPI_CR2_TXEIE;
    }
    rtostwin_port_unlock(saved);
}

void rtostwin_stm32f4_spi_irq_handler(void)
{
    const uint32_t status = SPI2->SR;
    bool fault = (status & (SPI_SR_OVR | SPI_SR_MODF | SPI_SR_CRCERR)) != 0u;
    uint32_t saved;

    saved = rtostwin_port_lock();
    if (s.state != ACTIVE) {
        if ((status & SPI_SR_RXNE) != 0u) (void)*(volatile uint8_t *)(void *)&SPI2->DR;
        if ((status & SPI_SR_OVR) != 0u) (void)SPI2->SR;
        rtostwin_port_unlock(saved);
        return;
    }
    if (fault) {
        s.failed = true;
        SPI2->CR2 &= ~SPI_CR2_TXEIE;
        if ((status & SPI_SR_RXNE) != 0u) (void)*(volatile uint8_t *)(void *)&SPI2->DR;
        if ((status & SPI_SR_OVR) != 0u) (void)SPI2->SR;
        if ((status & SPI_SR_MODF) != 0u) {
            const uint32_t control = SPI2->CR1;
            SPI2->CR1 = control | SPI_CR1_SPE;
        }
        if ((status & SPI_SR_CRCERR) != 0u) SPI2->SR &= ~SPI_SR_CRCERR;
    } else {
        if ((status & SPI_SR_RXNE) != 0u) {
            (void)*(volatile uint8_t *)(void *)&SPI2->DR;
            if (s.rx_count < s.total) ++s.rx_count;
            else s.failed = true;
        }
        if ((status & SPI_SR_TXE) != 0u && (SPI2->CR2 & SPI_CR2_TXEIE) != 0u &&
            !s.cancelled && !s.failed) write_next_byte();
    }
    rtostwin_port_unlock(saved);
}

rtostwin_status_t rtostwin_stm32f4_spi_irq_service(void)
{
    uint32_t saved = rtostwin_port_lock();
    uint32_t status;
    uint32_t token = 0u;
    bool complete = false, success = false;

    if (s.state == UNCONFIGURED) {
        rtostwin_port_unlock(saved);
        return RTOSTWIN_STATUS_NOT_READY;
    }
    if (s.state == IDLE) {
        rtostwin_port_unlock(saved);
        return RTOSTWIN_STATUS_NOT_READY;
    }
    status = SPI2->SR;
    if ((status & SPI_SR_RXNE) != 0u && (s.cancelled || s.failed)) {
        (void)*(volatile uint8_t *)(void *)&SPI2->DR;
        status = SPI2->SR;
    }
    if ((status & SPI_SR_BSY) == 0u && (status & SPI_SR_TXE) != 0u &&
        (status & SPI_SR_RXNE) == 0u) {
        if (s.cancelled || s.failed || (s.tx_index == s.total && s.rx_count == s.total)) {
            token = s.token;
            success = !s.cancelled && !s.failed && s.tx_index == s.total && s.rx_count == s.total;
            SPI2->CR2 = 0u;
            s.state = IDLE;
            s.segments = NULL;
            complete = true;
        }
    }
    rtostwin_port_unlock(saved);
    if (complete) return rtostwin_spi_complete(token, success);
    return RTOSTWIN_STATUS_BUSY;
}
