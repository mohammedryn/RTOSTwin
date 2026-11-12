#ifndef RTOSTWIN_SPI_H
#define RTOSTWIN_SPI_H
#include <rtostwin/types.h>
#ifdef __cplusplus
extern "C" {
#endif
#define RTOSTWIN_SPI_ABI_VERSION 1u
typedef struct { const uint8_t *data; uint16_t length; } rtostwin_spi_segment_t;
typedef struct {
 uint16_t abi_version, struct_size;
 void (*signals)(void *, bool *, bool *, bool *);
 void (*chip_select)(void *, bool);
 rtostwin_status_t (*start)(void *, const rtostwin_spi_segment_t [3], uint32_t);
 void (*cancel)(void *, uint32_t);
 bool (*clock)(void *, uint64_t *);
 void *context;
 uint64_t timeout_ticks;
} rtostwin_spi_config_t;
#define RTOSTWIN_SPI_CONFIG_INIT { RTOSTWIN_SPI_ABI_VERSION, sizeof(rtostwin_spi_config_t), NULL, NULL, NULL, NULL, NULL, NULL, 0u }
/* Callbacks execute outside the SDK mask and must be prompt. Signals are a
 * coherent sample. Clock must have fixed frequency and never move backwards.
 * CS true asserts. Start OK retains all three spans; other results retain none.
 * cancel only requests quiescence: complete must confirm all reads and clocks
 * stopped. Context and callbacks must survive until the controller is idle. */
rtostwin_status_t rtostwin_spi_configure(const rtostwin_spi_config_t *config);
rtostwin_status_t rtostwin_spi_tx_start(const uint8_t *data, size_t length);
/* Task/main loop only, bounded one phase. Do not call concurrently. */
rtostwin_status_t rtostwin_spi_service(void);
/* IRQ or task: latch only, after every driver reader/shifter has stopped. */
rtostwin_status_t rtostwin_spi_complete(uint32_t token, bool success);
#ifdef __cplusplus
}
#endif
#endif
