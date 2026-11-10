#include <rtostwin/panic.h>
#include <rtostwin/cortex_m_panic.h>
#if (defined(RTOSTWIN_PANIC_PORT_M0) + defined(RTOSTWIN_PANIC_PORT_M4)) != 1
#error "Select exactly one supported panic core port"
#endif
#ifndef RTOSTWIN_PANIC_CMSIS_HEADER
#error "Specify the target CMSIS device header"
#endif
#include RTOSTWIN_PANIC_CMSIS_HEADER
rtostwin_status_t rtostwin_panic_cortex_m_capture(uint32_t msp, uint32_t psp, uint32_t exc_return, uint32_t reason) {
 volatile rtostwin_fault_input_t in;
 in.msp=msp; in.psp=psp; in.exc_return=exc_return; in.reason=reason;
 in.session_id=0; in.clock_epoch=0; in.timestamp=0; in.timestamp_known=0;
 in.fault_registers[0]=0; in.fault_registers[1]=0; in.fault_registers[2]=0; in.fault_registers[3]=0;
 in.fault_registers[4]=0; in.fault_registers[5]=0; in.fault_registers[6]=0;
 in.fault_registers[7]=SCB->ICSR; in.fault_valid_mask=1u<<7;
#if defined(RTOSTWIN_PANIC_PORT_M4)
 in.fault_registers[0]=SCB->CFSR; in.fault_registers[1]=SCB->HFSR;
 in.fault_registers[2]=SCB->DFSR; in.fault_registers[5]=SCB->AFSR; in.fault_registers[6]=SCB->SHCSR;
 in.fault_valid_mask |= (1u<<0)|(1u<<1)|(1u<<2)|(1u<<5)|(1u<<6);
 if(in.fault_registers[0] & (1u<<7)) { in.fault_registers[3]=SCB->MMFAR; in.fault_valid_mask |= 1u<<3; }
 if(in.fault_registers[0] & (1u<<15)) { in.fault_registers[4]=SCB->BFAR; in.fault_valid_mask |= 1u<<4; }
#endif
 in.control=__get_CONTROL(); in.primask=__get_PRIMASK(); in.special_valid_mask=3;
 /* Do not access FPCCR or force lazy preservation. Extended frames are
  * conservatively unavailable unless an application supplies stronger proof. */
 in.lazy_frame=(exc_return & 16u) ? 0u : 1u;
 return rtostwin_panic_capture((const rtostwin_fault_input_t *)&in);
}
