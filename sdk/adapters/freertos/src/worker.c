#include <rtostwin_freertos_worker.h>
#include <rtostwin/rtostwin.h>
#include <rtostwin/port.h>
#include <stdint.h>
#include <stddef.h>
#if configSUPPORT_STATIC_ALLOCATION == 1 && INCLUDE_vTaskDelay != 1
#error "Static worker requires INCLUDE_vTaskDelay=1"
#endif
#if defined(configNUMBER_OF_CORES) && configNUMBER_OF_CORES != 1
#error "Static worker requires a single-core kernel"
#endif
#if configSUPPORT_STATIC_ALLOCATION == 1
static struct { TickType_t period; uint16_t budget; unsigned active; } rtostwin_worker_storage;
static void worker_task(void *unused)
{
    (void)unused;
    for (;;) { (void)rtostwin_poll(rtostwin_worker_storage.budget); vTaskDelay(rtostwin_worker_storage.period); }
}
#endif
rtostwin_status_t rtostwin_freertos_worker_start(const rtostwin_worker_config_t *config)
{
    if (!config) return RTOSTWIN_STATUS_INVALID;
    if (config->abi_version != RTOSTWIN_WORKER_ABI_VERSION || config->struct_size != sizeof(*config)) return RTOSTWIN_STATUS_CONFIG_MISMATCH;
#if configSUPPORT_STATIC_ALLOCATION != 1
    return RTOSTWIN_STATUS_UNSUPPORTED;
#else
    uintptr_t t, s, end;
    uint32_t saved;
    TaskHandle_t task;
    struct stack_alignment { char c; StackType_t value; };
    struct tcb_alignment { char c; StaticTask_t value; };
    if (!config->task_buffer || !config->stack_buffer || !config->stack_depth ||
        config->stack_depth < configMINIMAL_STACK_SIZE || !config->period_ticks || !config->poll_budget ||
        config->priority >= configMAX_PRIORITIES ||
        (uint32_t)(configSTACK_DEPTH_TYPE)config->stack_depth != config->stack_depth ||
        (uint32_t)(TickType_t)config->period_ticks != config->period_ticks) return RTOSTWIN_STATUS_INVALID;
    t=(uintptr_t)config->task_buffer; s=(uintptr_t)config->stack_buffer;
    if (t % offsetof(struct tcb_alignment,value) || s % offsetof(struct stack_alignment,value) ||
        config->stack_depth > (UINTPTR_MAX-s)/sizeof(StackType_t) || t > UINTPTR_MAX-sizeof(StaticTask_t)) return RTOSTWIN_STATUS_INVALID;
    end=s+(uintptr_t)config->stack_depth*sizeof(StackType_t);
    if (s < t+sizeof(StaticTask_t) && t < end) return RTOSTWIN_STATUS_INVALID;
    saved=rtostwin_port_lock();
    if (rtostwin_worker_storage.active) { rtostwin_port_unlock(saved); return RTOSTWIN_STATUS_BUSY; }
    rtostwin_worker_storage.active=1; rtostwin_worker_storage.period=(TickType_t)config->period_ticks; rtostwin_worker_storage.budget=config->poll_budget;
    rtostwin_port_unlock(saved);
    task=xTaskCreateStatic(worker_task,"rtostwin",(configSTACK_DEPTH_TYPE)config->stack_depth,NULL,config->priority,config->stack_buffer,config->task_buffer);
    if (!task) { saved=rtostwin_port_lock(); rtostwin_worker_storage.active=0; rtostwin_port_unlock(saved); return RTOSTWIN_STATUS_NOT_READY; }
    return RTOSTWIN_STATUS_OK;
#endif
}
