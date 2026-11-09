#include <assert.h>
#include <rtostwin/health.h>
#include "health/health.h"
static uint32_t calls[3], depth;
static bool running;
uint32_t rtostwin_port_lock(void) { return depth++; }
void rtostwin_port_unlock(uint32_t previous) { assert(depth==previous+1u); depth=previous; }
rtostwin_status_t rtostwin_core_service_enter(void) { return RTOSTWIN_STATUS_OK; }
void rtostwin_core_service_leave(void) {}
bool rtostwin_core_initialized(void) { return true; }
bool rtostwin_core_running(void) { return running; }
uint32_t rtostwin_core_categories(void) { return 16u; }
static rtostwin_status_t enumerate(void *c, rtostwin_health_identity_t *v,uint16_t n,uint16_t *count) {
    (void)c; assert(depth==0u && n>0u); calls[0]++; v[0].id=1u; v[0].generation=2u; *count=1u; return RTOSTWIN_STATUS_OK;
}
static rtostwin_status_t sample(void *c,rtostwin_health_sample_t *s,rtostwin_health_task_runtime_t *v,uint16_t n,uint16_t *count) {
    (void)c; (void)s; (void)v; (void)n; assert(depth==0u); calls[1]++; *count=0u; return RTOSTWIN_STATUS_BUSY;
}
static rtostwin_status_t watermark(void *c,uint32_t id,uint32_t gen,uint32_t *words) {
    (void)c; (void)words; assert(depth==0u && id==1u && gen==2u); calls[2]++; return RTOSTWIN_STATUS_BUSY;
}
int main(void) {
    rtostwin_health_source_t src=RTOSTWIN_HEALTH_SOURCE_INIT;
    rtostwin_health_config_t cfg=RTOSTWIN_HEALTH_CONFIG_INIT;
    rtostwin_clock_info_t clock={1000u,1u,0u};
    src.enumerate=enumerate; src.sample=sample; src.watermark_step=watermark; cfg.source=&src;
    cfg.sample_period_ms=100u; cfg.enumeration_period_ms=500u; cfg.watermark_period_ms=200u;
    rtostwin_health_reset(); assert(rtostwin_health_configure(&cfg)==RTOSTWIN_STATUS_OK);
    running=true;
    rtostwin_health_service(&clock,0u); rtostwin_health_service(&clock,0u); rtostwin_health_service(&clock,0u);
    assert(calls[0]==1u && calls[1]==1u && calls[2]==1u);
    rtostwin_health_service(&clock,0u); assert(calls[0]==1u && calls[1]==1u && calls[2]==1u);
    rtostwin_health_service(&clock,1u); assert(calls[2]==2u);
    rtostwin_health_service(&clock,100u); assert(calls[1]==2u);
    running=false; rtostwin_health_service(&clock,500u); assert(calls[0]==1u);
    return 0;
}

