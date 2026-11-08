#ifndef RTOSTWIN_TYPES_H
#define RTOSTWIN_TYPES_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef enum {
    RTOSTWIN_STATUS_OK = 0,
    RTOSTWIN_STATUS_INVALID,
    RTOSTWIN_STATUS_NOT_READY,
    RTOSTWIN_STATUS_BUSY,
    RTOSTWIN_STATUS_FULL,
    RTOSTWIN_STATUS_UNSUPPORTED,
    RTOSTWIN_STATUS_CONFIG_MISMATCH
} rtostwin_status_t;
typedef char rtostwin_status_requires_32_bit_enum[(sizeof(rtostwin_status_t) == 4u) ? 1 : -1];

typedef struct {
    uint16_t abi_version;
    uint16_t struct_size;
    uint32_t config_fingerprint;
    uint32_t enabled_categories;
} rtostwin_config_t;

typedef struct {
    uint16_t records_processed;
    uint16_t bytes_submitted;
    rtostwin_status_t status;
} rtostwin_poll_result_t;

/* Saturating counts since the last successful init, never rates or byte sizes.
 * records_sent counts successful backend completions, not host acknowledgments. */
typedef struct {
    uint32_t records_written;
    uint32_t recorder_dropped;
    uint32_t history_overwritten;
    uint32_t records_sent;
    uint32_t transport_busy;
    uint32_t transport_failed_frames;
    uint32_t transport_failed_records;
    uint32_t clock_discontinuities;
} rtostwin_stats_t;

#ifdef __cplusplus
}
#endif
#endif
