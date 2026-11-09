#include <assert.h>
#include <stdint.h>
#include <string.h>
#include "panic_crc.h"

int main(void)
{
    static const uint8_t check[] = "123456789";
    uint8_t zeros[244] = {0};
    assert(rtostwin_panic_crc32(check, 9) == UINT32_C(0xcbf43926));
    assert(rtostwin_panic_crc32(check, 0) == 0);
    assert(rtostwin_panic_crc32(zeros, sizeof zeros) == UINT32_C(0xe29d6c10));
    return 0;
}
