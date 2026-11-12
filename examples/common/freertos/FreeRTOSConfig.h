#ifndef RTOSTWIN_REFERENCE_FREERTOS_CONFIG_H
#define RTOSTWIN_REFERENCE_FREERTOS_CONFIG_H
#include <stdint.h>
#ifndef RTOSTWIN_EXAMPLE_CPU_HZ
#error "Reference board must declare its CPU clock"
#endif
#ifndef RTOSTWIN_EXAMPLE_PRIO_BITS
#error "Reference board must declare implemented priority bits"
#endif
#define configUSE_PREEMPTION 1
#define configCPU_CLOCK_HZ RTOSTWIN_EXAMPLE_CPU_HZ
#define configTICK_RATE_HZ 1000u
#define configMAX_PRIORITIES 5u
#define configMINIMAL_STACK_SIZE 128u
#define configMAX_TASK_NAME_LEN 16u
#define configUSE_16_BIT_TICKS 0
#define configUSE_IDLE_HOOK 1
#define configUSE_TICK_HOOK 1
#define configUSE_TICKLESS_IDLE 0
#define configUSE_TIMERS 0
#define configUSE_TRACE_FACILITY 1
#define configSUPPORT_STATIC_ALLOCATION 1
#define configSUPPORT_DYNAMIC_ALLOCATION 0
#define configENABLE_MPU 0
#define configCHECK_FOR_STACK_OVERFLOW 2
#define configUSE_MUTEXES 1
#define configUSE_RECURSIVE_MUTEXES 1
#define configUSE_COUNTING_SEMAPHORES 1
#define configPRIO_BITS RTOSTWIN_EXAMPLE_PRIO_BITS
#define configKERNEL_INTERRUPT_PRIORITY (((1u<<configPRIO_BITS)-1u)<<(8u-configPRIO_BITS))
#define configMAX_SYSCALL_INTERRUPT_PRIORITY (1u<<(8u-configPRIO_BITS))
#define INCLUDE_vTaskDelay 1
#define INCLUDE_vTaskDelete 1
#define INCLUDE_xTaskGetIdleTaskHandle 1
void vAssertCalled(const char *file,int line);
#define configASSERT(condition) do { if (!(condition)) vAssertCalled(__FILE__,__LINE__); } while(0)
#define vPortSVCHandler SVC_Handler
#define xPortPendSVHandler PendSV_Handler
#define xPortSysTickHandler SysTick_Handler
#endif
