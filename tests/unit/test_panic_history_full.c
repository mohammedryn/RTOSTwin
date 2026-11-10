#include <assert.h>
#include <stdint.h>
#include <string.h>
#include "panic_history.h"
#include "panic_slot.h"
void rtostwin_history_test_step(void) { }
void rtostwin_history_test_corrupt(unsigned offset);
int main(void) {
 uint8_t id[20]={1}; rtostwin_event_t e={0}; rtostwin_panic_history_record_t out[8], before[8]; uint32_t count=99; unsigned i; rtostwin_panic_slot_t slot;
 e.timestamp=123; e.id=0x8000;
 assert(rtostwin_history_rearm(id,42)==RTOSTWIN_STATUS_OK);
 for(i=1;i<=8;i++) { e.sequence=i; assert(rtostwin_history_publish(&e,i)==RTOSTWIN_STATUS_OK); }
 memset(out,0x5a,sizeof out); memcpy(before,out,sizeof out);
 assert(rtostwin_history_read(id,42,out,7,&count)==RTOSTWIN_STATUS_FULL);
 assert(count==99 && memcmp(out,before,sizeof out)==0);
 assert(rtostwin_history_read(id,42,out,8,&count)==RTOSTWIN_STATUS_OK && count==8);
 for(i=0;i<8;i++) assert(out[i].sequence==i+1 && out[i].epoch==i+1 && out[i].record_schema==2);
 rtostwin_history_bind();
 e.sequence=9; assert(rtostwin_history_publish(&e,9)==RTOSTWIN_STATUS_NOT_READY);
 assert(rtostwin_history_read(id,42,out,8,&count)==RTOSTWIN_STATUS_OK && count==8);
 memset(&slot,0,sizeof slot);
 assert(rtostwin_history_inline(id,42,8,&slot)==0);
 assert(slot.bytes[136]==0);
 assert(rtostwin_history_rearm(id,42)==RTOSTWIN_STATUS_OK);
 for(i=1;i<=5;i++) { e.sequence=i; e.id=0x8000; assert(rtostwin_history_publish(&e,9)==RTOSTWIN_STATUS_OK); }
 assert(rtostwin_history_inline(id,42,9,&slot)==4 && slot.bytes[136]==4 && slot.bytes[148]==2);
 memset(&slot,0,sizeof slot);
 e.sequence=6; e.id=0x1003; assert(rtostwin_history_publish(&e,9)==RTOSTWIN_STATUS_OK);
 assert(rtostwin_history_inline(id,42,9,&slot)==0 && slot.bytes[136]==0);
 assert(rtostwin_history_rearm(id,42)==RTOSTWIN_STATUS_OK);
 for(i=1;i<=8;i++) { e.sequence=i; e.id=0x8000; assert(rtostwin_history_publish(&e,9)==RTOSTWIN_STATUS_OK); }
 /* Corruption in older, non-selected generation 2 cannot corrupt the newest four. */
 rtostwin_history_test_corrupt(44+40+5);
 e.sequence=9; assert(rtostwin_history_publish(&e,9)==RTOSTWIN_STATUS_OK);
 assert(rtostwin_history_read(id,42,out,8,&count)!=RTOSTWIN_STATUS_OK);
 memset(&slot,0,sizeof slot); assert(rtostwin_history_inline(id,42,9,&slot)==4);
 /* A corrupt selected generation is never emitted. */
 rtostwin_history_test_corrupt(44+40*6+5);
 memset(&slot,0,sizeof slot); assert(rtostwin_history_inline(id,42,9,&slot)==0);
 assert(rtostwin_history_rearm(id,42)==RTOSTWIN_STATUS_OK);
 e.sequence=1; e.id=0x8000; assert(rtostwin_history_publish(&e,9)==RTOSTWIN_STATUS_OK);
 e.sequence=2; e.id=0x7000; assert(rtostwin_history_publish(&e,9)==RTOSTWIN_STATUS_INVALID);
 assert(rtostwin_history_read(id,42,out,8,&count)!=RTOSTWIN_STATUS_OK);
 return 0;
}
