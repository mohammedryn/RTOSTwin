#include <assert.h>
#include <string.h>
#include <rtostwin/spi.h>
#include "fakes/stm32f4_spi.h"
#include <rtostwin/stm32f4_spi_irq.h>

GPIO_TypeDef test_gpio_b, test_gpio_c;
SPI_TypeDef test_spi2;
RCC_TypeDef test_rcc;

static uint32_t saved_token;
static unsigned completions;
static bool last_success;
static unsigned depth;

uint32_t rtostwin_port_lock(void) { return depth++; }
void rtostwin_port_unlock(uint32_t saved) { assert(depth == saved + 1u); --depth; }
rtostwin_status_t rtostwin_spi_complete(uint32_t token, bool success)
{
    assert(depth == 0u);
    saved_token = token;
    last_success = success;
    ++completions;
    return RTOSTWIN_STATUS_OK;
}

void test_gpio_reset(void) { memset(&test_gpio_b, 0, sizeof(test_gpio_b)); memset(&test_gpio_c, 0, sizeof(test_gpio_c)); }
void test_spi_reset(void) { memset(&test_spi2, 0, sizeof(test_spi2)); memset(&test_rcc, 0, sizeof(test_rcc)); }

int main(void)
{
    const uint8_t header[] = {2u, 0u};
    const uint8_t frame[] = {0x11u, 0x22u, 0x33u};
    const uint8_t trailer[] = {0x44u, 0x55u};
    const rtostwin_spi_segment_t seg[3] = {
        {header, sizeof(header)}, {frame, sizeof(frame)}, {trailer, sizeof(trailer)}};
    unsigned i;

    test_gpio_reset();
    test_spi_reset();
    assert(rtostwin_stm32f4_spi_irq_init() == RTOSTWIN_STATUS_OK);
    assert((test_rcc.AHB1ENR & (RCC_AHB1ENR_GPIOBEN | RCC_AHB1ENR_GPIOCEN)) ==
           (RCC_AHB1ENR_GPIOBEN | RCC_AHB1ENR_GPIOCEN));
    assert((test_rcc.APB1ENR & RCC_APB1ENR_SPI2EN) != 0u);
    assert((GPIOB->PUPDR & (3u << 28)) == (2u << 28));
    assert((GPIOC->MODER & 0x3fu) == 0u);
    assert((GPIOC->PUPDR & 0x3fu) == 0x2au);
    assert((SPI2->CR1 & (SPI_CR1_CPOL | SPI_CR1_CPHA | SPI_CR1_MSTR | SPI_CR1_SPE |
                         SPI_CR1_SSM | SPI_CR1_SSI | SPI_CR1_DFF)) ==
           (SPI_CR1_MSTR | SPI_CR1_SPE | SPI_CR1_SSM | SPI_CR1_SSI));
    assert((SPI2->CR1 & SPI_CR1_BR) == SPI_CR1_BR);

    assert(rtostwin_stm32f4_spi_irq_start(NULL, seg, 0x1234u) == RTOSTWIN_STATUS_OK);
    assert((uint8_t)SPI2->DR == header[0]);
    assert(rtostwin_stm32f4_spi_irq_start(NULL, seg, 0x1235u) == RTOSTWIN_STATUS_BUSY);
    for (i = 0u; i < sizeof(header) + sizeof(frame) + sizeof(trailer); ++i) {
        SPI2->SR = SPI_SR_TXE | SPI_SR_RXNE;
        SPI2->DR = 0u;
        rtostwin_stm32f4_spi_irq_handler();
    }
    SPI2->SR = SPI_SR_TXE;
    assert(rtostwin_stm32f4_spi_irq_service() == RTOSTWIN_STATUS_OK);
    assert(completions == 1u && saved_token == 0x1234u && last_success);

    assert(rtostwin_stm32f4_spi_irq_start(NULL, seg, 0x1236u) == RTOSTWIN_STATUS_OK);
    rtostwin_stm32f4_spi_irq_cancel(NULL, 0x1236u);
    assert((SPI2->CR2 & SPI_CR2_TXEIE) == 0u);
    SPI2->SR = SPI_SR_TXE;
    assert(rtostwin_stm32f4_spi_irq_service() == RTOSTWIN_STATUS_OK);
    assert(completions == 2u && saved_token == 0x1236u && !last_success);

    assert(rtostwin_stm32f4_spi_irq_start(NULL, seg, 0x1237u) == RTOSTWIN_STATUS_OK);
    SPI2->SR = SPI_SR_OVR | SPI_SR_RXNE;
    rtostwin_stm32f4_spi_irq_handler();
    SPI2->SR = SPI_SR_TXE;
    assert(rtostwin_stm32f4_spi_irq_service() == RTOSTWIN_STATUS_OK);
    assert(completions == 3u && saved_token == 0x1237u && !last_success);
    assert(depth == 0u);
    return 0;
}
