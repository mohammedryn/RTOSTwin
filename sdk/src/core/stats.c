#include "internal.h"

rtostwin_stats_t rtostwin_stats;

void rtostwin_stats_add(uint32_t *counter, uint32_t amount)
{
    *counter = amount > UINT32_MAX - *counter ? UINT32_MAX : *counter + amount;
}

void rtostwin_get_stats(rtostwin_stats_t *out)
{
    uint32_t saved;
    if (out == NULL) return;
    saved = rtostwin_port_lock();
    *out = rtostwin_stats;
    rtostwin_port_unlock(saved);
}
