#include <assert.h>
#include <rtostwin/spi.h>
static bool selected;
static unsigned completions;
uint32_t rtostwin_port_lock(void) { return 0; }
void rtostwin_port_unlock(uint32_t s) { (void)s; }
void rtostwin_tx_complete(bool ok) { assert(ok); ++completions; }
static bool clock_cb(void *p, uint64_t *out) { (void)p; *out=0; return true; }
static void signals(void *p, bool *ready, bool *done, bool *accept) {
 (void)p; *ready=!selected; *done=!selected; *accept=true;
}
static void cs(void *p, bool on) { (void)p; selected=on; }
static rtostwin_status_t start(void *p,const rtostwin_spi_segment_t seg[3],uint32_t token) {
 (void)p; (void)seg; assert(token==1); assert(rtostwin_spi_complete(token,true)==RTOSTWIN_STATUS_OK); return RTOSTWIN_STATUS_OK;
}
static void cancel(void *p,uint32_t token) { (void)p; (void)token; assert(0); }
int main(void) {
 rtostwin_spi_config_t cfg=RTOSTWIN_SPI_CONFIG_INIT; const uint8_t data=1; unsigned i;
 cfg.signals=signals; cfg.chip_select=cs; cfg.start=start; cfg.cancel=cancel; cfg.clock=clock_cb; cfg.timeout_ticks=1;
 assert(rtostwin_spi_configure(&cfg)==RTOSTWIN_STATUS_OK);
 assert(rtostwin_spi_tx_start(&data,1)==RTOSTWIN_STATUS_OK);
 for(i=0;i<5;i++) assert(rtostwin_spi_service()==RTOSTWIN_STATUS_OK);
 assert(completions==1);
 assert(rtostwin_spi_configure(&cfg)==RTOSTWIN_STATUS_OK);
 assert(rtostwin_spi_tx_start(&data,1)==RTOSTWIN_STATUS_FULL);
 return 0;
}
