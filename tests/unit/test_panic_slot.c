#include <assert.h>
#include <setjmp.h>
#include <stdint.h>
#include <string.h>
#include "panic_slot.h"
#include "panic_validate.h"
static jmp_buf env;
static int stop_after=-1, calls;
static rtostwin_panic_slot_t slot;
void rtostwin_panic_slot_test_step(void) { if(stop_after>=0 && calls++==stop_after) longjmp(env,1); }
static void put32(uint8_t *p, uint32_t x) { unsigned i; for(i=0;i<4;i++) p[i]=(uint8_t)(x>>(8*i)); }
static void publish(uint8_t body[244]) { unsigned i; rtostwin_panic_slot_begin(&slot); for(i=0;i<244;i++) rtostwin_panic_slot_write(&slot,4+i,body[i]); rtostwin_panic_slot_commit(&slot); }
int main(void) {
 uint8_t body[244]={0}, id[20]={1}; int cut, steps;
 body[0]=1; body[3]=1; memcpy(body+4,id,20); memset(body+36,255,8);
 put32(body+48,128); put32(body+232,0x1234);
 calls=0; stop_after=10000; publish(body); steps=calls; stop_after=-1; assert(steps>=251);
 for(cut=0;cut<steps;cut++) {
   body[44]=11; publish(body); assert(rtostwin_panic_validate(slot.bytes,id,0x1234));
   body[44]=22; calls=0; stop_after=cut;
   if(setjmp(env)==0) publish(body);
   stop_after=-1;
   if(rtostwin_panic_validate(slot.bytes,id,0x1234)) assert(slot.bytes[48]==11 || slot.bytes[48]==22);
 }
 body[44]=22; publish(body); assert(rtostwin_panic_validate(slot.bytes,id,0x1234));
 rtostwin_panic_slot_begin(&slot); assert(!rtostwin_panic_validate(slot.bytes,id,0x1234));
 return 0;
}
