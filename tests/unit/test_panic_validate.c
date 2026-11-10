#include <assert.h>
#include <stdint.h>
#include <string.h>
#include "panic_crc.h"
#include "panic_validate.h"
static void put32(uint8_t *p, uint32_t x) { unsigned i; for(i=0;i<4;i++) p[i]=(uint8_t)(x>>(8*i)); }
static void seal(uint8_t *p) { put32(p+248,rtostwin_panic_crc32(p+4,244)); }
int main(void) {
 uint8_t p[256]={0}, id[20]={1}; unsigned i;
 memcpy(p,"RTPC",4); p[4]=1; p[7]=1; memcpy(p+8,id,20);
 memset(p+40,0xff,8); put32(p+52,128); put32(p+236,0x1234);
 memcpy(p+252,"COMT",4); seal(p);
 assert(rtostwin_panic_validate(p,id,0x1234));
 for(i=0;i<256;i++) { uint8_t old=p[i]; p[i]^=1; assert(!rtostwin_panic_validate(p,id,0x1234)); p[i]=old; }
 assert(!rtostwin_panic_validate(p,id,0x1235)); id[0]=2; assert(!rtostwin_panic_validate(p,id,0x1234)); id[0]=1;
 put32(p+52,128 | (1u<<16)); seal(p); assert(!rtostwin_panic_validate(p,id,0x1234)); put32(p+52,128);
 p[36]=1; seal(p); assert(!rtostwin_panic_validate(p,id,0x1234)); p[36]=0;
 p[56]=1; seal(p); assert(!rtostwin_panic_validate(p,id,0x1234)); p[56]=0;
 p[136]=1; seal(p); assert(!rtostwin_panic_validate(p,id,0x1234));
 put32(p+52,128 | (1u<<17)); p[140]=1; p[152]=0; p[153]=0x80; seal(p);
 assert(rtostwin_panic_validate(p,id,0x1234));
 p[152]=3; p[153]=0x10; seal(p); assert(!rtostwin_panic_validate(p,id,0x1234));
 return 0;
}
