# ISR event integration

Enable the ISR category in the compiled configuration and runtime mask. Call
`rtostwin_isr_enter(irq)` on entry to each instrumented ordinary maskable ISR
and `rtostwin_isr_exit(irq)` on exit, in LIFO order. The adapter maintains a
32-entry nesting stack under the port saved-mask lock. A mismatched exit returns
INVALID without changing the stack. A 33rd entry and its matching exit return FULL; the overflow depth is
tracked without retaining IRQ identities, and each omitted event is counted as
recorder loss. Always pair enter and exit even if recording returns an error.
If the overflow counter saturates, the stack remains unavailable until init. Calls outside a started capture return
NOT_READY. An entry or exit can return a recorder error even though the nesting
transition was tracked; pair such calls normally. A new successful init clears
nesting state. Fault and NMI contexts are excluded from this API.

Disabled categories are filtered without loss. Ring exhaustion and unavailable
clock errors remain visible through the status and recorder loss accounting.
Host tests validate software state only; physical interrupt timing is unmeasured.
