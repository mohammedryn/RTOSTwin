/** Low-rate FreeRTOS health capture; never called from recording hooks. */
#include "snapshot.h"
#include "FreeRTOS.h"
#include "task.h"
#include <string.h>

#if configUSE_TRACE_FACILITY != 1 || configGENERATE_RUN_TIME_STATS != 1 || INCLUDE_xTaskGetIdleTaskHandle != 1
#error "v1 health needs trace facility, runtime stats and the idle-task handle API"
#endif
#if defined(configNUMBER_OF_CORES) && configNUMBER_OF_CORES != 1
#error "v1 health accounting supports a single core"
#endif
typedef char runtime_counter_must_be_32_bits[(sizeof(((TaskStatus_t *)0)->ulRunTimeCounter) == sizeof(uint32_t)) ? 1 : -1];

static TaskStatus_t s_task_status_buf[MAX_TASKS];
static uint16_t s_snap_seq;
static uint32_t s_previous_total, s_previous_idle, s_previous_generation;
static TaskHandle_t s_previous_idle_handle;
static bool s_have_baseline, s_valid;
static uint32_t s_invalid_count;

void snapshot_init(void)
{
    s_snap_seq = 0u;
    s_previous_total = s_previous_idle = s_previous_generation = 0u;
    s_previous_idle_handle = NULL;
    s_have_baseline = s_valid = false;
    s_invalid_count = 0u;
}

bool snapshot_is_valid(void) { return s_valid; }
uint32_t snapshot_get_invalid_count(void) { return s_invalid_count; }

void snapshot_capture(full_snapshot_t *out)
{
    configRUN_TIME_COUNTER_TYPE total = 0u;
    uint32_t idle_runtime = 0u, idle_generation = 0u;
    bool idle_found = false;
    TaskHandle_t idle_handle;
    UBaseType_t count;
    s_valid = false;
    if (out == NULL) return;
    memset(out, 0, sizeof(*out));
    out->sequence_num = s_snap_seq++;
    out->timestamp_ticks = xTaskGetTickCount();

    /* TaskStatus names borrow TCB memory. Keep scheduling suspended until copied;
     * uxTaskGetSystemState internally nests this suspension, not the IRQ mask. */
    vTaskSuspendAll();
    count = uxTaskGetNumberOfTasks();
    if (count == 0u || count > MAX_TASKS) {
        (void)xTaskResumeAll();
        s_have_baseline = false;
        if (s_invalid_count != UINT32_MAX) s_invalid_count++;
        return;
    }
    count = uxTaskGetSystemState(s_task_status_buf, MAX_TASKS, &total);
    idle_handle = xTaskGetIdleTaskHandle();
    if (count > 0u && count <= MAX_TASKS) {
        out->task_count = (uint8_t)count;
        for (uint8_t i = 0u; i < out->task_count; i++) {
            const TaskStatus_t *src = &s_task_status_buf[i];
            task_snapshot_t *dst = &out->tasks[i];
            if (src->pcTaskName != NULL) {
                for (uint8_t j = 0u; j < TASK_NAME_MAX_LEN - 1u && src->pcTaskName[j]; j++)
                    dst->name[j] = src->pcTaskName[j];
            }
            dst->state = (uint8_t)src->eCurrentState;
            dst->priority = (uint8_t)src->uxCurrentPriority;
            dst->stack_hwm_words = (uint16_t)src->usStackHighWaterMark;
            dst->runtime_ticks = src->ulRunTimeCounter;
            dst->identity = (uintptr_t)src->xHandle;
            dst->generation = (uint32_t)src->xTaskNumber;
            if (src->xHandle == idle_handle) {
                idle_found = true;
                idle_runtime = src->ulRunTimeCounter;
                idle_generation = (uint32_t)src->xTaskNumber;
            }
        }
    }
    (void)xTaskResumeAll();
    out->memory.heap_free_bytes = (uint32_t)xPortGetFreeHeapSize();
    out->memory.heap_min_ever_bytes = (uint32_t)xPortGetMinimumEverFreeHeapSize();

    if (idle_found && s_have_baseline && idle_handle == s_previous_idle_handle &&
        idle_generation == s_previous_generation) {
        uint32_t elapsed = total - s_previous_total;
        uint32_t idle = idle_runtime - s_previous_idle;
        /* Unsigned subtraction covers a wrap. Larger-than-half-range intervals
         * are ambiguous resets/stalls, not precise elapsed-time observations. */
        if (elapsed > 0u && elapsed <= UINT32_MAX / 2u && idle <= elapsed) {
            out->memory.cpu_utilization_pct = (uint8_t)(100u - (uint32_t)(((uint64_t)idle * 100u) / elapsed));
            s_valid = true;
        }
    }
    s_previous_total = total;
    s_previous_idle = idle_runtime;
    s_previous_idle_handle = idle_handle;
    s_previous_generation = idle_generation;
    s_have_baseline = idle_found;
    if (!s_valid && s_invalid_count != UINT32_MAX) s_invalid_count++;
}
