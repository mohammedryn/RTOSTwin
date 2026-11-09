#include <assert.h>
#include <rtostwin/flight.h>
int main(void)
{
    rtostwin_flight_info_t info;
    assert(rtostwin_trigger(1u, 0u) == RTOSTWIN_STATUS_UNSUPPORTED);
    assert(rtostwin_rearm() == RTOSTWIN_STATUS_UNSUPPORTED);
    assert(rtostwin_get_flight_info(&info) == RTOSTWIN_STATUS_UNSUPPORTED);
    assert(rtostwin_get_flight_info(NULL) == RTOSTWIN_STATUS_INVALID);
    return 0;
}
