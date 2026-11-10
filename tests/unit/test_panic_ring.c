#include <assert.h>
#include <stdint.h>
#include <setjmp.h>
#include <rtostwin/panic.h>
#include "recording/ring.h"
static jmp_buf env;
static int stop_after=-1, calls;
void rtostwin_history_test_step(void) { if(stop_after>=0 && calls++==stop_after) longjmp(env,1); }
uint32_t rtostwin_port_lock(void) { return 0; }
void rtostwin_port_unlock(uint32_t v) { (void)v; }
int main(void) {
 uint32_t frame[8]={0}, n=99; int cut, steps; rtostwin_panic_config_t cfg={0};
 rtostwin_panic_history_record_t out[4]; rtostwin_event_t e={0};
 cfg.firmware_id[0]=1; cfg.core=RTOSTWIN_PANIC_CORE_M0; cfg.stack_low=(uintptr_t)frame; cfg.stack_high=(uintptr_t)(frame+8);
 assert(rtostwin_panic_configure(&cfg)==RTOSTWIN_STATUS_OK);
 rtostwin_ring_reset(); assert(rtostwin_panic_history_rearm()==RTOSTWIN_STATUS_OK);
 e.timestamp=7; e.id=0x8000; e.sequence=1;
 assert(rtostwin_ring_publish_epoch(&e,5)==RTOSTWIN_STATUS_OK);
 assert(rtostwin_panic_history_read(out,4,&n)==RTOSTWIN_STATUS_OK && n==1 && out[0].sequence==1 && out[0].epoch==5);
 calls=0; stop_after=10000; e.sequence=2; assert(rtostwin_ring_publish_epoch(&e,5)==RTOSTWIN_STATUS_OK); steps=calls; stop_after=-1;
 for(cut=0;cut<steps;cut++) {
   rtostwin_ring_reset(); assert(rtostwin_panic_history_rearm()==RTOSTWIN_STATUS_OK);
   e.sequence=1; assert(rtostwin_ring_publish_epoch(&e,5)==RTOSTWIN_STATUS_OK);
   e.sequence=2; calls=0; stop_after=cut;
   if(setjmp(env)==0) (void)rtostwin_ring_publish_epoch(&e,5);
   stop_after=-1;
   if(rtostwin_panic_history_read(out,4,&n)==RTOSTWIN_STATUS_OK)
     assert((n==1 && out[0].sequence==1) || (n==2 && out[1].sequence==2));
 }
 rtostwin_ring_reset(); assert(rtostwin_panic_history_rearm()==RTOSTWIN_STATUS_OK);
 e.sequence=1; assert(rtostwin_ring_publish_epoch(&e,5)==RTOSTWIN_STATUS_OK);
 rtostwin_ring_reset(); e.sequence=2; assert(rtostwin_ring_publish_epoch(&e,5)==RTOSTWIN_STATUS_OK);
 assert(rtostwin_panic_history_read(out,4,&n)==RTOSTWIN_STATUS_OK && n==1 && out[0].sequence==1);
 return 0;
}
