#ifndef RTOSTWIN_FLIGHT_INTERNAL_H
#define RTOSTWIN_FLIGHT_INTERNAL_H
#include <rtostwin/flight.h>
/* Recorder lifecycle/state calls require the port lock. Export cursor/summary
 * calls require serialized core service; snapshots stay immutable throughout it.
 * Cursor updates and transfer-quiescence queries take their own short locks. */
void rtostwin_flight_reset(void);
bool rtostwin_flight_armed(void);
bool rtostwin_flight_recording(void);
void rtostwin_flight_recorded(void);
void rtostwin_flight_triggered(uint32_t reason, uint16_t post, uint32_t sequence, uint16_t pre);
bool rtostwin_flight_exportable(void);
void rtostwin_flight_failed(void);
uint16_t rtostwin_flight_cursor(void);
void rtostwin_flight_advance(uint16_t count);
bool rtostwin_flight_summary_pending(void);
void rtostwin_flight_summary(uint8_t out[20]);
void rtostwin_flight_summary_committed(void);
rtostwin_status_t rtostwin_recorder_trigger(uint32_t reason, uint16_t post);
#endif
