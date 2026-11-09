#include <rtostwin/flight.h>
rtostwin_status_t rtostwin_trigger(uint32_t reason, uint16_t post_records)
{ (void)reason; (void)post_records; return RTOSTWIN_STATUS_UNSUPPORTED; }
rtostwin_status_t rtostwin_rearm(void) { return RTOSTWIN_STATUS_UNSUPPORTED; }
rtostwin_status_t rtostwin_get_flight_info(rtostwin_flight_info_t *out)
{ return out ? RTOSTWIN_STATUS_UNSUPPORTED : RTOSTWIN_STATUS_INVALID; }
