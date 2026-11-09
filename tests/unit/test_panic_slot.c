#include <assert.h>
#include <stdint.h>
#include <string.h>
#include "panic_slot.h"
#include "panic_validate.h"
static void put32(uint8_t *p, uint32_t x) { unsigned i; for(i=0;i<4;i++) p[i]=(uint8_t)(x>>(8*i)); }
int main(void) {
 rtostwin_panic_slot_t slot; uint8_t body[244]={0}, id[20]={1}; unsigned cut, i;
 body[0]=1; body[3]=1; memcpy(body+4,id,20); memset(body+36,255,8);
 put32(body+48,128); put32(body+232,0x1234);
 for(cut=0;cut<=244;cut++) {
   memset(&slot,0,sizeof slot); rtostwin_panic_slot_begin(&slot);
   for(i=0;i<cut;i++) rtostwin_panic_slot_write(&slot,4+i,body[i]);
   assert(!rtostwin_panic_validate(slot.bytes,id,0x1234));
 }
 rtostwin_panic_slot_begin(&slot);
 for(i=0;i<244;i++) rtostwin_panic_slot_write(&slot,4+i,body[i]);
 assert(!rtostwin_panic_validate(slot.bytes,id,0x1234));
 rtostwin_panic_slot_commit(&slot); assert(rtostwin_panic_validate(slot.bytes,id,0x1234));
 rtostwin_panic_slot_begin(&slot); assert(!rtostwin_panic_validate(slot.bytes,id,0x1234));
 return 0;
}
