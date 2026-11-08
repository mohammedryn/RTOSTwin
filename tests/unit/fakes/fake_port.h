#ifndef FAKE_PORT_H
#define FAKE_PORT_H
#include <rtostwin/port.h>
extern rtostwin_status_t fake_tx_result;
extern const uint8_t *fake_tx_data;
extern size_t fake_tx_size;
extern bool fake_tx_complete_inline;
extern uint32_t fake_lock_depth;
extern uint64_t fake_time_value;
extern uint32_t fake_time_reads;
void fake_port_reset(void);
#endif
