#include <rtostwin/panic.h>
#include <rtostwin/config.h>
#include "panic_slot.h"
#include "panic_validate.h"
#if RTOSTWIN_RETAIN_HISTORY
#include "panic_history.h"
#endif
#if !defined(__GNUC__) && !defined(__clang__)
#error "panic retention requires a supported section attribute"
#endif
static volatile rtostwin_panic_slot_t retained __attribute__((section(".noinit.rtostwin_panic"), aligned(4), used));
static rtostwin_panic_config_t binding;
static int ready;
static void write32(unsigned offset, uint32_t value) {
    unsigned i; for (i=0;i<4;i++) rtostwin_panic_slot_write(&retained,offset+i,(uint8_t)(value>>(i*8)));
}
rtostwin_status_t rtostwin_panic_configure(const rtostwin_panic_config_t *cfg) {
    unsigned i; int known=0;
    ready=0;
    if (!cfg || cfg->stack_low>=cfg->stack_high || (cfg->stack_low & 3u) ||
        (cfg->stack_high & 3u) || cfg->fault_register_mask>255 || cfg->extended_frame_supported>1 ||
        cfg->core<RTOSTWIN_PANIC_CORE_M0 || cfg->core>RTOSTWIN_PANIC_CORE_OTHER ||
        (cfg->core==RTOSTWIN_PANIC_CORE_M0 && ((cfg->fault_register_mask & ~128u) || cfg->extended_frame_supported)))
        return RTOSTWIN_STATUS_INVALID;
    for(i=0;i<20;i++) known |= cfg->firmware_id[i];
    if (!known) return RTOSTWIN_STATUS_INVALID;
    binding=*cfg;
#if RTOSTWIN_RETAIN_HISTORY
    rtostwin_history_bind();
#endif
    ready=1; return RTOSTWIN_STATUS_OK;
}
rtostwin_status_t rtostwin_panic_capture(const rtostwin_fault_input_t *in) {
    uintptr_t sp, start; uint32_t x, valid, cfsr=0; unsigned i, ext;
    const volatile uint32_t *frame;
    if (!ready) return RTOSTWIN_STATUS_NOT_READY;
    if (!in || (in->fault_valid_mask & ~binding.fault_register_mask) ||
        (in->special_valid_mask & ~3u) || in->lazy_frame>1 || in->timestamp_known>1 ||
        (in->timestamp_known && in->timestamp==UINT64_MAX)) return RTOSTWIN_STATUS_INVALID;
    x=in->exc_return;
    if (x==UINT32_C(0xfffffff1) || x==UINT32_C(0xfffffff9) || x==UINT32_C(0xfffffffd)) ext=0;
    else if (x==UINT32_C(0xffffffe1) || x==UINT32_C(0xffffffe9) || x==UINT32_C(0xffffffed)) ext=1;
    else return RTOSTWIN_STATUS_INVALID;
    if (ext && !binding.extended_frame_supported) return RTOSTWIN_STATUS_UNSUPPORTED;
    sp=(x & 4u) ? in->psp : in->msp;
    if ((sp & 3u) || sp<binding.stack_low || sp>binding.stack_high ||
        binding.stack_high-sp < (uintptr_t)(ext ? 104u : 32u)) return RTOSTWIN_STATUS_INVALID;
    start=sp+(ext ? 72u : 0u); frame=(const volatile uint32_t *)start;
    if (in->fault_valid_mask & 1u) cfsr=in->fault_registers[0];
    valid=UINT32_C(0x8e) | (in->fault_valid_mask<<8) | ((in->special_valid_mask&1u)<<4) | ((in->special_valid_mask&2u)<<4);
    if (!in->lazy_frame && !(cfsr & UINT32_C(0x3838)) &&
        (binding.core==RTOSTWIN_PANIC_CORE_M0 ||
         (binding.core==RTOSTWIN_PANIC_CORE_M4 && (in->fault_valid_mask & 1u)))) valid |= 1u;
    /* Address registers are meaningful only when CFSR reports them valid. */
    if (!(cfsr & (1u<<7))) valid &= ~(1u<<11);
    if (!(cfsr & (1u<<15))) valid &= ~(1u<<12);
    rtostwin_panic_slot_begin(&retained);
    for(i=4;i<248;i++) rtostwin_panic_slot_write(&retained,i,0);
    rtostwin_panic_slot_write(&retained,4,1); rtostwin_panic_slot_write(&retained,7,1);
    for(i=0;i<20;i++) rtostwin_panic_slot_write(&retained,8+i,binding.firmware_id[i]);
    write32(28,in->session_id); write32(32,in->clock_epoch);
    if (in->timestamp_known) {
        for(i=0;i<8;i++) rtostwin_panic_slot_write(&retained,40+i,(uint8_t)(in->timestamp>>(8*i)));
        valid |= 1u<<16;
    } else for(i=40;i<48;i++) rtostwin_panic_slot_write(&retained,i,255);
#if RTOSTWIN_RETAIN_HISTORY
    if (rtostwin_history_inline(binding.firmware_id,RTOSTWIN_CONFIG_FINGERPRINT,in->clock_epoch,&retained)) valid |= 1u<<17;
#endif
    write32(48,in->reason); write32(52,valid);
    write32(56,(uint32_t)in->msp); write32(60,(uint32_t)in->psp); write32(64,x);
    if (valid & 1u) for(i=0;i<8;i++) write32(68+i*4,frame[i]);
    for(i=0;i<8;i++) if(valid & (1u<<(i+8))) write32(100+i*4,in->fault_registers[i]);
    write32(236,RTOSTWIN_CONFIG_FINGERPRINT);
    if(valid & (1u<<4)) write32(240,in->control);
    if(valid & (1u<<5)) write32(244,in->primask);
    rtostwin_panic_slot_commit(&retained); return RTOSTWIN_STATUS_OK;
}
rtostwin_status_t rtostwin_panic_read(rtostwin_panic_t *out) {
    unsigned i;
    if (!ready) return RTOSTWIN_STATUS_NOT_READY;
    if (!out) return RTOSTWIN_STATUS_INVALID;
    if (!rtostwin_panic_validate(retained.bytes,binding.firmware_id,RTOSTWIN_CONFIG_FINGERPRINT)) {
        for(i=0;i<20;i++) if(retained.bytes[8+i]!=binding.firmware_id[i]) return RTOSTWIN_STATUS_CONFIG_MISMATCH;
        return RTOSTWIN_STATUS_INVALID;
    }
    for(i=0;i<256;i++) out->bytes[i]=retained.bytes[i];
    return RTOSTWIN_STATUS_OK;
}
void rtostwin_panic_clear(void) { rtostwin_panic_slot_invalidate(&retained); }

rtostwin_status_t rtostwin_panic_history_rearm(void) {
#if RTOSTWIN_RETAIN_HISTORY
    if (!ready) return RTOSTWIN_STATUS_NOT_READY;
    return rtostwin_history_rearm(binding.firmware_id,RTOSTWIN_CONFIG_FINGERPRINT);
#else
    return RTOSTWIN_STATUS_UNSUPPORTED;
#endif
}
rtostwin_status_t rtostwin_panic_history_read(rtostwin_panic_history_record_t *out, uint32_t capacity, uint32_t *count) {
#if RTOSTWIN_RETAIN_HISTORY
    if (!ready) return RTOSTWIN_STATUS_NOT_READY;
    return rtostwin_history_read(binding.firmware_id,RTOSTWIN_CONFIG_FINGERPRINT,out,capacity,count);
#else
    (void)out; (void)capacity; (void)count;
    return RTOSTWIN_STATUS_UNSUPPORTED;
#endif
}
