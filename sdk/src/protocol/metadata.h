#ifndef RTOSTWIN_METADATA_H
#define RTOSTWIN_METADATA_H
#include <rtostwin/types.h>
void rtostwin_protocol_replay(void); /* Flight-only: no queued spans, service serialized. */

uint32_t rtostwin_protocol_generation(void);
void rtostwin_protocol_reset(void); /* Lifecycle lock held, opens a local session. */
/* Single serialized task consumer; at most one frame built per call. Records
 * enter immutable READY storage before ring consumption. No backend is called.
 * Zero budget performs no work. Outputs count queued records/bytes, not sends. */
rtostwin_status_t rtostwin_protocol_prepare(uint16_t max_records, uint16_t *records, uint16_t *bytes);
#endif
