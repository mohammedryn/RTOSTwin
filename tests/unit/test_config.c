#include <assert.h>
#include "internal.h"
int main(void)
{
    rtostwin_config_t config = RTOSTWIN_CONFIG_INIT;
    rtostwin_config_t bad = config;
    assert(rtostwin_config_validate(NULL) == RTOSTWIN_STATUS_INVALID);
    assert(rtostwin_config_validate(&config) == RTOSTWIN_STATUS_OK);
    bad.abi_version++;
    assert(rtostwin_config_validate(&bad) == RTOSTWIN_STATUS_CONFIG_MISMATCH);
    bad = config; bad.struct_size--;
    assert(rtostwin_config_validate(&bad) == RTOSTWIN_STATUS_CONFIG_MISMATCH);
    bad = config; bad.config_fingerprint ^= 1u;
    assert(rtostwin_config_validate(&bad) == RTOSTWIN_STATUS_CONFIG_MISMATCH);
    bad = config; bad.enabled_categories = ~RTOSTWIN_COMPILED_CATEGORIES;
    assert(rtostwin_config_validate(&bad) == RTOSTWIN_STATUS_UNSUPPORTED);
    return 0;
}
