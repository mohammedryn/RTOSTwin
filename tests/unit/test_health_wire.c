#include <assert.h>
#include <string.h>
#include <rtostwin/rtostwin.h>
#include <rtostwin/events.h>
#include <rtostwin/health.h>
#include "fakes/fake_port.h"
static unsigned calls;
static rtostwin_status_t map(void *c,uint8_t *out,uint16_t cap,uint16_t *len,uint32_t *tx) {
    static const uint8_t data[14]={1,0,1,0,0,0,2,0,0,0,1,0,0,0};
    (void)c; assert(cap>=sizeof(data)); memcpy(out,data,sizeof(data)); *len=sizeof(data); *tx=1u; return RTOSTWIN_STATUS_OK;
}
static rtostwin_status_t enumerate(void *c,rtostwin_health_identity_t *v,uint16_t cap,uint16_t *count) {
    (void)c; assert(!fake_lock_depth && cap); ++calls; v[0].id=1u; v[0].generation=2u; *count=1u; return RTOSTWIN_STATUS_OK;
}
static rtostwin_status_t sample(void *c,rtostwin_health_sample_t *v,rtostwin_health_task_runtime_t *t,uint16_t cap,uint16_t *count) {
    (void)c; assert(!fake_lock_depth && cap); ++calls; v->flags=3u; v->heap_free=1000u; v->heap_min=500u;
    v->counter_epoch=1u; v->counter_hz=1000u; v->counter_width=32u; v->idle_id=1u; v->idle_generation=2u;
    v->total=100u+fake_time_value; v->idle=20u+fake_time_value/2u;
    t[0].id=1u; t[0].generation=2u; t[0].flags=1u; t[0].runtime=v->idle; *count=1u; return RTOSTWIN_STATUS_OK;
}
int main(void) {
    rtostwin_config_t config=RTOSTWIN_CONFIG_INIT; rtostwin_health_config_t health=RTOSTWIN_HEALTH_CONFIG_INIT;
    rtostwin_health_source_t source=RTOSTWIN_HEALTH_SOURCE_INIT; rtostwin_poll_result_t result;
    fake_port_reset(); fake_tx_complete_inline=true;
    assert(rtostwin_init(&config)==RTOSTWIN_STATUS_OK); assert(rtostwin_clock_discontinuity(1000u,1u)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_set_object_map_provider(map,0)==RTOSTWIN_STATUS_OK);
    source.enumerate=enumerate; source.sample=sample; health.source=&source; health.sample_period_ms=100u;
    assert(rtostwin_health_configure(&health)==RTOSTWIN_STATUS_OK); assert(rtostwin_start()==RTOSTWIN_STATUS_OK);
    result=rtostwin_poll(0u); assert(result.status==RTOSTWIN_STATUS_OK && calls==0u && fake_time_reads==0u);
    rtostwin_poll(1u); assert(fake_tx_data[3]==1u && (fake_tx_data[26]&4u));
    rtostwin_poll(1u); assert(fake_tx_data[3]==2u);
    rtostwin_poll(1u); assert(fake_tx_data[3]==2u);
    rtostwin_poll(1u); assert(fake_tx_data[3]==4u && fake_tx_data[40]==1u);
    fake_time_value=100u; rtostwin_poll(1u);
    assert(fake_tx_data[3]==4u && fake_tx_data[40]==11u && fake_tx_data[52]==100u && fake_tx_data[56]==50u);
    {
        uint8_t frozen[128]; size_t length;
        fake_tx_result=RTOSTWIN_STATUS_BUSY; fake_time_value=200u; result=rtostwin_poll(1u);
        assert(result.status==RTOSTWIN_STATUS_BUSY && fake_tx_data[3]==4u);
        length=fake_tx_size; memcpy(frozen,fake_tx_data,length);
        fake_time_value=300u; result=rtostwin_poll(1u);
        assert(result.status==RTOSTWIN_STATUS_BUSY && fake_tx_size==length && memcmp(frozen,fake_tx_data,length)==0);
        assert(rtostwin_stop()==RTOSTWIN_STATUS_OK);
        result=rtostwin_poll(1u); assert(result.status==RTOSTWIN_STATUS_BUSY && memcmp(frozen,fake_tx_data,length)==0);
        fake_tx_result=RTOSTWIN_STATUS_OK;
        result=rtostwin_poll(1u); assert(result.status==RTOSTWIN_STATUS_OK && memcmp(frozen,fake_tx_data,length)==0);
    }
    return 0;
}
