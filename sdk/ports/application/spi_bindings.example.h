#ifndef RTOSTWIN_SPI_BINDINGS_EXAMPLE_H
#define RTOSTWIN_SPI_BINDINGS_EXAMPLE_H
#include <rtostwin/spi.h>
/* Supply hardware clock and saved interrupt-state bindings; configure SPI before
 * polling. Call spi_service from the application loop and spi_complete only
 * after the DMA and shifter have stopped. Select exactly one transport owner. */
uint64_t rtostwin_app_time_now(void);
uint32_t rtostwin_app_lock(void);
void rtostwin_app_unlock(uint32_t saved_state);
#define rtostwin_app_tx_start rtostwin_spi_tx_start
#endif
