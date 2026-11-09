#ifndef RTOSTWIN_FREERTOS_HEALTH_H
#define RTOSTWIN_FREERTOS_HEALTH_H
#include "FreeRTOS.h"
#include "task.h"
#include <rtostwin/health.h>
#ifdef __cplusplus
extern "C" {
#endif
typedef struct {
    uint16_t abi_version, struct_size;
    uint32_t counter_epoch, counter_hz, counter_width, max_skew_ticks;
    uint32_t idle_token;
    uint64_t (*read_total)(void *context);
    void *context;
} rtostwin_freertos_health_config_t;
#define RTOSTWIN_FREERTOS_HEALTH_CONFIG_INIT { 1u, (uint16_t)sizeof(rtostwin_freertos_health_config_t), 0u,0u,0u,0u,0u,NULL,NULL }
/* Call after adapter attach and before registering live tasks. The caller owns
 * the total counter and increments epoch on every reset or incompatible change. */
rtostwin_status_t rtostwin_freertos_health_init(const rtostwin_freertos_health_config_t *config);
/* token is the application's task trace-number token. Handle must be live for
 * registration. A non-NULL static stack range must remain allocated until all
 * health service is quiescent, even after task deletion. NULL makes it unknown. */
rtostwin_status_t rtostwin_freertos_health_register(TaskHandle_t handle, uint32_t token,
    const volatile uint32_t *stack_low, uint32_t words, uint32_t fill_pattern);
/* Call when the application resets or changes its runtime counter. The
 * monotonically increasing epoch must be changed as part of that reset. */
rtostwin_status_t rtostwin_freertos_health_counter_epoch(uint32_t epoch);
/* Supplies a stable provider to the generic health configuration. */
const rtostwin_health_source_t *rtostwin_freertos_health_source(void);
#ifdef __cplusplus
}
#endif
#endif
