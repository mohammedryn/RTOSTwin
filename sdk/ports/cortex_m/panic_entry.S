/* Optional application-owned vector target. The linker must provide an aligned
 * __rtostwin_emergency_stack_top and the application must provide a noreturn
 * dispatcher accepting the original MSP, PSP and EXC_RETURN in r0-r2. */
.syntax unified
.thumb
.section .text.rtostwin_panic_exception_entry,"ax",%progbits
.global rtostwin_panic_exception_entry
.type rtostwin_panic_exception_entry,%function
.thumb_func
rtostwin_panic_exception_entry:
    mrs r0, msp
    mrs r1, psp
    mov r2, lr
    ldr r3, =__rtostwin_emergency_stack_top
    msr msp, r3
    b rtostwin_panic_exception_dispatch
.size rtostwin_panic_exception_entry, .-rtostwin_panic_exception_entry
