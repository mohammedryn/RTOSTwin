#include <rtostwin/cortex_m_clock.h>
#include <rtostwin/port.h>

#if !defined(RTOSTWIN_DWT_AVAILABLE) || RTOSTWIN_DWT_AVAILABLE != 1
#error "DWT clock requires an explicitly reviewed cycle-counter capability"
#endif
#ifndef RTOSTWIN_DEVICE_HEADER
#error "Define RTOSTWIN_DEVICE_HEADER to the application's CMSIS device header"
#else
#include RTOSTWIN_DEVICE_HEADER
#endif

static rtostwin_clock32_t s_dwt;

rtostwin_status_t rtostwin_dwt_clock_init(uint64_t max_guard_gap)
{
    uint32_t saved;
    rtostwin_status_t result;
    if (max_guard_gap == 0u) return RTOSTWIN_STATUS_INVALID;
    saved = rtostwin_port_lock();
    /* DWT registers are not reliably readable until trace access is enabled. */
    CoreDebug->DEMCR |= CoreDebug_DEMCR_TRCENA_Msk;
    if ((DWT->CTRL & DWT_CTRL_NOCYCCNT_Msk) != 0u) {
        rtostwin_port_unlock(saved);
        return RTOSTWIN_STATUS_UNSUPPORTED;
    }
    /* Explicit opt-in initialization; preserve an application's existing count.
     * Any device-specific debug unlock belongs to the reviewed board binding. */
    DWT->CTRL |= DWT_CTRL_CYCCNTENA_Msk;
    result = (DWT->CTRL & DWT_CTRL_CYCCNTENA_Msk) == 0u ?
        RTOSTWIN_STATUS_UNSUPPORTED : rtostwin_clock32_reset(&s_dwt, max_guard_gap);
    rtostwin_port_unlock(saved);
    return result;
}

uint64_t rtostwin_port_time_now(void)
{
    uint64_t value = RTOSTWIN_TIME_UNKNOWN;
    uint32_t saved = rtostwin_port_lock();
    uint64_t guard = rtostwin_application_service_guard();
    uint32_t raw = DWT->CYCCNT;
    (void)rtostwin_clock32_sample(&s_dwt, raw, guard, &value);
    rtostwin_port_unlock(saved);
    return value;
}
