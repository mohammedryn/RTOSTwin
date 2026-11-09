#include <assert.h>
#include <string.h>
#include <rtostwin/spi.h>
#include <rtostwin/spi_wire.h>
#include "receiver.h"
static rtostwin_spi_receiver_t peer;
static uint64_t now;
static unsigned starts, cancels, completions;
static bool last_success, automatic = true, refuse, corrupt;
static unsigned cs_assertions;
static uint32_t active;
static const uint8_t frame[] = { 0xaa, 0x56, 1, 2 };
uint32_t rtostwin_port_lock(void) { return 0; }
void rtostwin_port_unlock(uint32_t x) { (void)x; }
void rtostwin_tx_complete(bool ok) { ++completions; last_success = ok; }
static bool clock_cb(void *p, uint64_t *out) { (void)p; *out=now; return true; }
static void signals(void *p, bool *ready, bool *done, bool *accept) { (void)p; *ready=rtostwin_spi_receiver_ready(&peer); *done=peer.done; *accept=peer.accept; }
static void cs(void *p, bool asserted) { (void)p; if(asserted) { ++cs_assertions; assert(rtostwin_spi_receiver_begin(&peer)==RTOSTWIN_STATUS_OK); } else (void)rtostwin_spi_receiver_end(&peer); }
static rtostwin_status_t start(void *p, const rtostwin_spi_segment_t seg[3], uint32_t token) {
 size_t i,j; (void)p; ++starts; active=token;
 if(refuse) return RTOSTWIN_STATUS_BUSY;
 for(i=0;i<3;i++) for(j=0;j<seg[i].length;j++) rtostwin_spi_receiver_byte(&peer,(uint8_t)(seg[i].data[j] ^ ((corrupt && i==2 && j==0) ? 1 : 0)));
 if(automatic) assert(rtostwin_spi_complete(token,true)==RTOSTWIN_STATUS_OK);
 return RTOSTWIN_STATUS_OK;
}
static void cancel(void *p,uint32_t token) { (void)p; assert(token==active); ++cancels; }
int main(void) {
 rtostwin_spi_config_t cfg=RTOSTWIN_SPI_CONFIG_INIT; rtostwin_spi_span_t span; unsigned i;
 cfg.signals=signals; cfg.chip_select=cs; cfg.start=start; cfg.cancel=cancel; cfg.clock=clock_cb; cfg.timeout_ticks=10;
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
 return 0;
}
