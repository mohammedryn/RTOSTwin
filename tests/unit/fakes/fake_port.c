#include "fake_port.h"
#include <assert.h>
#include <rtostwin/rtostwin.h>

rtostwin_status_t fake_tx_result;
const uint8_t *fake_tx_data;
size_t fake_tx_size;
bool fake_tx_complete_inline;
uint32_t fake_lock_depth;
uint64_t fake_time_value;
uint32_t fake_time_reads;

void fake_port_reset(void)
{
    fake_tx_result = RTOSTWIN_STATUS_OK;
    fake_tx_data = NULL;
    fake_tx_size = 0u;
    fake_tx_complete_inline = false;
    fake_lock_depth = 0u;
    fake_time_value = 0u;
    fake_time_reads = 0u;
}
uint64_t rtostwin_port_time_now(void) { fake_time_reads++; return fake_time_value; }
uint32_t rtostwin_port_lock(void) { return fake_lock_depth++; }
void rtostwin_port_unlock(uint32_t saved)
{
    assert(fake_lock_depth == saved + 1u);
    fake_lock_depth = saved;
}
rtostwin_status_t rtostwin_port_tx_start(const uint8_t *data, size_t length)
{
    assert(fake_lock_depth == 0u); /* Never call an application backend masked. */
    fake_tx_data = data;
    fake_tx_size = length;
    if (fake_tx_result == RTOSTWIN_STATUS_OK && fake_tx_complete_inline)
        rtostwin_tx_complete(true);
    return fake_tx_result;
}
