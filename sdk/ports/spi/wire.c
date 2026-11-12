#include <rtostwin/spi_wire.h>

uint16_t rtostwin_spi_crc16(uint16_t crc, const uint8_t *data, uint16_t length)
{
    uint16_t i;
    for (i = 0u; i < length; ++i) {
        unsigned bit;
        crc ^= (uint16_t)((uint16_t)data[i] << 8);
        for (bit = 0u; bit < 8u; ++bit)
            crc = (uint16_t)((crc << 1) ^ ((crc & 0x8000u) ? 0x1021u : 0u));
    }
    return crc;
}
