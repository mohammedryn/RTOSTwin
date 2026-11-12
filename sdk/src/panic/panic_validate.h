#ifndef RTOSTWIN_PANIC_VALIDATE_H
#define RTOSTWIN_PANIC_VALIDATE_H
#include <stdint.h>
/* Validates frozen schema 1, including the optional four-event history. */
int rtostwin_panic_validate(const volatile uint8_t *p, const uint8_t id[20], uint32_t fingerprint);
#endif
