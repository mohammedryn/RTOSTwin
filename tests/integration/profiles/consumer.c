/* Synthetic compile/link fixture. It is never executed on a board. */
#include <rtostwin/rtostwin.h>
#include <rtostwin/port.h>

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
int main(void)
{
#if PROFILE_CASE == 1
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
