/* Synthetic compile/link fixture. It is never executed on a board. */
#include <rtostwin/rtostwin.h>
#include <rtostwin/port.h>
#if PROFILE_CASE == 4 || PROFILE_CASE == 3
#include <rtostwin/events.h>
#endif
#if PROFILE_CASE == 4
#include "objects.h"
#endif

#if PROFILE_CASE != 3
uint32_t rtostwin_port_lock(void)
{
    uint32_t saved;
    __asm volatile("mrs %0, primask\n\tcpsid i" : "=r"(saved) :: "memory");
    return saved;
}
void rtostwin_port_unlock(uint32_t saved)
{
    __asm volatile("msr primask, %0" :: "r"(saved) : "memory");
}
uint64_t rtostwin_port_time_now(void) { return 42u; }
rtostwin_status_t rtostwin_port_tx_start(const uint8_t *data,size_t size)
{
    (void)data; (void)size;
    rtostwin_tx_complete(true);
    return RTOSTWIN_STATUS_OK;
}
#endif
int main(void)
{
#if PROFILE_CASE == 1
    RTOSTWIN_EVENT(undefined_id,undefined_arg0(),undefined_arg1());
#elif PROFILE_CASE == 4
    const rtostwin_config_t config=RTOSTWIN_CONFIG_INIT;
    uint32_t token,id,generation;
    (void)rtostwin_init(&config);
    rtostwin_objects_reset();
    (void)rtostwin_objects_create(1u,&token,&id,&generation);
    (void)rtostwin_set_object_map_provider(rtostwin_objects_snapshot,0);
    (void)rtostwin_clock_discontinuity(1000000u,1u);
    (void)rtostwin_start();
    RTOSTWIN_EVENT(0x8001u,1u,2u);
    (void)rtostwin_poll(4u);
#elif PROFILE_CASE == 3
    const rtostwin_config_t config=RTOSTWIN_CONFIG_INIT;
    (void)rtostwin_init(&config);
    rtostwin_stats_t stats; rtostwin_clock_info_t info; rtostwin_clock32_t clock; uint64_t time;
    (void)rtostwin_record(0x8001u,1u,2u); (void)rtostwin_record_isr(0x8001u,1u,2u);
    (void)rtostwin_start(); (void)rtostwin_stop(); (void)rtostwin_poll(4u);
    (void)rtostwin_set_session_id(1u); (void)rtostwin_set_build_identity(0,0);
    (void)rtostwin_isr_enter(1u); (void)rtostwin_isr_exit(1u);
    (void)rtostwin_set_object_map_provider(0,0);
    (void)rtostwin_clock_discontinuity(1u,1u); (void)rtostwin_get_clock_info(&info);
    (void)rtostwin_clock32_reset(&clock,10u); (void)rtostwin_clock32_sample(&clock,1u,1u,&time);
    rtostwin_get_stats(&stats); rtostwin_tx_complete(true);
    RTOSTWIN_EVENT(undefined_id,undefined_arg0(),undefined_arg1());
#elif PROFILE_CASE == 2
    const rtostwin_config_t config=RTOSTWIN_CONFIG_INIT;
    (void)rtostwin_init(&config);
    (void)rtostwin_clock_discontinuity(1000000u,1u);
    (void)rtostwin_start();
    RTOSTWIN_EVENT(0x8001u,1u,2u);
    (void)rtostwin_poll(4u);
#endif
    for(;;) __asm volatile("nop");
}
