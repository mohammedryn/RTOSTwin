#ifndef RTOSTWIN_HEALTH_H
#define RTOSTWIN_HEALTH_H
#include <rtostwin/types.h>
#ifdef __cplusplus
extern "C" {
#endif
#define RTOSTWIN_HEALTH_ABI_VERSION 1u
#define RTOSTWIN_HEALTH_HEAP_VALID UINT32_C(1)
#define RTOSTWIN_HEALTH_COUNTER_VALID UINT32_C(2)
#define RTOSTWIN_HEALTH_TASK_RUNTIME_VALID UINT32_C(1)
typedef struct { uint32_t id, generation; } rtostwin_health_identity_t;
typedef struct { uint32_t id, generation, flags; uint64_t runtime; } rtostwin_health_task_runtime_t;
typedef struct {
    uint32_t flags, heap_free, heap_min;
    uint32_t counter_epoch, counter_hz, counter_width, max_skew_ticks;
    uint32_t idle_id, idle_generation;
    uint64_t total, idle;
} rtostwin_health_sample_t;
/* Callbacks run from poll, never inside SDK masks. A snapshot and every task
 * counter in it must be coherent, with monotonically increasing counter epoch
 * on reset. counter_hz bounds advancement per second; max_skew_ticks includes
 * all clock/snapshot skew. Context and callbacks outlive the SDK session. */
typedef struct {
    uint16_t abi_version, struct_size;
    void *context;
    rtostwin_status_t (*sample)(void *, rtostwin_health_sample_t *,
        rtostwin_health_task_runtime_t *, uint16_t capacity, uint16_t *count);
    rtostwin_status_t (*enumerate)(void *, rtostwin_health_identity_t *,
        uint16_t capacity, uint16_t *count);
    /* One bounded step. BUSY means incomplete; OK yields observed words.
     * Multi-step providers must discard partial work when the health context
     * generation changes, checking both before and after each step. */
    rtostwin_status_t (*watermark_step)(void *, uint32_t id, uint32_t generation,
                                        uint32_t *words);
} rtostwin_health_source_t;
typedef struct {
    uint16_t abi_version, struct_size;
    uint32_t sample_period_ms, enumeration_period_ms, watermark_period_ms;
    const rtostwin_health_source_t *source;
} rtostwin_health_config_t;
#define RTOSTWIN_HEALTH_CONFIG_INIT { RTOSTWIN_HEALTH_ABI_VERSION, (uint16_t)sizeof(rtostwin_health_config_t), 1000u, 10000u, 0u, NULL }
#define RTOSTWIN_HEALTH_SOURCE_INIT { RTOSTWIN_HEALTH_ABI_VERSION, (uint16_t)sizeof(rtostwin_health_source_t), NULL, NULL, NULL, NULL }
/* Configure after init, before start. Zero periods disable that work. */
rtostwin_status_t rtostwin_health_configure(const rtostwin_health_config_t *config);
/* Nonzero for a live health context; zero means unavailable/exhausted. */
uint32_t rtostwin_health_context_generation(void);
#ifdef __cplusplus
}
#endif
#endif
