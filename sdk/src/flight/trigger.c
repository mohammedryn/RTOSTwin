#include "flight.h"
rtostwin_status_t rtostwin_trigger(uint32_t reason, uint16_t post_records)
{ return rtostwin_recorder_trigger(reason, post_records); }
