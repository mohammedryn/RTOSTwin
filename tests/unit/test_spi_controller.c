#include <assert.h>
#include <string.h>
#include <rtostwin/spi.h>
#include <rtostwin/spi_wire.h>
#include "receiver.h"
static rtostwin_spi_receiver_t peer;
static uint64_t now;
static unsigned starts, cancels, completions, depth;
static rtostwin_spi_config_t *current_cfg;
static bool last_success, automatic = true, refuse, corrupt, stuck_arm, contradictory, clock_ok=true, hide_done, reenter;
static const uint8_t *held_frame;
static unsigned cs_assertions;
static uint32_t active;
static const uint8_t frame[] = { 0xaa, 0x56, 1, 2 };
uint32_t rtostwin_port_lock(void) { return depth++; }
void rtostwin_port_unlock(uint32_t x) { assert(depth==x+1); depth=x; }
void rtostwin_tx_complete(bool ok) { assert(!depth); ++completions; last_success = ok; }
static bool clock_cb(void *p, uint64_t *out) { (void)p; assert(!depth); *out=now; return clock_ok; }
static void signals(void *p, bool *ready, bool *done, bool *accept) { (void)p; assert(!depth); *ready=rtostwin_spi_receiver_ready(&peer); *done=peer.done; *accept=peer.accept; if(stuck_arm) { *ready=true; *done=true; } if(hide_done) *done=false; }
static void cs(void *p, bool asserted) { (void)p; assert(!depth); if(asserted) { ++cs_assertions; assert(rtostwin_spi_receiver_begin(&peer)==RTOSTWIN_STATUS_OK); } else (void)rtostwin_spi_receiver_end(&peer); }
static rtostwin_status_t start(void *p, const rtostwin_spi_segment_t seg[3], uint32_t token) {
 size_t i,j; (void)p; assert(!depth); ++starts; active=token;
 if(reenter) { assert(rtostwin_spi_service()==RTOSTWIN_STATUS_BUSY); assert(rtostwin_spi_configure(current_cfg)==RTOSTWIN_STATUS_BUSY); }
 if(refuse) return RTOSTWIN_STATUS_BUSY;
 held_frame=seg[1].data;
 for(i=0;i<3;i++) for(j=0;j<seg[i].length;j++) rtostwin_spi_receiver_byte(&peer,(uint8_t)(seg[i].data[j] ^ ((corrupt && i==2 && j==0) ? 1 : 0)));
 if(automatic) assert(rtostwin_spi_complete(token,true)==RTOSTWIN_STATUS_OK);
 return contradictory ? RTOSTWIN_STATUS_BUSY : RTOSTWIN_STATUS_OK;
}
static void cancel(void *p,uint32_t token) { (void)p; assert(!depth); assert(token==active); ++cancels; }
int main(void) {
 rtostwin_spi_config_t cfg=RTOSTWIN_SPI_CONFIG_INIT; rtostwin_spi_span_t span; unsigned i;
 current_cfg=&cfg; cfg.signals=signals; cfg.chip_select=cs; cfg.start=start; cfg.cancel=cancel; cfg.clock=clock_cb; cfg.timeout_ticks=10;
 assert(rtostwin_spi_receiver_init(&peer)==RTOSTWIN_STATUS_OK);
 assert(rtostwin_spi_configure(&cfg)==RTOSTWIN_STATUS_OK);
 assert(rtostwin_spi_tx_start(frame,sizeof(frame))==RTOSTWIN_STATUS_OK);
 for(i=0;i<5;i++) (void)rtostwin_spi_service();
 assert(completions==1 && last_success && peer.accepted==1);
 assert(rtostwin_spi_receiver_peek(&peer,&span)==RTOSTWIN_STATUS_OK);
 assert(span.length==sizeof(frame) && memcmp(span.data,frame,sizeof(frame))==0);
 assert(rtostwin_spi_receiver_complete(&peer,span.token,true)==RTOSTWIN_STATUS_OK);
 automatic=false;
 assert(rtostwin_spi_tx_start(frame,sizeof(frame))==RTOSTWIN_STATUS_OK);
 for(i=0;i<2;i++) (void)rtostwin_spi_service();
 now=11; (void)rtostwin_spi_service(); (void)rtostwin_spi_service();
 assert(cancels==1 && completions==1);
 assert(rtostwin_spi_configure(&cfg)==RTOSTWIN_STATUS_BUSY);
 assert(rtostwin_spi_complete(active,false)==RTOSTWIN_STATUS_OK);
 for(i=0;i<3;i++) (void)rtostwin_spi_service();
 assert(completions==2 && !last_success);
 assert(rtostwin_spi_complete(active,true)==RTOSTWIN_STATUS_INVALID);
 /* Timeout can have committed despite the failure: consume the uncertain result. */
 assert(rtostwin_spi_receiver_peek(&peer,&span)==RTOSTWIN_STATUS_OK);
 assert(rtostwin_spi_receiver_complete(&peer,span.token,true)==RTOSTWIN_STATUS_OK);
 /* Refused shifts and malformed transactions are failures, never success. */
 refuse=true; automatic=true;
 assert(rtostwin_spi_tx_start(frame,sizeof(frame))==RTOSTWIN_STATUS_OK);
 for(i=0;i<5;i++) (void)rtostwin_spi_service();
 assert(completions==3 && !last_success);
 refuse=false; corrupt=true;
 assert(rtostwin_spi_tx_start(frame,sizeof(frame))==RTOSTWIN_STATUS_OK);
 for(i=0;i<5;i++) (void)rtostwin_spi_service();
 assert(completions==4 && !last_success && peer.rejected>0);
 corrupt=false;
 /* Fill both peer slots: repeated submissions cannot assert CS or take ownership. */
 for(i=0;i<2;i++) { unsigned j; assert(rtostwin_spi_tx_start(frame,sizeof(frame))==RTOSTWIN_STATUS_OK); for(j=0;j<5;j++) (void)rtostwin_spi_service(); }
 { unsigned cs_before=cs_assertions, start_before=starts;
   assert(rtostwin_spi_tx_start(frame,sizeof(frame))==RTOSTWIN_STATUS_BUSY);
   assert(rtostwin_spi_tx_start(frame,sizeof(frame))==RTOSTWIN_STATUS_BUSY);
   assert(cs_assertions==cs_before && starts==start_before); }
 assert(rtostwin_spi_receiver_peek(&peer,&span)==RTOSTWIN_STATUS_OK);
 assert(rtostwin_spi_receiver_complete(&peer,span.token,true)==RTOSTWIN_STATUS_OK);
 assert(rtostwin_spi_tx_start(frame,sizeof(frame))==RTOSTWIN_STATUS_OK);
 for(i=0;i<5;i++) (void)rtostwin_spi_service();
 assert(completions==7 && last_success);
 /* Clock rollback between attempts fails closed even when the peer is ready. */
 assert(rtostwin_spi_receiver_peek(&peer,&span)==RTOSTWIN_STATUS_OK);
 assert(rtostwin_spi_receiver_complete(&peer,span.token,true)==RTOSTWIN_STATUS_OK);
 now=0;
 assert(rtostwin_spi_tx_start(frame,sizeof(frame))==RTOSTWIN_STATUS_NOT_READY);
 /* New configuration may establish a new clock domain, only while idle. */
 assert(rtostwin_spi_configure(&cfg)==RTOSTWIN_STATUS_OK);
 assert(rtostwin_spi_receiver_init(&peer)==RTOSTWIN_STATUS_OK);
 { uint32_t old=active; unsigned before=starts, done_before=completions;
   automatic=false;
   assert(rtostwin_spi_tx_start(frame,sizeof(frame))==RTOSTWIN_STATUS_OK);
   assert(rtostwin_spi_service()==RTOSTWIN_STATUS_OK); /* assert CS */
   stuck_arm=true;
   for(i=0;i<3;i++) assert(rtostwin_spi_service()==RTOSTWIN_STATUS_OK);
   assert(starts==before && completions==done_before); /* stale DONE cannot arm */
   stuck_arm=false;
   assert(rtostwin_spi_service()==RTOSTWIN_STATUS_OK);
   assert(starts==before+1 && held_frame==frame);
   assert(rtostwin_spi_complete(old,true)==RTOSTWIN_STATUS_INVALID);
   now=11;
   for(i=0;i<8;i++) assert(rtostwin_spi_service()==RTOSTWIN_STATUS_OK);
   assert(completions==done_before && peer.selected && memcmp(held_frame,frame,sizeof(frame))==0);
   assert(rtostwin_spi_configure(&cfg)==RTOSTWIN_STATUS_BUSY);
   assert(rtostwin_spi_complete(active,false)==RTOSTWIN_STATUS_OK);
   assert(rtostwin_spi_complete(active,true)==RTOSTWIN_STATUS_INVALID);
   for(i=0;i<2;i++) assert(rtostwin_spi_service()==RTOSTWIN_STATUS_OK);
   assert(completions==done_before+1 && !last_success);
 }
 assert(rtostwin_spi_receiver_init(&peer)==RTOSTWIN_STATUS_OK);
 automatic=true; contradictory=true;
 assert(rtostwin_spi_tx_start(frame,sizeof(frame))==RTOSTWIN_STATUS_OK);
 for(i=0;i<5;i++) (void)rtostwin_spi_service();
 assert(!last_success); /* inline completion and refusal is never accepted */
 contradictory=false;
 assert(rtostwin_spi_receiver_init(&peer)==RTOSTWIN_STATUS_OK);
 clock_ok=false;
 assert(rtostwin_spi_tx_start(frame,sizeof(frame))==RTOSTWIN_STATUS_NOT_READY);
 clock_ok=true;
 assert(rtostwin_spi_tx_start(frame,sizeof(frame))==RTOSTWIN_STATUS_OK);
 clock_ok=false;
 for(i=0;i<2;i++) (void)rtostwin_spi_service();
 assert(!last_success && !peer.selected);
 clock_ok=true;
 assert(rtostwin_spi_configure(&cfg)==RTOSTWIN_STATUS_OK);
 assert(rtostwin_spi_receiver_init(&peer)==RTOSTWIN_STATUS_OK);
 { unsigned before=completions;
   reenter=true;
   assert(rtostwin_spi_tx_start(frame,sizeof(frame))==RTOSTWIN_STATUS_OK);
   for(i=0;i<3;i++) assert(rtostwin_spi_service()==RTOSTWIN_STATUS_OK);
   hide_done=true;
   for(i=0;i<3;i++) assert(rtostwin_spi_service()==RTOSTWIN_STATUS_OK);
   assert(completions==before); /* DMA completion is not peer acceptance. */
   hide_done=false;
   for(i=0;i<2;i++) assert(rtostwin_spi_service()==RTOSTWIN_STATUS_OK);
   assert(completions==before+1 && last_success && depth==0);
 }
 return 0;
}
