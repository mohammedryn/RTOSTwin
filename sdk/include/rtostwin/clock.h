#ifndef RTOSTWIN_CLOCK_H
#define RTOSTWIN_CLOCK_H
#include <rtostwin/types.h>
#ifdef __cplusplus
extern "C" {
#endif

#define RTOSTWIN_TIME_UNKNOWN UINT64_MAX
#define RTOSTWIN_CLOCK_REASON_FREQUENCY 1u
#define RTOSTWIN_CLOCK_REASON_SLEEP 2u
#define RTOSTWIN_CLOCK_REASON_SERVICE_MISSED 3u
#define RTOSTWIN_CLOCK_REASON_RECORDING_PAUSE 4u

typedef struct {
    uint32_t frequency_hz, epoch, reason;
} rtostwin_clock_info_t;

typedef struct {
    uint64_t value, last_guard, max_guard_gap;
    uint32_t last_raw;
    bool initialized, valid;
} rtostwin_clock32_t;

/* Caller serializes state and supplies an independent monotonic guard.
 * max_guard_gap includes guard resolution/read jitter and must be strictly
 * shorter than one physical counter wrap. Invalidity latches until reset. */
rtostwin_status_t rtostwin_clock32_reset(rtostwin_clock32_t *clock, uint64_t max_guard_gap);
rtostwin_status_t rtostwin_clock32_sample(rtostwin_clock32_t *clock, uint32_t raw,
                                       uint64_t guard, uint64_t *out);
rtostwin_status_t rtostwin_clock_discontinuity(uint32_t frequency_hz, uint32_t reason);
rtostwin_status_t rtostwin_get_clock_info(rtostwin_clock_info_t *out);

#ifdef __cplusplus
}
#endif
#endif
