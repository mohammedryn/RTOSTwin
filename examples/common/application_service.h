#ifndef RTOSTWIN_EXAMPLE_APPLICATION_SERVICE_H
#define RTOSTWIN_EXAMPLE_APPLICATION_SERVICE_H
#include <rtostwin/types.h>

/* Called once per application iteration; no dedicated telemetry task. */
void rtostwin_example_observe(void);
extern volatile rtostwin_status_t rtostwin_example_record_status;
extern volatile rtostwin_poll_result_t rtostwin_example_poll_result;
#endif
