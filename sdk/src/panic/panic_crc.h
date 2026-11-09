#ifndef RTOSTWIN_PANIC_CRC_H
#define RTOSTWIN_PANIC_CRC_H
#include <stddef.h>
#include <stdint.h>
/* IEEE reflected CRC-32, initial and final XOR 0xffffffff. */
uint32_t rtostwin_panic_crc32(const volatile uint8_t *bytes, size_t length);
#endif
