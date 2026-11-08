/* Execute the real telemetry task with deterministic snapshot/driver boundaries. */
#include <assert.h>
#include <setjmp.h>
#include <stdbool.h>
#include <stdint.h>
#include <string.h>
#include "FreeRTOS.h"
#include "task.h"
#include "rtostwin.h"
#include "snapshot.h"
#include "profiler.h"
#include "transport.h"

static jmp_buf done;
static TaskFunction_t task_entry;
static unsigned cycle, attempts, accepted;
static uint16_t accepted_sequences[2];
static uint16_t read16(const uint8_t *p) { return (uint16_t)(p[0] | (uint16_t)p[1] << 8); }
void snapshot_init(void) {}
bool snapshot_is_valid(void) { return true; }
void snapshot_capture(full_snapshot_t *out)
{
    memset(out, 0, sizeof(*out));
    out->sequence_num = (uint16_t)(100u + cycle); /* Capture IDs are not wire IDs. */
    out->timestamp_ticks = cycle;
    out->memory.heap_free_bytes = cycle < 3u ? 100u : 90u;
}
void profiler_init(void) {}
uint32_t profiler_start(void) { return 0; }
uint32_t profiler_stop(uint32_t start) { (void)start; return 0; }
void profiler_record(profiler_stats_t *stats, uint32_t value) { (void)stats; (void)value; }
void profiler_report(const profiler_stats_t *stats, const char *name) { (void)stats; (void)name; }
void stm32_uart_init(void) {}
int stm32_uart_send_dma(const uint8_t *data, uint16_t length)
{
    (void)length;
    attempts++;
    if (attempts == 1u) return -1;
    assert(accepted < 2u);
    accepted_sequences[accepted++] = read16(data + 4);
    if (data[3] == 2u) assert(read16(data + 12) == read16(data + 4));
    transport_tx_complete(true);
    return 0;
}
BaseType_t xTaskCreate(TaskFunction_t entry, const char *const name, uint16_t stack,
                      void *argument, UBaseType_t priority, TaskHandle_t *handle)
{
    (void)name; (void)stack; (void)argument; (void)priority;
    task_entry = entry;
    *handle = (TaskHandle_t)(uintptr_t)1u;
    return pdTRUE;
}
void vTaskDelete(TaskHandle_t handle) { (void)handle; }
void vTaskDelay(TickType_t ticks)
{
    (void)ticks;
    if (++cycle == 4u) longjmp(done, 1);
}
int main(void)
{
    assert(rtostwin_init() == RTOSTWIN_STATUS_OK);
    assert(rtostwin_start() == RTOSTWIN_STATUS_OK);
    if (setjmp(done) == 0) task_entry(NULL);
    assert(attempts == 3u && accepted == 2u);
    assert(accepted_sequences[0] == 0u && accepted_sequences[1] == 1u);
    assert(rtostwin_stop() == RTOSTWIN_STATUS_OK);
    return 0;
}
