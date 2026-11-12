#ifndef RTOSTWIN_STM32F4_SPI_IRQ_H
#define RTOSTWIN_STM32F4_SPI_IRQ_H
#include <rtostwin/spi.h>

#ifdef __cplusplus
extern "C" {
#endif

/* STM32F401xE reference binding. Exclusively owns SPI2, PB12..PB15 and PC0..PC2.
 * The application owns the system clock and forwards SPI2_IRQHandler(). */
rtostwin_status_t rtostwin_stm32f4_spi_irq_init(void);
void rtostwin_stm32f4_spi_irq_signals(void *context, bool *ready, bool *done, bool *accept);
void rtostwin_stm32f4_spi_irq_chip_select(void *context, bool asserted);
rtostwin_status_t rtostwin_stm32f4_spi_irq_start(void *context,
    const rtostwin_spi_segment_t segments[3], uint32_t token);
void rtostwin_stm32f4_spi_irq_cancel(void *context, uint32_t token);
void rtostwin_stm32f4_spi_irq_handler(void);
/* One bounded ownership/quiescence check. BUSY retains every source segment. */
rtostwin_status_t rtostwin_stm32f4_spi_irq_service(void);

#ifdef __cplusplus
}
#endif
#endif
