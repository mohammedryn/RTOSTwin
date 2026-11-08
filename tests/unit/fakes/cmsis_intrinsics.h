#ifndef TEST_CMSIS_INTRINSICS_H
#define TEST_CMSIS_INTRINSICS_H
#include <stdint.h>
extern uint32_t mock_primask;
static inline uint32_t __get_PRIMASK(void) { return mock_primask; }
static inline void __disable_irq(void) { mock_primask = 1u; }
static inline void __set_PRIMASK(uint32_t value) { mock_primask = value; }
#endif
