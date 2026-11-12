#ifndef RTOSTWIN_HEALTH_STACK_H
#define RTOSTWIN_HEALTH_STACK_H
#include <stdbool.h>
#include <stdint.h>
typedef struct {
    const volatile uint32_t *words;
    uint32_t count, pattern, generation, offset;
    bool active;
} rtostwin_health_stack_scan_t;
/* The application keeps the entire static range allocated through quiescence
 * and changes generation before reuse. Dynamic storage is unsupported. */
bool rtostwin_health_stack_begin(rtostwin_health_stack_scan_t *scan,
                                 const volatile uint32_t *words, uint32_t count,
                                 uint32_t pattern, uint32_t generation);
/* At most 64 words per call. The caller must serialize generation changes
 * against this call and recheck it afterward before accepting any result.
 * A true result carries an observed fill prefix, not an atomic measurement. */
bool rtostwin_health_stack_step(rtostwin_health_stack_scan_t *scan,
                                uint32_t generation, uint32_t budget,
                                uint32_t *value, uint32_t *words_read);
#endif
