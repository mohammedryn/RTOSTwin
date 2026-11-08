#ifndef TEST_DWT_DEVICE_H
#define TEST_DWT_DEVICE_H
#include <stdint.h>
typedef struct { volatile uint32_t CTRL, CYCCNT; } test_dwt_t;
typedef struct { volatile uint32_t DEMCR; } test_debug_t;
extern test_dwt_t mock_dwt;
extern test_debug_t mock_debug;
#define DWT (&mock_dwt)
#define CoreDebug (&mock_debug)
#define DWT_CTRL_NOCYCCNT_Msk (1u<<25)
#define DWT_CTRL_CYCCNTENA_Msk 1u
#define CoreDebug_DEMCR_TRCENA_Msk (1u<<24)
#endif
