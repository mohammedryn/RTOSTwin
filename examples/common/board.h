#ifndef RTOSTWIN_EXAMPLE_BOARD_H
#define RTOSTWIN_EXAMPLE_BOARD_H
#include <stdbool.h>
#include <stdint.h>
bool board_init(void);
void board_toggle_led(void);
void board_service_transport(void);
uint32_t board_timestamp_frequency(void);
extern volatile uint64_t rtostwin_example_milliseconds;
extern volatile uint32_t rtostwin_example_error;
#endif
