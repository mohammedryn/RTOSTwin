#include <assert.h>
#include <string.h>
#include <stdint.h>
#include <rtostwin/panic.h>
int main(void) {
 uint32_t frame[26]={1,2,3,4,12,14,15,16};
 rtostwin_panic_config_t cfg={0}; rtostwin_fault_input_t in={0};
 rtostwin_panic_t out, prior;
 memset(&out,0x5a,sizeof out); prior=out;
 assert(rtostwin_panic_read(&out)==RTOSTWIN_STATUS_NOT_READY);
 assert(memcmp(&out,&prior,sizeof out)==0);
 cfg.core=RTOSTWIN_PANIC_CORE_M4; cfg.fault_register_mask=1; cfg.firmware_id[0]=1; cfg.stack_low=(uintptr_t)frame; cfg.stack_high=(uintptr_t)(frame+26);
 assert(rtostwin_panic_configure(&cfg)==RTOSTWIN_STATUS_OK);
 in.fault_valid_mask=1; in.msp=(uintptr_t)frame; in.exc_return=UINT32_C(0xfffffff9); in.reason=42;
 assert(rtostwin_panic_capture(&in)==RTOSTWIN_STATUS_OK);
 assert(rtostwin_panic_read(&out)==RTOSTWIN_STATUS_OK);
 assert(memcmp(out.bytes,"RTPC",4)==0 && out.bytes[48]==42 && out.bytes[68]==1);
 assert(out.bytes[52] & 1u);
 in.exc_return=0; assert(rtostwin_panic_capture(&in)==RTOSTWIN_STATUS_INVALID);
 in.exc_return=0xfffffffdu; in.psp=(uintptr_t)frame; assert(rtostwin_panic_capture(&in)==RTOSTWIN_STATUS_OK);
 in.psp=(uintptr_t)(frame+26); assert(rtostwin_panic_capture(&in)==RTOSTWIN_STATUS_INVALID);
 in.exc_return=0xfffffff9u; in.psp=0;
 cfg.core=RTOSTWIN_PANIC_CORE_M0; assert(rtostwin_panic_configure(&cfg)==RTOSTWIN_STATUS_INVALID);
 cfg.core=RTOSTWIN_PANIC_CORE_M4; cfg.fault_register_mask=9; assert(rtostwin_panic_configure(&cfg)==RTOSTWIN_STATUS_OK);
 in.fault_valid_mask=9; in.fault_registers[3]=0xabcdef01u; in.fault_registers[0]=0;
 assert(rtostwin_panic_capture(&in)==RTOSTWIN_STATUS_OK && rtostwin_panic_read(&out)==RTOSTWIN_STATUS_OK);
 assert(!(out.bytes[53]&8u) && out.bytes[112]==0);
 in.fault_registers[0]=0x80; assert(rtostwin_panic_capture(&in)==RTOSTWIN_STATUS_OK && rtostwin_panic_read(&out)==RTOSTWIN_STATUS_OK);
 assert((out.bytes[53]&8u) && out.bytes[112]==1);
 in.fault_registers[0]=0; in.fault_valid_mask=1;
 in.fault_valid_mask=1; in.fault_registers[0]=0x1000;
 assert(rtostwin_panic_capture(&in)==RTOSTWIN_STATUS_OK);
 assert(rtostwin_panic_read(&out)==RTOSTWIN_STATUS_OK && !(out.bytes[52]&1u));
 in.fault_valid_mask=0; in.exc_return=0xffffffe9u;
 assert(rtostwin_panic_capture(&in)==RTOSTWIN_STATUS_UNSUPPORTED);
 cfg.extended_frame_supported=1; assert(rtostwin_panic_configure(&cfg)==RTOSTWIN_STATUS_OK);
 frame[18]=77; in.fault_valid_mask=1; in.fault_registers[0]=0; in.psp=(uintptr_t)frame;
 in.exc_return=0xffffffedu; assert(rtostwin_panic_capture(&in)==RTOSTWIN_STATUS_OK);
 assert(rtostwin_panic_read(&out)==RTOSTWIN_STATUS_OK && out.bytes[68]==77);
 in.lazy_frame=1; assert(rtostwin_panic_capture(&in)==RTOSTWIN_STATUS_OK);
 assert(rtostwin_panic_read(&out)==RTOSTWIN_STATUS_OK && !(out.bytes[52]&1u));
 in.lazy_frame=0; in.exc_return=0xfffffff9u; in.msp=(uintptr_t)frame+1; assert(rtostwin_panic_capture(&in)==RTOSTWIN_STATUS_INVALID);
 assert(rtostwin_panic_read(&out)==RTOSTWIN_STATUS_OK);
 cfg.firmware_id[0]=2; assert(rtostwin_panic_configure(&cfg)==RTOSTWIN_STATUS_OK);
 prior=out; assert(rtostwin_panic_read(&out)==RTOSTWIN_STATUS_CONFIG_MISMATCH);
 assert(memcmp(&out,&prior,sizeof out)==0);
 rtostwin_panic_clear(); assert(rtostwin_panic_read(&out)!=RTOSTWIN_STATUS_OK);
 return 0;
}
