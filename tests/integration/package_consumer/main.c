#include <rtostwin/rtostwin.h>
#include <rtostwin/port.h>
#if defined(CONSUMER_EXPECTED_CAPACITY) && RTOSTWIN_RECORD_CAPACITY != CONSUMER_EXPECTED_CAPACITY
#error "Source and archive consumers must use the same compiled capacity"
#endif

uint64_t rtostwin_port_time_now(void) { return 1u; }
uint32_t rtostwin_port_lock(void) { return 0u; }
void rtostwin_port_unlock(uint32_t saved) { (void)saved; }
rtostwin_status_t rtostwin_port_tx_start(const uint8_t *data,size_t size)
{ (void)data; (void)size; return RTOSTWIN_STATUS_UNSUPPORTED; }

int main(void)
{
    const rtostwin_config_t config = RTOSTWIN_CONFIG_INIT;
    if (rtostwin_init(&config) != RTOSTWIN_STATUS_OK) return 1;
    if (rtostwin_start() != RTOSTWIN_STATUS_OK) return 2;
    return rtostwin_stop() == RTOSTWIN_STATUS_OK ? 0 : 3;
}
