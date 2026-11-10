#include "panic_slot.h"
#include "panic_crc.h"
#if defined(__BYTE_ORDER__) && __BYTE_ORDER__ != __ORDER_LITTLE_ENDIAN__
#error "retained panic slot requires a little-endian target"
#endif
#ifdef RTOSTWIN_PANIC_SLOT_TEST_HOOK
void rtostwin_panic_slot_test_step(void);
#define STEP() rtostwin_panic_slot_test_step()
#else
#define STEP() ((void)0)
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
    slot->words[63]=0; STEP();
    order();
    slot->words[0]=0; STEP();
    order();
}
void rtostwin_panic_slot_begin(volatile rtostwin_panic_slot_t *slot) {
    rtostwin_panic_slot_invalidate(slot);
    slot->bytes[0]='R'; STEP(); slot->bytes[1]='T'; STEP(); slot->bytes[2]='P'; STEP(); slot->bytes[3]='C'; STEP();
}
void rtostwin_panic_slot_write(volatile rtostwin_panic_slot_t *slot, unsigned offset, uint8_t value) {
    if (offset >= 4 && offset < 248) { slot->bytes[offset]=value; STEP(); }
}
void rtostwin_panic_slot_commit(volatile rtostwin_panic_slot_t *slot) {
    uint32_t crc=rtostwin_panic_crc32(slot->bytes+4,244); unsigned i;
    for (i=0;i<4;i++) { slot->bytes[248+i]=(uint8_t)(crc>>(i*8)); STEP(); }
    order();
    slot->words[63]=UINT32_C(0x544d4f43); STEP();
    order();
}
