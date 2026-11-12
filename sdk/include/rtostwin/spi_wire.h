#ifndef RTOSTWIN_SPI_WIRE_H
#define RTOSTWIN_SPI_WIRE_H
#include <rtostwin/types.h>
#ifdef __cplusplus
extern "C" {
#endif
/* Link CRC16-CCITT-FALSE; initialize with 0xffff. A zero-length span is valid.
 * data must address length bytes when length is nonzero. No inner-frame decode. */
uint16_t rtostwin_spi_crc16(uint16_t seed, const uint8_t *data, uint16_t length);
#ifdef __cplusplus
}
#endif
#endif
