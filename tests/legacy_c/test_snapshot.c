/**
 * @file test_snapshot.c
 * @brief Unit tests for snapshot_capture() logic.
 *
 * Since FreeRTOS APIs don't exist on a PC, we mock every function
 * that snapshot.c calls. This lets us control exactly what data
 * "FreeRTOS" returns and verify our snapshot logic is correct.
 *
 * Run:
 *   gcc test_snapshot.c ../core/snapshot.c -I ../core -I mocks -o test_snapshot && ./test_snapshot
 */

#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include "mocks/FreeRTOS.h"
#include "mocks/task.h"

/*
 * Objective 1 audit anchor:
 * snapshot_capture() must continue using only fixed/static storage and must
 * not introduce malloc/pvPortMalloc into the telemetry hot path.
 */

static TaskStatus_t g_mock_tasks[3];
static uint32_t g_mock_heap_free = 40000U;
static uint32_t g_mock_heap_min_ever = 38000U;
volatile uint32_t s_idle_ticks;
volatile uint32_t s_period_ticks;
static uint32_t total_runtime = 30000u;
static UBaseType_t task_count = 3u;
static unsigned scheduler_depth;
static bool names_expire;

UBaseType_t uxTaskGetNumberOfTasks(void) { return task_count; }
TaskHandle_t xTaskGetIdleTaskHandle(void) { return (TaskHandle_t)(uintptr_t)3u; }
void vTaskSuspendAll(void) { scheduler_depth++; }
BaseType_t xTaskResumeAll(void) { assert(scheduler_depth); scheduler_depth--; return pdFALSE; }

TickType_t xTaskGetTickCount(void) { return 5000U; }
size_t xPortGetFreeHeapSize(void) { return g_mock_heap_free; }
size_t xPortGetMinimumEverFreeHeapSize(void) { return g_mock_heap_min_ever; }

UBaseType_t uxTaskGetSystemState(TaskStatus_t *buf, UBaseType_t max, uint32_t *total)
{
    (void)max;
    if (total) *total = total_runtime;
    buf[0] = g_mock_tasks[0];
    buf[1] = g_mock_tasks[1];
    buf[2] = g_mock_tasks[2];
    if (names_expire && !scheduler_depth) buf[0].pcTaskName = "DELETED";
    return 3U;
}

#include "snapshot.h"

#define PASS(name) printf("  [PASS] %s\n", name)

static void test_snapshot_timestamp(void)
{
    full_snapshot_t snap = {0};
    snapshot_capture(&snap);
    assert(snap.timestamp_ticks == 5000U);
    PASS("timestamp_is_correct");
}

static void test_snapshot_task_count(void)
{
    full_snapshot_t snap = {0};
    snapshot_capture(&snap);
    assert(snap.task_count == 3U);
    PASS("task_count_is_3");
}

static void test_snapshot_task_fields(void)
{
    full_snapshot_t snap = {0};
    snapshot_capture(&snap);

    assert(snap.tasks[0].state == (uint8_t)eRunning);
    assert(snap.tasks[0].priority == 3U);
    assert(strcmp(snap.tasks[0].name, "LED_Task") == 0);
    PASS("task_fields_copied_correctly");
}

static void test_snapshot_heap_fields(void)
{
    full_snapshot_t snap = {0};
    snapshot_capture(&snap);
    assert(snap.memory.heap_free_bytes == 40000U);
    assert(snap.memory.heap_min_ever_bytes == 38000U);
    PASS("heap_fields_correct");
}

static void test_snapshot_cpu_utilisation(void)
{
    snapshot_init();
    full_snapshot_t snap = {0};
    total_runtime = 1000u;
    g_mock_tasks[0].ulRunTimeCounter = 700u;
    g_mock_tasks[1].ulRunTimeCounter = 50u;
    g_mock_tasks[2].ulRunTimeCounter = 250u;
    snapshot_capture(&snap);
    total_runtime = 1400u;
    g_mock_tasks[0].ulRunTimeCounter = 1000u;
    g_mock_tasks[2].ulRunTimeCounter = 350u;
    snapshot_capture(&snap);
    assert(snap.memory.cpu_utilization_pct == 75u);
    total_runtime = 1800u;
    g_mock_tasks[0].ulRunTimeCounter = 1100u;
    g_mock_tasks[2].ulRunTimeCounter = 650u;
    snapshot_capture(&snap);
    assert(snap.memory.cpu_utilization_pct == 25u);
    PASS("runtime_intervals_75_and_25_percent");
}

