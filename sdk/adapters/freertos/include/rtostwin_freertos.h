#ifndef RTOSTWIN_FREERTOS_H
#define RTOSTWIN_FREERTOS_H
#include <rtostwin/types.h>
#ifdef __cplusplus
extern "C" {
#endif

/* Validate the reviewed kernel configuration after SDK init. Application hooks
 * remain application-owned. Recording hooks are supplied by the event adapter. */
rtostwin_status_t rtostwin_freertos_attach(void);

#ifdef __cplusplus
}
#endif
#endif
