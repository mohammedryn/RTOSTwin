#ifndef RTOSTWIN_CONFIG_H
#define RTOSTWIN_CONFIG_H

#include <rtostwin/types.h>
#if defined(RTOSTWIN_USE_BUILD_CONFIG) && RTOSTWIN_USE_BUILD_CONFIG
#include <rtostwin/build_config.h>
#endif

#define RTOSTWIN_ABI_VERSION 1u
#define RTOSTWIN_CATEGORY_APPLICATION UINT32_C(1)
#define RTOSTWIN_CATEGORY_SCHEDULER UINT32_C(2)
#define RTOSTWIN_CATEGORY_ISR UINT32_C(4)
#define RTOSTWIN_CATEGORY_SYNCHRONIZATION UINT32_C(8)
#define RTOSTWIN_CATEGORY_HEALTH UINT32_C(16)
#ifndef RTOSTWIN_RECORD_CAPACITY
#define RTOSTWIN_RECORD_CAPACITY 16u
#endif
#ifndef RTOSTWIN_FRAME_BYTES
#define RTOSTWIN_FRAME_BYTES 128u
#endif
#ifndef RTOSTWIN_COMPILED_CATEGORIES
#define RTOSTWIN_COMPILED_CATEGORIES RTOSTWIN_CATEGORY_APPLICATION
#endif

#ifndef RTOSTWIN_OBJECT_CAPACITY
#define RTOSTWIN_OBJECT_CAPACITY 32u
#endif
#if RTOSTWIN_OBJECT_CAPACITY < 1 || RTOSTWIN_OBJECT_CAPACITY > 32
#error "object capacity must be between 1 and 32"
#endif

#if RTOSTWIN_RECORD_CAPACITY < 1 || RTOSTWIN_RECORD_CAPACITY > 65535
#error "record capacity must fit a nonzero uint16_t"
#endif
#if RTOSTWIN_FRAME_BYTES < 54 || RTOSTWIN_FRAME_BYTES > 65535
#error "frame capacity must hold at least one v2 event and fit uint16_t"
#endif

/* Versioned compile-time compatibility token, not a cryptographic identity.
 * The build manifest additionally records the full normalized config digest. */
#define RTOSTWIN_CONFIG_FINGERPRINT ((UINT32_C(0x52540101) ^ \
    (RTOSTWIN_RECORD_CAPACITY * UINT32_C(0x9e3779b1)) ^ \
    (RTOSTWIN_FRAME_BYTES * UINT32_C(0x85ebca6b)) ^ RTOSTWIN_COMPILED_CATEGORIES ^ \
    ((RTOSTWIN_OBJECT_CAPACITY ^ 32u) * UINT32_C(0xc2b2ae35))) & UINT32_C(0xffffffff))
#if defined(RTOSTWIN_EXPECTED_CONFIG_FINGERPRINT) && RTOSTWIN_EXPECTED_CONFIG_FINGERPRINT != RTOSTWIN_CONFIG_FINGERPRINT
#error "Generated configuration fingerprint conflicts with the SDK build"
#endif
#define RTOSTWIN_CONFIG_INIT { RTOSTWIN_ABI_VERSION, \
    (uint16_t)sizeof(rtostwin_config_t), RTOSTWIN_CONFIG_FINGERPRINT, \
    RTOSTWIN_COMPILED_CATEGORIES }

#endif