static void test_null_pointer_safety(void)
{
    snapshot_capture(NULL);
    PASS("null_pointer_safe");
}

static void test_runtime_wrap_reset_and_idle_reuse(void)
{
    full_snapshot_t snap;
    snapshot_init();
    total_runtime = 0xffffff80u;
    g_mock_tasks[2].ulRunTimeCounter = 0xffffff00u;
    snapshot_capture(&snap);
    assert(!snapshot_is_valid());
    total_runtime = 0x180u; /* 512 elapsed; 128 idle across unsigned wrap. */
    g_mock_tasks[2].ulRunTimeCounter = 0xffffff80u;
    snapshot_capture(&snap);
    assert(snapshot_is_valid() && snap.memory.cpu_utilization_pct == 75u);
    snapshot_capture(&snap); /* No elapsed evidence. */
    assert(!snapshot_is_valid());
    total_runtime = 10u;
    g_mock_tasks[2].ulRunTimeCounter = 0u;
    snapshot_capture(&snap); /* Reset is not a huge valid interval. */
    assert(!snapshot_is_valid());
    total_runtime = 110u;
    g_mock_tasks[2].ulRunTimeCounter = 25u;
    snapshot_capture(&snap);
    assert(snapshot_is_valid() && snap.memory.cpu_utilization_pct == 75u);
    g_mock_tasks[2].xTaskNumber++;
    total_runtime += 100u;
    g_mock_tasks[2].ulRunTimeCounter += 25u;
    snapshot_capture(&snap);
    assert(!snapshot_is_valid());
    assert(snapshot_get_invalid_count() >= 4u);
}

static void test_capture_owns_names_and_rejects_capacity_overflow(void)
{
    full_snapshot_t snap;
    names_expire = true;
    snapshot_capture(&snap);
    assert(strcmp(snap.tasks[0].name, "LED_Task") == 0);
    assert(scheduler_depth == 0u);
    task_count = MAX_TASKS + 1u;
    snapshot_capture(&snap);
    assert(!snapshot_is_valid() && snap.task_count == 0u);
    assert(scheduler_depth == 0u);
    task_count = 3u;
    names_expire = false;
}

int main(void)
{
    printf("--- Snapshot Engine Unit Tests ---\n");

    g_mock_tasks[0].pcTaskName = "LED_Task";
    g_mock_tasks[0].eCurrentState = eRunning;
    g_mock_tasks[0].uxCurrentPriority = 3U;
    g_mock_tasks[0].usStackHighWaterMark = 180U;
    g_mock_tasks[0].ulRunTimeCounter = 12345U;

    g_mock_tasks[1].pcTaskName = "UART_Task";
    g_mock_tasks[1].eCurrentState = eBlocked;
    g_mock_tasks[1].uxCurrentPriority = 2U;
    g_mock_tasks[1].usStackHighWaterMark = 90U;
    g_mock_tasks[1].ulRunTimeCounter = 5000U;

    g_mock_tasks[2].pcTaskName = "Sensor_Task";
    g_mock_tasks[2].eCurrentState = eReady;
    g_mock_tasks[2].uxCurrentPriority = 1U;
    g_mock_tasks[2].usStackHighWaterMark = 120U;
    g_mock_tasks[2].ulRunTimeCounter = 8800U;
    g_mock_tasks[2].xHandle = xTaskGetIdleTaskHandle();
    g_mock_tasks[2].xTaskNumber = 3u;

    snapshot_init();
    test_snapshot_timestamp();
    test_snapshot_task_count();
    test_snapshot_task_fields();
    test_snapshot_heap_fields();
    test_snapshot_cpu_utilisation();
    test_runtime_wrap_reset_and_idle_reuse();
    test_capture_owns_names_and_rejects_capacity_overflow();
    test_null_pointer_safety();

    printf("\nAll snapshot tests PASSED\n");
    return 0;
}
