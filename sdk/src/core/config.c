#include "internal.h"

rtostwin_status_t rtostwin_config_validate(const rtostwin_config_t *config)
{
    if (config == NULL) return RTOSTWIN_STATUS_INVALID;
    /* Check the fixed ABI prefix before reading the rest of the structure. */
    if (config->abi_version != RTOSTWIN_ABI_VERSION ||
        config->struct_size != sizeof(*config)) return RTOSTWIN_STATUS_CONFIG_MISMATCH;
    if (config->config_fingerprint != RTOSTWIN_CONFIG_FINGERPRINT)
        return RTOSTWIN_STATUS_CONFIG_MISMATCH;
    if ((config->enabled_categories & ~RTOSTWIN_COMPILED_CATEGORIES) != 0u)
        return RTOSTWIN_STATUS_UNSUPPORTED;
    return RTOSTWIN_STATUS_OK;
}
