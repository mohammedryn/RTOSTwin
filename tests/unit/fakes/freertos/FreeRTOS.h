#ifndef MODERN_TEST_FREERTOS_H
#define MODERN_TEST_FREERTOS_H
#include <stdint.h>
typedef uint32_t UBaseType_t;
#ifndef configRUN_TIME_COUNTER_TYPE
#define configRUN_TIME_COUNTER_TYPE uint32_t
#endif
typedef uint16_t TickType_t;
typedef uint32_t StackType_t;
typedef struct { uint32_t words[16]; } StaticTask_t;
#define configSTACK_DEPTH_TYPE uint16_t
#ifndef configSUPPORT_STATIC_ALLOCATION
#define configSUPPORT_STATIC_ALLOCATION 1
#endif
#define configMINIMAL_STACK_SIZE 128u
#define configMAX_PRIORITIES 8
#define INCLUDE_vTaskDelay 1
#ifndef configUSE_TRACE_FACILITY
#define configUSE_TRACE_FACILITY 1
#endif
#ifndef configNUMBER_OF_CORES
#define configNUMBER_OF_CORES 1
#endif
#endif
