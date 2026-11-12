#include "board.h"
#include <ti/devices/msp/msp.h>
#include <ti/driverlib/dl_gpio.h>
#include <ti/driverlib/dl_timerg.h>
#include <ti/driverlib/m0p/sysctl/dl_sysctl_mspm0g1x0x_g3x0x.h>
#include <rtostwin/cortex_m_clock.h>
#include <rtostwin/port.h>

bool board_init(void)
{
    const DL_Timer_ClockConfig clock = {DL_TIMER_CLOCK_BUSCLK,DL_TIMER_CLOCK_DIVIDE_8,0u};
    const DL_Timer_TimerConfig timer = {
        DL_TIMER_TIMER_MODE_PERIODIC_UP,UINT32_MAX,DL_TIMER_START,
        DL_TIMER_INTERM_INT_DISABLED,0u};
    /* Fresh-reset SYSOSC32 reference; no PLL, SysTick or vector takeover here. */
    DL_SYSCTL_setSYSOSCFreq(DL_SYSCTL_SYSOSC_FREQ_BASE);
    DL_GPIO_reset(GPIOA);
    DL_GPIO_enablePower(GPIOA);
    DL_Timer_reset(TIMG12);
    DL_Timer_enablePower(TIMG12);
    delay_cycles(16u);
    DL_GPIO_initDigitalOutput(IOMUX_PINCM1); /* LaunchPad PA0 LED */
    DL_GPIO_enableOutput(GPIOA,DL_GPIO_PIN_0);
    DL_Timer_setClockConfig(TIMG12,&clock);
    DL_Timer_initTimerMode(TIMG12,&timer);
    DL_Timer_enableClock(TIMG12);
    return rtostwin_timer_clock_init(1000u) == RTOSTWIN_STATUS_OK;
}
void board_toggle_led(void) { DL_GPIO_togglePins(GPIOA,DL_GPIO_PIN_0); }
void board_service_transport(void) { /* No physical transport selected yet. */ }
uint32_t board_timestamp_frequency(void) { return 4000000u; }
uint32_t rtostwin_application_counter32(void) { return DL_Timer_getTimerCount(TIMG12); }
uint64_t rtostwin_application_service_guard(void) { return rtostwin_example_milliseconds; }

rtostwin_status_t rtostwin_port_tx_start(const uint8_t *data,size_t length)
{
    (void)data; (void)length;
    /* A2 lifecycle/clock build only. A6 supplies the selected physical backend;
     * never acknowledge bytes while no transport owns them. */
    return RTOSTWIN_STATUS_UNSUPPORTED;
}
