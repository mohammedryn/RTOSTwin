#ifndef RTOSTWIN_CORTEX_M_CLOCK_H
#define RTOSTWIN_CORTEX_M_CLOCK_H
#include <rtostwin/clock.h>
#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    uint32_t frequency_hz;
    uint32_t resolution_ticks;
    uint64_t max_guard_gap;
    bool runs_in_sleep;
    bool uses_dwt;
} rtostwin_clock_capabilities_t;

/* Select exactly one time_now implementation. Init/reset is task-only with
 * recording stopped. The application owns the hardware and declares capability. */
rtostwin_status_t rtostwin_timer_clock_init(uint64_t max_guard_gap);
rtostwin_status_t rtostwin_dwt_clock_init(uint64_t max_guard_gap);
/* Required application bindings, sampled with the port lock held. */
uint32_t rtostwin_application_counter32(void);
uint64_t rtostwin_application_service_guard(void);

#ifdef __cplusplus
}
#endif
#endif
