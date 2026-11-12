#include <rtostwin/port.h>

#ifndef RTOSTWIN_CMSIS_HEADER
#define RTOSTWIN_CMSIS_HEADER "cmsis_gcc.h"
#endif
#include RTOSTWIN_CMSIS_HEADER

uint32_t rtostwin_port_lock(void)
{
    uint32_t saved = __get_PRIMASK();
    __disable_irq();
    return saved;
}

void rtostwin_port_unlock(uint32_t saved_state)
{
    __set_PRIMASK(saved_state);
}
