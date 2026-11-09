#ifndef RTOSTWIN_HEALTH_RUNTIME_H
#define RTOSTWIN_HEALTH_RUNTIME_H
#include <stdbool.h>
#include <stdint.h>
/* max_advance is an independently justified upper bound strictly below the
 * counter modulus. It must include sampling skew; epoch and lifetime checks
 * belong to the caller. False always clears the output. */
bool rtostwin_health_delta(unsigned width, uint64_t before, uint64_t after,
                           uint64_t max_advance, uint32_t *out);
typedef struct {
    uint64_t timestamp;
    uint32_t clock_epoch, clock_hz, counter_epoch, counter_hz, width;
    uint32_t idle_id, idle_generation;
    uint64_t total, idle;
} rtostwin_health_counter_sample_t;
/* counter_hz is a provider-guaranteed maximum advancement rate. skew is a
 * provider-guaranteed allowance in counter ticks for sampling uncertainty. */
bool rtostwin_health_interval(const rtostwin_health_counter_sample_t *before,
                              const rtostwin_health_counter_sample_t *after,
                              uint32_t skew, uint32_t *elapsed, uint32_t *idle);
#endif
