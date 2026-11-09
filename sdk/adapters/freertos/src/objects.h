#ifndef RTOSTWIN_FREERTOS_OBJECTS_H
#define RTOSTWIN_FREERTOS_OBJECTS_H
#include <rtostwin/config.h>
/* Internal token belongs exclusively to the trace field opted into by the app. */
void rtostwin_objects_reset(void);
void rtostwin_trace_reset(void);
rtostwin_status_t rtostwin_objects_version(uint32_t *out);
rtostwin_status_t rtostwin_objects_snapshot(void *context, uint8_t *out, uint16_t capacity, uint16_t *length, uint32_t *transaction);
rtostwin_status_t rtostwin_objects_create(uint8_t kind, uint32_t *token, uint32_t *id, uint32_t *generation);
rtostwin_status_t rtostwin_objects_lookup(uint32_t token, uint8_t kind, uint32_t *id, uint32_t *generation);
bool rtostwin_objects_consume_initial_give(uint32_t token);
rtostwin_status_t rtostwin_objects_remove(uint32_t token, uint8_t kind);
#endif
