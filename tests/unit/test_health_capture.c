#include <assert.h>
#include <rtostwin/health.h>
#include "health/health.h"
static bool running; static uint32_t total=100u, idle=20u, malformed, counter_epoch=1u;
uint32_t rtostwin_port_lock(void) { return 0u; }
void rtostwin_port_unlock(uint32_t saved) { (void)saved; }
rtostwin_status_t rtostwin_core_service_enter(void) { return RTOSTWIN_STATUS_OK; }
void rtostwin_core_service_leave(void) {}
bool rtostwin_core_initialized(void) { return true; }
bool rtostwin_core_running(void) { return running; }
uint32_t rtostwin_core_categories(void) { return 16u; }
static rtostwin_status_t enumerate(void *c,rtostwin_health_identity_t *v,uint16_t cap,uint16_t *n) {
    (void)c; assert(cap); v[0].id=1u; v[0].generation=2u; *n=1u; return RTOSTWIN_STATUS_OK;
}
static rtostwin_status_t sample(void *c,rtostwin_health_sample_t *v,rtostwin_health_task_runtime_t *tasks,uint16_t cap,uint16_t *n) {
    (void)c; assert(cap); v->flags=3u; v->heap_free=1000u; v->heap_min=500u;
    v->counter_epoch=counter_epoch; v->counter_hz=1000u; v->counter_width=32u; v->idle_id=1u; v->idle_generation=2u;
    v->total=total; v->idle=idle; tasks[0].id=1u; tasks[0].generation=2u; tasks[0].flags=1u; tasks[0].runtime=idle; *n=1u;
    if(malformed==1u) v->flags|=0x80u;
    if(malformed==2u) tasks[0].generation=3u;
    if(malformed==3u) *n=(uint16_t)(cap+1u);
    if(malformed==4u) { v->flags=2u; v->heap_free=1u; }
    if(malformed==5u) tasks[0].runtime=idle+1u;
    return RTOSTWIN_STATUS_OK;
}
static rtostwin_status_t water(void *c,uint32_t id,uint32_t generation,uint32_t *value) {
    (void)c; assert(id==1u && generation==2u); *value=4u; return RTOSTWIN_STATUS_OK;
}
int main(void) {
    rtostwin_health_source_t src=RTOSTWIN_HEALTH_SOURCE_INIT; rtostwin_health_config_t cfg=RTOSTWIN_HEALTH_CONFIG_INIT;
    rtostwin_clock_info_t clock={1000u,1u,0u}; const uint8_t *body; uint16_t len; uint32_t tx;
    src.enumerate=enumerate; src.sample=sample; cfg.source=&src; cfg.sample_period_ms=100u; cfg.enumeration_period_ms=10000u;
    rtostwin_health_reset(); assert(rtostwin_health_configure(&cfg)==RTOSTWIN_STATUS_OK); running=true;
    rtostwin_health_service(&clock,0u); rtostwin_health_service(&clock,0u);
    assert(rtostwin_health_pending(1u,&body,&len,&tx) && len==40u && tx==1u && body[0]==1u);
    rtostwin_health_consumed(); total=200u; idle=60u;
    rtostwin_health_service(&clock,100u);
    assert(rtostwin_health_pending(1u,&body,&len,&tx) && tx==2u && body[0]==11u);
    assert(body[12]==100u && body[16]==40u && body[36]==40u);
    assert(!rtostwin_health_pending(2u,&body,&len,&tx));
    running=false; rtostwin_health_reset(); src.watermark_step=water;
    cfg.sample_period_ms=0u; cfg.watermark_period_ms=100u;
    assert(rtostwin_health_configure(&cfg)==RTOSTWIN_STATUS_OK); running=true;
    rtostwin_health_service(&clock,0u); rtostwin_health_service(&clock,0u);
    assert(rtostwin_health_pending(1u,&body,&len,&tx) && body[0]==4u && body[32]==4u);
    running=false; cfg.sample_period_ms=100u; assert(rtostwin_health_configure(&cfg)==RTOSTWIN_STATUS_OK); running=true;
    rtostwin_health_service(&clock,1u); rtostwin_health_service(&clock,1u); rtostwin_health_service(&clock,1u);
    rtostwin_health_consumed(); clock.epoch=2u;
    rtostwin_health_service(&clock,2u); rtostwin_health_service(&clock,2u);
    assert(rtostwin_health_pending(2u,&body,&len,&tx) && (body[0]&4u)==0u);
    clock.epoch=1u;
    running=false; rtostwin_health_reset(); cfg.sample_period_ms=100u; cfg.watermark_period_ms=0u;
    counter_epoch=1u; assert(rtostwin_health_configure(&cfg)==RTOSTWIN_STATUS_OK); running=true;
    rtostwin_health_service(&clock,0u); rtostwin_health_service(&clock,0u);
    assert(rtostwin_health_pending(1u,&body,&len,&tx) && tx==1u);
    counter_epoch=2u; rtostwin_health_service(&clock,100u);
    assert(rtostwin_health_pending(1u,&body,&len,&tx) && tx==2u && (body[0]&2u)==0u);
    counter_epoch=1u;
    for(malformed=1u;malformed<=5u;malformed++) {
        running=false; rtostwin_health_reset(); cfg.sample_period_ms=100u; cfg.watermark_period_ms=0u;
        assert(rtostwin_health_configure(&cfg)==RTOSTWIN_STATUS_OK); running=true;
        rtostwin_health_service(&clock,0u); rtostwin_health_service(&clock,0u);
        assert(!rtostwin_health_pending(1u,&body,&len,&tx));
    }
    return 0;
}
