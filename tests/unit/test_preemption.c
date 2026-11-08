#include <assert.h>
#include <rtostwin/rtostwin.h>
#include <rtostwin/port.h>
#include "ring.h"

static uint32_t mask, edge, target;
static uint64_t now;
static bool armed, pending, in_irq, irq_called;
static void dispatch(void);
static void boundary(void)
{
    if (armed && ++edge == target) { armed=false; pending=true; }
    if (pending && !mask && !in_irq) dispatch();
}
uint32_t rtostwin_port_lock(void)
{
    uint32_t saved;
    boundary(); saved=mask; mask=1u; boundary(); return saved;
}
void rtostwin_port_unlock(uint32_t saved)
{
    boundary(); mask=saved; boundary();
}
uint64_t rtostwin_port_time_now(void) { boundary(); return ++now; }
rtostwin_status_t rtostwin_port_tx_start(const uint8_t *data,size_t length)
{
    (void)data; (void)length;
    assert(!"recording must not call a transport");
    return RTOSTWIN_STATUS_UNSUPPORTED;
}
static void dispatch(void)
{
    rtostwin_event_t event;
    pending=false; in_irq=true; irq_called=true;
    if (rtostwin_ring_count()!=0u) {
        assert(rtostwin_ring_count()==1u);
        assert(rtostwin_ring_peek(&event)==RTOSTWIN_STATUS_OK);
        assert(event.id==0x8001u && event.flags==0u);
        assert(event.arg0==0x11111111u && event.arg1==0xeeeeeeeeu);
    }
    assert(rtostwin_record_isr(0x8002u,0x33333333u,0xccccccccu)==RTOSTWIN_STATUS_OK);
    in_irq=false;
}
static void run_case(uint32_t point,bool caller_masked)
{
    rtostwin_config_t config=RTOSTWIN_CONFIG_INIT;
    rtostwin_event_t a,b;
    uint32_t caller_saved=0u;
    armed=false; pending=false; irq_called=false; in_irq=false; mask=0u;
    (void)rtostwin_stop();
    assert(rtostwin_init(&config)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_clock_discontinuity(1000000u,1u)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_start()==RTOSTWIN_STATUS_OK);
    if(caller_masked) caller_saved=rtostwin_port_lock();
    target=point; edge=0u; now=100u; armed=true;
    assert(rtostwin_record(0x8001u,0x11111111u,0xeeeeeeeeu)==RTOSTWIN_STATUS_OK);
    assert(!armed);
    if(caller_masked) {
        assert(mask==1u && pending && !irq_called);
        rtostwin_port_unlock(caller_saved);
    }
    assert(irq_called && mask==0u && !pending);
    assert(rtostwin_ring_count()==2u);
    assert(rtostwin_ring_peek_at(0u,&a)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_ring_peek_at(1u,&b)==RTOSTWIN_STATUS_OK);
    assert(a.sequence==0u && b.sequence==1u && a.timestamp==101u && b.timestamp==102u);
    assert(a.arg1==~a.arg0 && b.arg1==~b.arg0);
    assert((a.flags==RTOSTWIN_EVENT_FLAG_ISR)==(a.id==0x8002u));
    assert((b.flags==RTOSTWIN_EVENT_FLAG_ISR)==(b.id==0x8002u));
}
int main(void)
{
    /* Before/after outer lock, timestamp, nested publish lock and both restores. */
    for(uint32_t point=1u;point<=9u;point++) {
        run_case(point,false); run_case(point,true);
    }
    return 0;
}
