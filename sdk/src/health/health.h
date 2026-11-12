#ifndef RTOSTWIN_HEALTH_INTERNAL_H
#define RTOSTWIN_HEALTH_INTERNAL_H
#include <rtostwin/clock.h>
void rtostwin_health_reset(void);
bool rtostwin_health_available(void);
void rtostwin_health_service(const rtostwin_clock_info_t *clock, uint64_t now);
/* Frozen candidate remains unchanged until consumed or invalidated. */
bool rtostwin_health_pending(uint32_t epoch, const uint8_t **body, uint16_t *length, uint32_t *transaction);
void rtostwin_health_consumed(void);
void rtostwin_health_invalidate(void);
/* Nonzero generation changes whenever unencoded health evidence is invalidated. */
uint32_t rtostwin_health_context_generation(void);
#endif
