#include "internal.h"
#include "transfer.h"
#include "protocol/metadata.h"
#include <string.h>
#if (RTOSTWIN_COMPILED_CATEGORIES & 16u) != 0u
#include "health/health.h"
#endif

static bool s_initialized, s_running, s_service_active, s_started;
static uint32_t s_categories;

bool rtostwin_core_running(void) { return s_running; }
bool rtostwin_core_initialized(void) { return s_initialized; }
uint32_t rtostwin_core_categories(void) { return s_categories; }

rtostwin_status_t rtostwin_core_service_enter(void)
{
    uint32_t saved=rtostwin_port_lock();
    rtostwin_status_t result;
    if(!s_initialized) result=RTOSTWIN_STATUS_NOT_READY;
    else if(s_service_active) result=RTOSTWIN_STATUS_BUSY;
    else { s_service_active=true; result=RTOSTWIN_STATUS_OK; }
    rtostwin_port_unlock(saved); return result;
}

void rtostwin_core_service_leave(void)
{
    uint32_t saved=rtostwin_port_lock();
    s_service_active=false;
    rtostwin_port_unlock(saved);
}

rtostwin_status_t rtostwin_init(const rtostwin_config_t *config)
{
    rtostwin_status_t result = rtostwin_config_validate(config);
    uint32_t saved;
    if (result != RTOSTWIN_STATUS_OK) return result;
    saved = rtostwin_port_lock();
    if (s_running || s_service_active || rtostwin_transfer_owned()) {
        rtostwin_port_unlock(saved);
        return RTOSTWIN_STATUS_BUSY;
    }
    rtostwin_transfer_reset();
    rtostwin_clock_reset();
    rtostwin_recorder_reset();
    rtostwin_protocol_reset();
#if (RTOSTWIN_COMPILED_CATEGORIES & 16u) != 0u
    rtostwin_health_reset();
#endif
    memset(&rtostwin_stats, 0, sizeof(rtostwin_stats));
    s_categories = config->enabled_categories;
    s_started = false;
    s_initialized = true;
    rtostwin_port_unlock(saved);
    return RTOSTWIN_STATUS_OK;
}

rtostwin_status_t rtostwin_start(void)
{
    uint32_t saved = rtostwin_port_lock();
    rtostwin_status_t result = RTOSTWIN_STATUS_NOT_READY;
    if (s_initialized && (!s_service_active || s_running)) {
        result = RTOSTWIN_STATUS_OK;
        if (!s_running && s_started && rtostwin_clock_frequency() != 0u)
            result = rtostwin_clock_discontinuity(rtostwin_clock_frequency(), RTOSTWIN_CLOCK_REASON_RECORDING_PAUSE);
        if (result == RTOSTWIN_STATUS_OK) { s_running = true; s_started = true; }
    }
    else if(s_initialized) result=RTOSTWIN_STATUS_BUSY;
    rtostwin_port_unlock(saved);
    return result;
}

rtostwin_status_t rtostwin_stop(void)
{
    uint32_t saved = rtostwin_port_lock();
    rtostwin_status_t result = RTOSTWIN_STATUS_NOT_READY;
    if (s_initialized) {
        if (s_running) {
            rtostwin_recorder_pause();
#if (RTOSTWIN_COMPILED_CATEGORIES & 16u) != 0u
            rtostwin_health_invalidate();
#endif
        }
        s_running = false;
        result = (s_service_active || rtostwin_transfer_owned()) ? RTOSTWIN_STATUS_BUSY : RTOSTWIN_STATUS_OK;
    }
    rtostwin_port_unlock(saved);
    return result;
}
