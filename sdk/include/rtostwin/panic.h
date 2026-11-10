#ifndef RTOSTWIN_PANIC_H
#define RTOSTWIN_PANIC_H
#include <rtostwin/types.h>
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
/* The entire input and configured RAM range must be accessible in fault
 * context. Exception-entry assembly must switch to an emergency stack and
 * provide the original MSP, PSP and EXC_RETURN. No reentry or NMI concurrency. */
#define RTOSTWIN_PANIC_CORE_M0 1u
#define RTOSTWIN_PANIC_CORE_M4 2u
#define RTOSTWIN_PANIC_CORE_OTHER 3u
typedef struct {
    uint8_t firmware_id[20];
    uintptr_t stack_low, stack_high; /* inclusive, exclusive */
    uint32_t core;
    uint32_t fault_register_mask;   /* bits 0..7, core/board supported */
    uint32_t extended_frame_supported;
} rtostwin_panic_config_t;
typedef struct {
    uintptr_t msp, psp;
    uint32_t exc_return, reason;
    uint32_t session_id, clock_epoch;
    uint64_t timestamp;
    uint32_t timestamp_known;
    uint32_t fault_registers[8], fault_valid_mask;
    uint32_t control, primask, special_valid_mask; /* bit 0 CONTROL, 1 PRIMASK */
    uint32_t lazy_frame; /* nonzero means stacked registers unavailable */
} rtostwin_fault_input_t;
typedef struct { uint8_t bytes[256]; } rtostwin_panic_t;
typedef struct {
    uint64_t timestamp;
    uint32_t sequence;
    uint16_t id, flags;
    uint32_t arg0, arg1, epoch, record_schema;
} rtostwin_panic_history_record_t;
rtostwin_status_t rtostwin_panic_configure(const rtostwin_panic_config_t *config);
rtostwin_status_t rtostwin_panic_capture(const rtostwin_fault_input_t *input);
rtostwin_status_t rtostwin_panic_read(rtostwin_panic_t *out);
void rtostwin_panic_clear(void);
/* Rearm after normal SDK init and after reading evidence from a previous boot. */
rtostwin_status_t rtostwin_panic_history_rearm(void);
rtostwin_status_t rtostwin_panic_history_read(rtostwin_panic_history_record_t *out, uint32_t capacity, uint32_t *count);
#ifdef __cplusplus
}
#endif
#endif
