#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <rtostwin/rtostwin.h>
#include <rtostwin/events.h>
#include <rtostwin/health.h>
static uint64_t now;
uint64_t rtostwin_port_time_now(void) { return now; }
uint32_t rtostwin_port_lock(void) { return 0u; }
void rtostwin_port_unlock(uint32_t saved) { (void)saved; }
rtostwin_status_t rtostwin_port_tx_start(const uint8_t *data,size_t length) {
    size_t i; for(i=0;i<length;i++) printf("%02x",data[i]); putchar('\n'); rtostwin_tx_complete(true); return RTOSTWIN_STATUS_OK;
}
static rtostwin_status_t map(void *c,uint8_t *out,uint16_t cap,uint16_t *length,uint32_t *transaction) {
    static const uint8_t b[14]={1,0,1,0,0,0,2,0,0,0,1,0,0,0};
    (void)c; assert(cap>=sizeof(b)); memcpy(out,b,sizeof(b)); *length=sizeof(b); *transaction=1u; return RTOSTWIN_STATUS_OK;
}
static rtostwin_status_t enumerate(void *c,rtostwin_health_identity_t *ids,uint16_t cap,uint16_t *count) {
    (void)c; assert(cap); ids[0].id=1u; ids[0].generation=2u; *count=1u; return RTOSTWIN_STATUS_OK;
}
static rtostwin_status_t sample(void *c,rtostwin_health_sample_t *v,rtostwin_health_task_runtime_t *tasks,uint16_t cap,uint16_t *count) {
    (void)c; assert(cap); v->flags=3u; v->heap_free=1000u; v->heap_min=500u;
    v->counter_epoch=1u; v->counter_hz=1000u; v->counter_width=32u; v->idle_id=1u; v->idle_generation=2u;
    v->total=100u+now; v->idle=20u+now/2u; tasks[0].id=1u; tasks[0].generation=2u; tasks[0].flags=1u; tasks[0].runtime=v->idle; *count=1u; return RTOSTWIN_STATUS_OK;
}
int main(void) {
    unsigned i; rtostwin_config_t config=RTOSTWIN_CONFIG_INIT; rtostwin_health_config_t health=RTOSTWIN_HEALTH_CONFIG_INIT;
    rtostwin_health_source_t source=RTOSTWIN_HEALTH_SOURCE_INIT;
    assert(rtostwin_init(&config)==RTOSTWIN_STATUS_OK); assert(rtostwin_clock_discontinuity(1000u,1u)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_set_object_map_provider(map,NULL)==RTOSTWIN_STATUS_OK); source.enumerate=enumerate; source.sample=sample;
    health.source=&source; health.sample_period_ms=100u; assert(rtostwin_health_configure(&health)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_start()==RTOSTWIN_STATUS_OK);
    for(i=0u;i<400u;i++) { now=i*10u; (void)rtostwin_poll(1u); }
    return 0;
}
