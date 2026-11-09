#include "internal.h"
#include "transfer.h"
#include "protocol/metadata.h"
#include <string.h>

static bool s_initialized, s_running;
static uint32_t s_categories;

bool rtostwin_core_running(void) { return s_running; }
bool rtostwin_core_initialized(void) { return s_initialized; }
uint32_t rtostwin_core_categories(void) { return s_categories; }

rtostwin_status_t rtostwin_init(const rtostwin_config_t *config)
{
    rtostwin_status_t result = rtostwin_config_validate(config);
    uint32_t saved;
    if (result != RTOSTWIN_STATUS_OK) return result;
    saved = rtostwin_port_lock();
    if (s_running || rtostwin_transfer_owned()) {
        rtostwin_port_unlock(saved);
        return RTOSTWIN_STATUS_BUSY;
    }
    rtostwin_transfer_reset();
    rtostwin_clock_reset();
    rtostwin_recorder_reset();
    rtostwin_protocol_reset();
    memset(&rtostwin_stats, 0, sizeof(rtostwin_stats));
    s_categories = config->enabled_categories;
    s_initialized = true;
    rtostwin_port_unlock(saved);
    return RTOSTWIN_STATUS_OK;
}

rtostwin_status_t rtostwin_start(void)
{
    uint32_t saved = rtostwin_port_lock();
    rtostwin_status_t result = RTOSTWIN_STATUS_NOT_READY;
    if (s_initialized) {
        s_running = true;
        result = RTOSTWIN_STATUS_OK;
    }
    rtostwin_port_unlock(saved);
    return result;
}

rtostwin_status_t rtostwin_stop(void)
{
    uint32_t saved = rtostwin_port_lock();
    rtostwin_status_t result = RTOSTWIN_STATUS_NOT_READY;
    if (s_initialized) {
        s_running = false;
        result = rtostwin_transfer_owned() ? RTOSTWIN_STATUS_BUSY : RTOSTWIN_STATUS_OK;
    }
    rtostwin_port_unlock(saved);
    return result;
}
