#include <assert.h>
#include <stdint.h>
#include <string.h>
#include "panic_history.h"
int main(void) {
 uint8_t id[20]={1}; rtostwin_event_t e={0}; rtostwin_panic_history_record_t out[8], before[8]; uint32_t count=99; unsigned i;
 e.timestamp=123; e.id=0x8000;
 assert(rtostwin_history_rearm(id,42)==RTOSTWIN_STATUS_OK);
 for(i=1;i<=8;i++) { e.sequence=i; assert(rtostwin_history_publish(&e,i)==RTOSTWIN_STATUS_OK); }
 memset(out,0x5a,sizeof out); memcpy(before,out,sizeof out);
 assert(rtostwin_history_read(id,42,out,7,&count)==RTOSTWIN_STATUS_FULL);
 assert(count==99 && memcmp(out,before,sizeof out)==0);
 assert(rtostwin_history_read(id,42,out,8,&count)==RTOSTWIN_STATUS_OK && count==8);
 for(i=0;i<8;i++) assert(out[i].sequence==i+1 && out[i].epoch==i+1 && out[i].record_schema==1);
 return 0;
}
