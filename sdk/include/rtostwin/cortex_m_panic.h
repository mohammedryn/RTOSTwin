#ifndef RTOSTWIN_CORTEX_M_PANIC_H
#define RTOSTWIN_CORTEX_M_PANIC_H
#include <rtostwin/types.h>
/* For the application dispatcher on its emergency stack. Original register
 * scalars are supplied by the optional panic_entry.S shim. No vector installed. */
rtostwin_status_t rtostwin_panic_cortex_m_capture(uint32_t msp, uint32_t psp, uint32_t exc_return, uint32_t reason);
#endif
