#include <rtostwin/cortex_m_clock.h>
#include <rtostwin/port.h>

static rtostwin_clock32_t s_timer;

rtostwin_status_t rtostwin_timer_clock_init(uint64_t max_guard_gap)
{
    uint32_t saved = rtostwin_port_lock();
    rtostwin_status_t result = rtostwin_clock32_reset(&s_timer, max_guard_gap);
    rtostwin_port_unlock(saved);
    return result;
}

uint64_t rtostwin_port_time_now(void)
{
    uint64_t value = RTOSTWIN_TIME_UNKNOWN;
    uint32_t saved = rtostwin_port_lock();
    uint64_t guard = rtostwin_application_service_guard();
    uint32_t raw = rtostwin_application_counter32();
    (void)rtostwin_clock32_sample(&s_timer, raw, guard, &value);
    rtostwin_port_unlock(saved);
    return value;
}
