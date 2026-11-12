#ifndef RTOSTWIN_FLIGHT_H
#define RTOSTWIN_FLIGHT_H
#include <rtostwin/types.h>
#ifdef __cplusplus
extern "C" {
#endif
#define RTOSTWIN_FLIGHT_ARMED 1u
#define RTOSTWIN_FLIGHT_POST_TRIGGER 2u
#define RTOSTWIN_FLIGHT_FROZEN 3u
#define RTOSTWIN_FLIGHT_EXPORTING 4u
typedef struct {
    uint32_t state, reason, trigger_sequence;
    uint16_t retained_records, pre_records, post_target, post_captured, exported_records;
} rtostwin_flight_info_t;
/* Task/main-loop trigger. post_records must be smaller than ring capacity.
 * One reserved event0x4001 is additional to the post quota. Unknown clock or a
 * stopped recorder rejects without trimming history. Repeated trigger is BUSY. */
rtostwin_status_t rtostwin_trigger(uint32_t reason, uint16_t post_records);
/* Rearm only after the full window has been encoded and every queued/accepted
 * span has resolved. Never discards a READY frame or cancels a DMA reader. */
rtostwin_status_t rtostwin_rearm(void);
/* exported_records counts committed-to-frame records, not host delivery.
 * The retained snapshot stays intact until explicit rearm or successful init. */
rtostwin_status_t rtostwin_get_flight_info(rtostwin_flight_info_t *out);
#ifdef __cplusplus
}
#endif
#endif
