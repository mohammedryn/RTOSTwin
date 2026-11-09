#include <rtostwin/health.h>
rtostwin_status_t rtostwin_health_configure(const rtostwin_health_config_t *config)
{
    return config ? RTOSTWIN_STATUS_UNSUPPORTED : RTOSTWIN_STATUS_INVALID;
}
