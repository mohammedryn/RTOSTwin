#include "panic_slot.h"
#include "panic_crc.h"
#if defined(__BYTE_ORDER__) && __BYTE_ORDER__ != __ORDER_LITTLE_ENDIAN__
#error "retained panic slot requires a little-endian target"
#endif
static void order(void) {
#if defined(__arm__) || defined(__thumb__)
    __asm volatile ("dmb" ::: "memory");
#elif defined(__GNUC__) || defined(__clang__)
    __asm volatile ("" ::: "memory");
#else
#error "a platform ordering barrier is required"
#endif
}
void rtostwin_panic_slot_invalidate(volatile rtostwin_panic_slot_t *slot) {
    slot->words[63]=0;
    order();
    slot->words[0]=0;
    order();
}
void rtostwin_panic_slot_begin(volatile rtostwin_panic_slot_t *slot) {
    rtostwin_panic_slot_invalidate(slot);
    slot->bytes[0]='R'; slot->bytes[1]='T'; slot->bytes[2]='P'; slot->bytes[3]='C';
}
void rtostwin_panic_slot_write(volatile rtostwin_panic_slot_t *slot, unsigned offset, uint8_t value) {
    if (offset >= 4 && offset < 248) slot->bytes[offset]=value;
}
void rtostwin_panic_slot_commit(volatile rtostwin_panic_slot_t *slot) {
    uint32_t crc=rtostwin_panic_crc32(slot->bytes+4,244); unsigned i;
    for (i=0;i<4;i++) slot->bytes[248+i]=(uint8_t)(crc>>(i*8));
    order();
    slot->words[63]=UINT32_C(0x544d4f43);
    order();
}
