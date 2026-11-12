#include <assert.h>
#include <string.h>
#include "protocol/v2.h"

static size_t copied;
void *rtostwin_test_memmove(void *out, const void *in, size_t length)
{
    copied += length;
    return memmove(out,in,length);
}

int main(void)
{
    uint8_t expected[128], arena[192], payload[64];
    size_t length, offset, i;
    for(i=0u;i<sizeof(payload);i++) payload[i]=(uint8_t)(i*17u);
    for(length=1u;length<=sizeof(payload);length++) {
        uint16_t bytes=rtostwin_v2_frame(expected,sizeof(expected),3u,1u,2u,3u,payload,length);
        assert(bytes==length+26u);
        /* Exact in-place payload and overlap in both directions. */
        for(offset=16u;offset<=32u;offset+=8u) {
            memset(arena,0xcc,sizeof(arena));
            memcpy(arena+1u+offset,payload,length);
            copied=0u;
            assert(rtostwin_v2_frame(arena+1u,128u,3u,1u,2u,3u,
                                    arena+1u+offset,length)==bytes);
            assert(memcmp(arena+1u,expected,bytes)==0);
            assert(arena[0]==0xcc && arena[129]==0xcc);
            assert(copied==(offset==24u ? 0u : length));
        }
    }
    return 0;
}
