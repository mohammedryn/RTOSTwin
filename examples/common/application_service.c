#include "application_service.h"
#include <rtostwin/rtostwin.h>

volatile rtostwin_status_t rtostwin_example_record_status;
volatile rtostwin_poll_result_t rtostwin_example_poll_result;
static uint32_t s_iteration;
static uint16_t s_service_ticks;

void rtostwin_example_observe(void)
{
    /* Application event: iteration number and nominal service spacing in ticks.
     * FULL/BUSY/UNSUPPORTED are visible diagnostics, not reasons to halt work. */
    rtostwin_example_record_status = rtostwin_record(0x8000u, s_iteration++, 2u);
    if (++s_service_ticks == 2u) {
        s_service_ticks = 0u;
        rtostwin_example_poll_result = rtostwin_poll(4u);
    }
}
