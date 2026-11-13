#include "v2.h"
#include <string.h>

/* One algebraic CCITT byte update. Unrolling four updates amortizes loop
 * branches without a flash table, extra RAM or unaligned word accesses. */
#define CRC16_BYTE() do { \
    uint32_t byte = (uint32_t)(crc >> 8u) ^ *data++; \
    byte ^= byte >> 4u; \
    crc = (uint16_t)(((uint32_t)crc << 8u) ^ (byte << 12u) ^ \
                     (byte << 5u) ^ byte); \
} while (0)

uint16_t rtostwin_v2_crc16(const uint8_t *data, size_t length)
{
    uint16_t crc=0xffffu;
    for (;length>=4u;length-=4u) {
        CRC16_BYTE(); CRC16_BYTE(); CRC16_BYTE(); CRC16_BYTE();
    }
    for (;length!=0u;length--) { CRC16_BYTE(); }
    return crc;
}
#undef CRC16_BYTE

uint16_t rtostwin_v2_frame(uint8_t *out, size_t capacity, uint8_t type,
                         uint32_t session, uint32_t sequence, uint64_t timestamp,
                         const uint8_t *payload, size_t payload_bytes)
{
    size_t total;
    if (out==NULL || type<1u || type>7u || capacity<26u ||
        payload_bytes>65535u-26u || payload_bytes>capacity-26u ||
        (payload_bytes!=0u && payload==NULL)) return 0u;
    total=payload_bytes+26u;
    /* The SDK builds payloads in their final DMA slot. Avoid copying those
     * bytes onto themselves; retain memmove for every other overlap. */
    if (payload_bytes!=0u && payload!=out+24u) memmove(out+24u,payload,payload_bytes);
    out[0]=0xaau; out[1]=0x56u; out[2]=2u; out[3]=type; out[4]=0u; out[5]=24u;
    rtostwin_v2_put16(out+6u,(uint16_t)payload_bytes);
    rtostwin_v2_put32(out+8u,session); rtostwin_v2_put32(out+12u,sequence);
    rtostwin_v2_put64(out+16u,timestamp);
    rtostwin_v2_put16(out+total-2u,rtostwin_v2_crc16(out+2u,total-4u));
    return (uint16_t)total;
}
