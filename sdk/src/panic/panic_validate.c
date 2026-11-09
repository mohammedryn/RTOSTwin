#include "panic_validate.h"
#include "panic_crc.h"
#include <stddef.h>
static uint32_t get32(const volatile uint8_t *p) {
    return (uint32_t)p[0] | (uint32_t)p[1]<<8 | (uint32_t)p[2]<<16 | (uint32_t)p[3]<<24;
}
static int zero(const volatile uint8_t *p, size_t n) {
    size_t i; for (i=0;i<n;i++) if (p[i]) return 0; return 1;
}
int rtostwin_panic_validate(const volatile uint8_t *p, const uint8_t id[20], uint32_t fingerprint) {
    uint32_t valid; unsigned i; int nonzero=0;
    if (!p || !id) return 0;
    for(i=0;i<20;i++) { nonzero |= id[i]; if(p[8+i]!=id[i]) return 0; }
    if (!nonzero || p[0]!='R' || p[1]!='T' || p[2]!='P' || p[3]!='C' ||
        p[4]!=1 || p[5]!=0 || p[6]!=0 || p[7]!=1 ||
        p[252]!='C' || p[253]!='O' || p[254]!='M' || p[255]!='T' ||
        !zero(p+36,4) || get32(p+236)!=fingerprint ||
        get32(p+248)!=rtostwin_panic_crc32(p+4,244)) return 0;
    valid=get32(p+52);
    if (!(valid & (1u<<7)) || (valid & ~UINT32_C(0x0001ffbf))) return 0;
    if (!(valid & (1u<<16))) {
        for(i=40;i<48;i++) if(p[i]!=255) return 0;
    } else {
        for(i=40;i<48 && p[i]==255;i++) { }
        if (i==48) return 0;
    }
    for(i=0;i<3;i++) if (!(valid & (1u<<(i+1))) && !zero(p+56+i*4,4)) return 0;
    if (!(valid & 1u) && !zero(p+68,32)) return 0;
    for(i=0;i<8;i++) if (!(valid & (1u<<(i+8))) && !zero(p+100+i*4,4)) return 0;
    if (!zero(p+132,104)) return 0;
    if (!(valid & (1u<<4)) && !zero(p+240,4)) return 0;
    if (!(valid & (1u<<5)) && !zero(p+244,4)) return 0;
    return 1;
}
