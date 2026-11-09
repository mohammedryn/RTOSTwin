#include <assert.h>
#include <stdio.h>
#include <rtostwin/rtostwin.h>
#include <rtostwin/spi.h>
#include "core/transfer.h"
#include "protocol/metadata.h"
#include "receiver.h"
static rtostwin_spi_receiver_t peer;
static unsigned depth, starts;
static bool driver_success=true;
static uint64_t tick;
uint32_t rtostwin_app_lock(void) { return depth++; }
void rtostwin_app_unlock(uint32_t saved) { assert(depth==saved+1); depth=saved; }
uint64_t rtostwin_app_time_now(void) { return tick; }
static bool clock_cb(void *p,uint64_t *t) { (void)p; *t=tick; return true; }
static void signals(void *p,bool *ready,bool *done,bool *accept) { (void)p; assert(!depth); *ready=rtostwin_spi_receiver_ready(&peer); *done=peer.done; *accept=peer.accept; }
static void cs(void *p,bool on) { (void)p; assert(!depth); if(on) assert(rtostwin_spi_receiver_begin(&peer)==RTOSTWIN_STATUS_OK); else (void)rtostwin_spi_receiver_end(&peer); }
static rtostwin_status_t shift(void *p,const rtostwin_spi_segment_t seg[3],uint32_t token) {
 size_t i,j; (void)p; assert(!depth); ++starts;
 for(i=0;i<3;i++) for(j=0;j<seg[i].length;j++) rtostwin_spi_receiver_byte(&peer,seg[i].data[j]);
 assert(rtostwin_spi_complete(token,driver_success)==RTOSTWIN_STATUS_OK); return RTOSTWIN_STATUS_OK;
}
static void cancel(void *p,uint32_t token) { (void)p; (void)token; assert(0); }
int main(void) {
 const rtostwin_config_t cfg=RTOSTWIN_CONFIG_INIT; rtostwin_spi_config_t spi=RTOSTWIN_SPI_CONFIG_INIT;
 rtostwin_spi_span_t span; rtostwin_stats_t stats; uint16_t records,bytes; unsigned i,j;
 assert(rtostwin_spi_receiver_init(&peer)==RTOSTWIN_STATUS_OK);
 spi.signals=signals; spi.chip_select=cs; spi.start=shift; spi.cancel=cancel; spi.clock=clock_cb; spi.timeout_ticks=100;
 assert(rtostwin_spi_configure(&spi)==RTOSTWIN_STATUS_OK);
 assert(rtostwin_init(&cfg)==RTOSTWIN_STATUS_OK); assert(rtostwin_set_session_id(42)==RTOSTWIN_STATUS_OK);
 assert(rtostwin_clock_discontinuity(1000000,1)==RTOSTWIN_STATUS_OK); assert(rtostwin_start()==RTOSTWIN_STATUS_OK);
 assert(rtostwin_record(0x8001,2,3)==RTOSTWIN_STATUS_OK); assert(starts==0);
 for(i=0;i<1;i++) {
  assert(rtostwin_protocol_prepare(4,&records,&bytes)==RTOSTWIN_STATUS_OK);
  assert(rtostwin_transfer_send()==RTOSTWIN_STATUS_OK);
  assert(rtostwin_stop()==RTOSTWIN_STATUS_BUSY); assert(rtostwin_init(&cfg)==RTOSTWIN_STATUS_BUSY);
  for(j=0;j<5;j++) assert(rtostwin_spi_service()==RTOSTWIN_STATUS_OK);
  assert(rtostwin_spi_receiver_peek(&peer,&span)==RTOSTWIN_STATUS_OK);
  for(j=0;j<span.length;j++) { printf("%02x",span.data[j]); } puts("");
  assert(rtostwin_spi_receiver_complete(&peer,span.token,true)==RTOSTWIN_STATUS_OK);
 }
 rtostwin_get_stats(&stats); assert(stats.transport_failed_frames==0 && peer.accepted==1 && peer.exported==1 && depth==0);
 /* Driver error is counted by the real core, even if the peer happened to see
  * a complete frame before CS rose; the controller must not retry it. */
 driver_success=false;
 { const uint8_t bytes_to_send[] = { 0xaa, 0x56, 0x01, 0x02 };
   unsigned before=starts;
   assert(rtostwin_transfer_queue(bytes_to_send,sizeof(bytes_to_send),2)==RTOSTWIN_STATUS_OK);
   assert(rtostwin_transfer_send()==RTOSTWIN_STATUS_OK);
   for(j=0;j<5;j++) (void)rtostwin_spi_service();
   rtostwin_get_stats(&stats);
   assert(stats.transport_failed_frames==1 && stats.transport_failed_records==2);
   assert(starts==before+1 && peer.accepted==2);
 }
 return 0;
}
