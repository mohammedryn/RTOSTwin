#include <assert.h>
#include <setjmp.h>
#include <stdint.h>
#include "panic_history.h"
void rtostwin_history_test_corrupt(unsigned offset);
static jmp_buf env;
static int stop_after=-1, calls;
void rtostwin_history_test_step(void) { if (stop_after>=0 && calls++==stop_after) longjmp(env,1); }
int main(void) {
 uint8_t id[20]={1}; rtostwin_event_t e={0}; rtostwin_panic_history_record_t out[4]; uint32_t count=0; int cut, steps;
 e.timestamp=100; e.sequence=1; e.id=0x8000;
 assert(rtostwin_history_rearm(id,42)==RTOSTWIN_STATUS_OK);
 assert(rtostwin_history_publish(&e,9)==RTOSTWIN_STATUS_OK);
 assert(rtostwin_history_read(id,42,out,4,&count)==RTOSTWIN_STATUS_OK && count==1 && out[0].sequence==1 && out[0].epoch==9);
 for(cut=0;cut<84;cut++) {
   rtostwin_history_test_corrupt((unsigned)cut);
   assert(rtostwin_history_read(id,42,out,4,&count)!=RTOSTWIN_STATUS_OK);
   rtostwin_history_test_corrupt((unsigned)cut);
 }
 e.sequence=2; calls=0; stop_after=10000; assert(rtostwin_history_publish(&e,10)==RTOSTWIN_STATUS_OK); steps=calls; stop_after=-1;
 for(cut=0;cut<steps;cut++) {
   assert(rtostwin_history_rearm(id,42)==RTOSTWIN_STATUS_OK);
   e.sequence=1; assert(rtostwin_history_publish(&e,9)==RTOSTWIN_STATUS_OK);
   e.sequence=2; calls=0; stop_after=cut;
   if (setjmp(env)==0) (void)rtostwin_history_publish(&e,10);
   stop_after=-1;
   if (rtostwin_history_read(id,42,out,4,&count)==RTOSTWIN_STATUS_OK) {
     assert((count==1 && out[0].sequence==1) ||
            (count==2 && out[0].sequence==1 && out[1].sequence==2));
   }
 }
 assert(rtostwin_history_rearm(id,42)==RTOSTWIN_STATUS_OK);
 for(cut=1;cut<=4;cut++) { e.sequence=(uint32_t)cut; assert(rtostwin_history_publish(&e,9)==RTOSTWIN_STATUS_OK); }
 e.sequence=5; calls=0; stop_after=10000; assert(rtostwin_history_publish(&e,9)==RTOSTWIN_STATUS_OK); steps=calls; stop_after=-1;
 for(cut=0;cut<steps;cut++) {
   int n; assert(rtostwin_history_rearm(id,42)==RTOSTWIN_STATUS_OK);
   for(n=1;n<=4;n++) { e.sequence=(uint32_t)n; assert(rtostwin_history_publish(&e,9)==RTOSTWIN_STATUS_OK); }
   e.sequence=5; calls=0; stop_after=cut;
   if(setjmp(env)==0) (void)rtostwin_history_publish(&e,9);
   stop_after=-1;
   if(rtostwin_history_read(id,42,out,4,&count)==RTOSTWIN_STATUS_OK) {
     assert(count==4 && ((out[0].sequence==1 && out[3].sequence==4) ||
                              (out[0].sequence==2 && out[3].sequence==5)));
   }
 }
 assert(rtostwin_history_rearm(id,42)==RTOSTWIN_STATUS_OK);
 for(cut=1;cut<=6;cut++) { e.sequence=(uint32_t)cut; assert(rtostwin_history_publish(&e,9)==RTOSTWIN_STATUS_OK); }
 assert(rtostwin_history_read(id,42,out,4,&count)==RTOSTWIN_STATUS_OK && count==4);
 assert(out[0].sequence==3 && out[3].sequence==6);
 e.sequence=0; assert(rtostwin_history_publish(&e,9)==RTOSTWIN_STATUS_FULL);
 assert(rtostwin_history_read(id,42,out,4,&count)!=RTOSTWIN_STATUS_OK);
 return 0;
}
