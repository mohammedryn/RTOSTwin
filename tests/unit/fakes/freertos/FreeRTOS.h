#ifndef MODERN_TEST_FREERTOS_H
#define MODERN_TEST_FREERTOS_H
#include <stdint.h>
typedef uint32_t UBaseType_t;
#ifndef configUSE_TRACE_FACILITY
#define configUSE_TRACE_FACILITY 1
#endif
#ifndef configNUMBER_OF_CORES
#define configNUMBER_OF_CORES 1
#endif
#endif
