#ifndef RTOSTWIN_PANIC_VALIDATE_H
#define RTOSTWIN_PANIC_VALIDATE_H
#include <stdint.h>
/* Initial panic-only schema: committed history is not accepted here yet. */
int rtostwin_panic_validate(const volatile uint8_t *p, const uint8_t id[20], uint32_t fingerprint);
#endif
