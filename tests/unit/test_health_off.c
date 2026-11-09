#include <assert.h>
#include <rtostwin/health.h>
int main(void) {
    rtostwin_health_config_t config=RTOSTWIN_HEALTH_CONFIG_INIT;
    assert(rtostwin_health_configure(&config)==RTOSTWIN_STATUS_UNSUPPORTED);
    assert(rtostwin_health_configure(NULL)==RTOSTWIN_STATUS_INVALID);
    assert(rtostwin_health_context_generation()==0u);
    return 0;
}
