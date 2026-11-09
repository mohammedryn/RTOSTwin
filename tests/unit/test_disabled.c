#include <assert.h>
#include <rtostwin/rtostwin.h>

int main(void)
{
    uint32_t side_effect=0u;
    RTOSTWIN_EVENT(side_effect++,side_effect++,side_effect++);
    assert(side_effect==0u);
    /* Elided instrumentation does not even need the argument expressions to
     * name real symbols; they never reach the C evaluator. */
    RTOSTWIN_EVENT(undefined_event,undefined_call(),undefined_argument);
    assert(rtostwin_record(0x8001u,side_effect++,0u)==RTOSTWIN_STATUS_NOT_READY);
    assert(side_effect==1u); /* Ordinary direct C call arguments still evaluate. */
    return 0;
}
