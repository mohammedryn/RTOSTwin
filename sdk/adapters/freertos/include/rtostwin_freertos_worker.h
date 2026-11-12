#ifndef RTOSTWIN_FREERTOS_WORKER_H
#define RTOSTWIN_FREERTOS_WORKER_H
#include <rtostwin/types.h>
#include "FreeRTOS.h"
#include "task.h"
#ifdef __cplusplus
extern "C" {
#endif
#define RTOSTWIN_WORKER_ABI_VERSION 1u
typedef struct {
    uint16_t abi_version, struct_size;
    StaticTask_t *task_buffer;
    StackType_t *stack_buffer;
    uint32_t stack_depth, period_ticks;
    UBaseType_t priority;
    uint16_t poll_budget;
} rtostwin_worker_config_t;
#define RTOSTWIN_WORKER_CONFIG_INIT { RTOSTWIN_WORKER_ABI_VERSION, (uint16_t)sizeof(rtostwin_worker_config_t), NULL, NULL, 0, 0, 0, 0 }
rtostwin_status_t rtostwin_freertos_worker_start(const rtostwin_worker_config_t *config);
#ifdef __cplusplus
}
#endif
#endif
