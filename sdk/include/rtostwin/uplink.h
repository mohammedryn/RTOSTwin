#ifndef RTOSTWIN_UPLINK_H
#define RTOSTWIN_UPLINK_H
#include <rtostwin/types.h>
#ifdef __cplusplus
extern "C" {
#endif

#define RTOSTWIN_UPLINK_ABI_VERSION 1u
#define RTOSTWIN_UPLINK_COPY 1u
#define RTOSTWIN_UPLINK_DEFERRED 2u

/* Called outside the SDK interrupt mask. Must return promptly without waiting.
 * OK accepts the complete immutable span. Any other result accepts nothing and
 * must retain no pointer. The nonzero token identifies this submission attempt. */
typedef rtostwin_status_t (*rtostwin_uplink_submit_t)(void *context,
    const uint8_t *data, uint16_t length, uint32_t token);

typedef struct {
    uint16_t abi_version;
    uint16_t struct_size;
    uint32_t completion_mode;
    rtostwin_uplink_submit_t submit;
    void *context;
} rtostwin_uplink_config_t;

#define RTOSTWIN_UPLINK_CONFIG_INIT { RTOSTWIN_UPLINK_ABI_VERSION, \
    sizeof(rtostwin_uplink_config_t), RTOSTWIN_UPLINK_COPY, NULL, NULL }

/* Task/main-loop configuration, before service. Copies configuration scalars;
 * context and the callback must outlive all accepted transfers. BUSY while owned.
 * COPY requires an independent complete copy before submit returns OK. DEFERRED
 * retains the original bytes until complete(token, ...) confirms no more reads. */
rtostwin_status_t rtostwin_uplink_configure(const rtostwin_uplink_config_t *config);
/* Bind this to the application port's tx_start; do not call alongside another
 * transport owner. Submission tokens never reset on reconfigure or SDK init. */
rtostwin_status_t rtostwin_uplink_tx_start(const uint8_t *data, size_t length);
/* Ordinary IRQ/task completion, never NMI/fault. A failed/cancelled transfer may
 * complete only after the application has stopped every reader/DMA operation.
 * Completion reports local acceptance/failure, not gateway or host delivery. */
rtostwin_status_t rtostwin_uplink_complete(uint32_t token, bool success);

#ifdef __cplusplus
}
#endif
#endif
