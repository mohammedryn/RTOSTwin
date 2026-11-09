#include <rtostwin/rtostwin.h>
#include <rtostwin/port.h>
#include <rtostwin/uplink.h>

/* Override only in the exhaustion fixture. Never recycle a completion token. */
#ifndef RTOSTWIN_UPLINK_TRANSFER_ID_MAX
#define RTOSTWIN_UPLINK_TRANSFER_ID_MAX UINT32_MAX
#endif

typedef enum { IDLE, SUBMITTING, IN_FLIGHT, COMPLETING } uplink_state_t;
static struct {
    rtostwin_uplink_submit_t submit;
    void *context;
    uint32_t mode, token;
    uplink_state_t state;
    bool pending, success;
} s_uplink;

rtostwin_status_t rtostwin_uplink_configure(const rtostwin_uplink_config_t *config)
{
    uint32_t saved;
    if (config == NULL) return RTOSTWIN_STATUS_INVALID;
    if (config->abi_version != RTOSTWIN_UPLINK_ABI_VERSION ||
        config->struct_size < sizeof(*config)) return RTOSTWIN_STATUS_CONFIG_MISMATCH;
    if (config->submit == NULL || (config->completion_mode != RTOSTWIN_UPLINK_COPY &&
        config->completion_mode != RTOSTWIN_UPLINK_DEFERRED)) return RTOSTWIN_STATUS_INVALID;
    saved = rtostwin_port_lock();
    if (s_uplink.state != IDLE) {
        rtostwin_port_unlock(saved);
        return RTOSTWIN_STATUS_BUSY;
    }
    s_uplink.submit = config->submit;
    s_uplink.context = config->context;
    s_uplink.mode = config->completion_mode;
    rtostwin_port_unlock(saved);
    return RTOSTWIN_STATUS_OK;
}

static void finish(bool success)
{
    uint32_t saved;
    /* Keep COMPLETING published until the core has released the old span. */
    rtostwin_tx_complete(success);
    saved = rtostwin_port_lock();
    s_uplink.state = IDLE;
    rtostwin_port_unlock(saved);
}

rtostwin_status_t rtostwin_uplink_tx_start(const uint8_t *data, size_t length)
{
    rtostwin_uplink_submit_t submit;
    void *context;
    uint32_t saved, token;
    rtostwin_status_t result;
    bool completed, success;
    if (data == NULL || length == 0u || length > RTOSTWIN_FRAME_BYTES || length > UINT16_MAX)
        return RTOSTWIN_STATUS_INVALID;
    saved = rtostwin_port_lock();
    if (s_uplink.state != IDLE) {
        rtostwin_port_unlock(saved);
        return RTOSTWIN_STATUS_BUSY;
    }
    if (s_uplink.submit == NULL) {
        rtostwin_port_unlock(saved);
        return RTOSTWIN_STATUS_NOT_READY;
    }
    if (s_uplink.token >= RTOSTWIN_UPLINK_TRANSFER_ID_MAX) {
        rtostwin_port_unlock(saved);
        return RTOSTWIN_STATUS_FULL;
    }
    token = ++s_uplink.token;
    submit = s_uplink.submit;
    context = s_uplink.context;
    s_uplink.pending = false;
    s_uplink.state = SUBMITTING;
    rtostwin_port_unlock(saved);

    result = submit(context, data, (uint16_t)length, token);

    saved = rtostwin_port_lock();
    if (result > RTOSTWIN_STATUS_CONFIG_MISMATCH) result = RTOSTWIN_STATUS_INVALID;
    if (result != RTOSTWIN_STATUS_OK) {
        if (s_uplink.pending) result = RTOSTWIN_STATUS_INVALID;
        s_uplink.state = IDLE;
        rtostwin_port_unlock(saved);
        return result;
    }
    completed = s_uplink.mode == RTOSTWIN_UPLINK_COPY || s_uplink.pending;
    success = s_uplink.mode == RTOSTWIN_UPLINK_COPY || s_uplink.success;
    s_uplink.state = completed ? COMPLETING : IN_FLIGHT;
    rtostwin_port_unlock(saved);
    if (completed) finish(success);
    return RTOSTWIN_STATUS_OK;
}

rtostwin_status_t rtostwin_uplink_complete(uint32_t token, bool success)
{
    uint32_t saved;
    if (token == 0u) return RTOSTWIN_STATUS_INVALID;
    saved = rtostwin_port_lock();
    if (s_uplink.state == IDLE) {
        rtostwin_port_unlock(saved);
        return RTOSTWIN_STATUS_NOT_READY;
    }
    if (token != s_uplink.token || s_uplink.state == COMPLETING || s_uplink.pending) {
        rtostwin_port_unlock(saved);
        return RTOSTWIN_STATUS_INVALID;
    }
    if (s_uplink.mode == RTOSTWIN_UPLINK_COPY) {
        rtostwin_port_unlock(saved);
        return RTOSTWIN_STATUS_UNSUPPORTED;
    }
    if (s_uplink.state == SUBMITTING) {
        s_uplink.pending = true;
        s_uplink.success = success;
        rtostwin_port_unlock(saved);
        return RTOSTWIN_STATUS_OK;
    }
    s_uplink.state = COMPLETING;
    rtostwin_port_unlock(saved);
    finish(success);
    return RTOSTWIN_STATUS_OK;
}
