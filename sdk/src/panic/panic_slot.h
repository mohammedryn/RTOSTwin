#ifndef RTOSTWIN_PANIC_SLOT_H
#define RTOSTWIN_PANIC_SLOT_H
#include <stdint.h>
typedef union { uint32_t words[64]; uint8_t bytes[256]; } rtostwin_panic_slot_t;
/* Single writer, aligned slot, serialized reader, little-endian target. The
 * platform must supply persistent RAM and any cache maintenance it needs. */
void rtostwin_panic_slot_invalidate(volatile rtostwin_panic_slot_t *slot);
void rtostwin_panic_slot_begin(volatile rtostwin_panic_slot_t *slot);
void rtostwin_panic_slot_write(volatile rtostwin_panic_slot_t *slot, unsigned offset, uint8_t value);
void rtostwin_panic_slot_commit(volatile rtostwin_panic_slot_t *slot);
#endif
