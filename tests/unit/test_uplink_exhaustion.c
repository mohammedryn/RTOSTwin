#include <assert.h>
#include <rtostwin/rtostwin.h>
#include <rtostwin/port.h>
#include <rtostwin/uplink.h>

static uint32_t depth, calls, completions;
static rtostwin_uplink_config_t binding;
uint32_t rtostwin_port_lock(void) { return depth++; }
void rtostwin_port_unlock(uint32_t saved) { assert(depth == saved + 1u); depth = saved; }
void rtostwin_tx_complete(bool success)
{
    assert(depth == 0u && success);
    assert(rtostwin_uplink_configure(&binding) == RTOSTWIN_STATUS_BUSY);
    completions++;
}
static rtostwin_status_t submit(void *context, const uint8_t *data, uint16_t size, uint32_t token)
{
    assert(depth == 0u && context == &calls && data != NULL && size == 1u);
    assert(token == ++calls);
    assert(rtostwin_uplink_complete(token, true) == RTOSTWIN_STATUS_UNSUPPORTED);
    return token == 1u ? 0xdeadbeefu : RTOSTWIN_STATUS_OK;
}
int main(void)
{
    const uint8_t byte = 0xaau;
    rtostwin_uplink_config_t original = RTOSTWIN_UPLINK_CONFIG_INIT;
    original.submit = submit; original.context = &calls; binding = original;
    assert(rtostwin_uplink_complete(0u, false) == RTOSTWIN_STATUS_INVALID);
    assert(rtostwin_uplink_configure(&original) == RTOSTWIN_STATUS_OK);
    original.submit = NULL; original.context = NULL; original.completion_mode = 0u;
    assert(rtostwin_uplink_tx_start(&byte, 1u) == RTOSTWIN_STATUS_INVALID);
    assert(completions == 0u);
    assert(rtostwin_uplink_tx_start(&byte, 1u) == RTOSTWIN_STATUS_OK);
    assert(completions == 1u);
    assert(rtostwin_uplink_tx_start(&byte, 1u) == RTOSTWIN_STATUS_FULL);
    assert(rtostwin_uplink_configure(&binding) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_uplink_tx_start(&byte, 1u) == RTOSTWIN_STATUS_FULL);
    assert(calls == 2u && completions == 1u && depth == 0u);
    return 0;
}
