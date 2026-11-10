#include <assert.h>
#include <stdint.h>
#include <rtostwin/panic.h>
#include "panic_history.h"
int main(void) {
 uint32_t frame[8]={0}; rtostwin_panic_config_t cfg={0}; rtostwin_fault_input_t in={0};
 rtostwin_event_t e={0}; rtostwin_panic_t out; rtostwin_panic_history_record_t records[4]; uint32_t count=0;
 cfg.firmware_id[0]=1; cfg.core=RTOSTWIN_PANIC_CORE_M0; cfg.stack_low=(uintptr_t)frame; cfg.stack_high=(uintptr_t)(frame+8);
 assert(rtostwin_panic_configure(&cfg)==RTOSTWIN_STATUS_OK);
 assert(rtostwin_panic_history_rearm()==RTOSTWIN_STATUS_OK);
 e.timestamp=5; e.sequence=1; e.id=0x8000; assert(rtostwin_history_publish(&e,3)==RTOSTWIN_STATUS_OK);
 in.msp=(uintptr_t)frame; in.exc_return=0xfffffff9u; in.clock_epoch=3;
 assert(rtostwin_panic_capture(&in)==RTOSTWIN_STATUS_OK && rtostwin_panic_read(&out)==RTOSTWIN_STATUS_OK);
 assert(out.bytes[136]==1 && (out.bytes[54]&2u));
 assert(rtostwin_panic_history_read(records,4,&count)==RTOSTWIN_STATUS_OK && count==1 && records[0].epoch==3);
 in.clock_epoch=4; assert(rtostwin_panic_capture(&in)==RTOSTWIN_STATUS_OK && rtostwin_panic_read(&out)==RTOSTWIN_STATUS_OK);
 assert(out.bytes[136]==0 && !(out.bytes[54]&2u));
 return 0;
}
