#include "board.h"
#include "application_service.h"
#include "FreeRTOS.h"
#include "task.h"
#include <rtostwin/rtostwin.h>
#include <rtostwin/port.h>
#include <rtostwin_freertos.h>

volatile uint64_t rtostwin_example_milliseconds;
volatile uint32_t rtostwin_example_error;
static StaticTask_t s_application_tcb, s_idle_tcb;
static StackType_t s_application_stack[256], s_idle_stack[configMINIMAL_STACK_SIZE];

void vAssertCalled(const char *file,int line)
{
    (void)file;
    rtostwin_example_error = (uint32_t)line;
    (void)rtostwin_port_lock();
    for (;;) { }
}
void vApplicationIdleHook(void) { /* No sleep: reference clock contract is active. */ }
void vApplicationTickHook(void) { rtostwin_example_milliseconds++; }
void vApplicationStackOverflowHook(TaskHandle_t task,char *name)
{
    (void)task; (void)name;
    vAssertCalled(__FILE__,__LINE__);
}
void vApplicationGetIdleTaskMemory(StaticTask_t **tcb,StackType_t **stack,configSTACK_DEPTH_TYPE *depth)
{
    *tcb = &s_idle_tcb;
    *stack = s_idle_stack;
    *depth = configMINIMAL_STACK_SIZE;
}
/* Newlib startup hook; the upstream startup walks the actual constructor arrays. */
void _init(void) { }

static void application_task(void *context)
{
    uint16_t ticks = 0u;
    (void)context;
    for (;;) {
        configASSERT(rtostwin_port_time_now() != RTOSTWIN_TIME_UNKNOWN);
        board_service_transport();
        rtostwin_example_observe();
        if (++ticks == 500u) { board_toggle_led(); ticks = 0u; }
        vTaskDelay(1u);
    }
}

int main(void)
{
    const rtostwin_config_t config = RTOSTWIN_CONFIG_INIT;
    configASSERT(board_init());
    configASSERT(rtostwin_init(&config) == RTOSTWIN_STATUS_OK);
    configASSERT(rtostwin_clock_discontinuity(board_timestamp_frequency(),RTOSTWIN_CLOCK_REASON_FREQUENCY) == RTOSTWIN_STATUS_OK);
    configASSERT(rtostwin_freertos_attach() == RTOSTWIN_STATUS_OK);
    configASSERT(rtostwin_start() == RTOSTWIN_STATUS_OK);
    configASSERT(xTaskCreateStatic(application_task,"application",256u,NULL,1u,
        s_application_stack,&s_application_tcb) != NULL);
    vTaskStartScheduler();
    vAssertCalled(__FILE__,__LINE__);
    return 1;
}
