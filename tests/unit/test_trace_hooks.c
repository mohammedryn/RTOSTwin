#include <assert.h>
#include <rtostwin/rtostwin.h>
#include <rtostwin_freertos_trace.h>
#include "objects.h"
#include "recording/ring.h"
#include "fakes/fake_port.h"
int main(void)
{
    rtostwin_config_t config=RTOSTWIN_CONFIG_INIT;
    rtostwin_event_t e;
    uint32_t task, queue, mutex;
    fake_port_reset(); rtostwin_objects_reset();
    assert(rtostwin_init(&config)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_clock_discontinuity(1000000u,1u)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_start()==RTOSTWIN_STATUS_OK);
    task=rtostwin_trace_create(1u); queue=rtostwin_trace_create(2u); mutex=rtostwin_trace_create(3u);
    assert(task && queue && mutex);
    rtostwin_trace_task(task,0x1000u,0u);
    rtostwin_trace_task(task,0x1003u,0u);
    rtostwin_trace_task(task,0x1004u,1u);
    rtostwin_trace_resource(queue,task,0x3010u,2u);
    rtostwin_trace_resource(mutex,0u,0x3002u,3u); /* Initial kernel give is not an owner release. */
    rtostwin_trace_resource(mutex,task,0x3001u,3u);
    assert(rtostwin_ring_peek_at(0u,&e)==RTOSTWIN_STATUS_OK && e.id==0x1001u && e.arg0==1u && e.arg1==1u);
    assert(rtostwin_ring_peek_at(2u,&e)==RTOSTWIN_STATUS_OK && e.id==0x1003u && e.arg0==1u);
    assert(rtostwin_ring_peek_at(3u,&e)==RTOSTWIN_STATUS_OK && e.id==0x1004u && e.flags==1u);
    assert(rtostwin_ring_peek_at(4u,&e)==RTOSTWIN_STATUS_OK && e.id==0x3010u && e.arg0==2u && e.arg1==1u);
    assert(rtostwin_ring_peek_at(5u,&e)==RTOSTWIN_STATUS_OK && e.id==0x3001u && e.arg0==3u && e.arg1==1u);
    rtostwin_trace_delete(task,1u);
    rtostwin_trace_task(task,0x1000u,0u);
    { rtostwin_stats_t stats; rtostwin_get_stats(&stats); assert(stats.recorder_dropped==1u); }
    assert(rtostwin_stop()==RTOSTWIN_STATUS_OK);
    assert(rtostwin_init(&config)==RTOSTWIN_STATUS_OK);
    rtostwin_objects_reset();
    assert(rtostwin_clock_discontinuity(1000000u,1u)==RTOSTWIN_STATUS_OK);
    task=rtostwin_trace_rebind(1u); mutex=rtostwin_trace_rebind(3u);
    assert(task && mutex);
    assert(rtostwin_start()==RTOSTWIN_STATUS_OK);
    rtostwin_trace_resource(mutex,task,0x3002u,3u);
    assert(rtostwin_ring_peek(&e)==RTOSTWIN_STATUS_OK && e.id==0x3002u);
    assert(rtostwin_trace_rebind(1u)==0u);
    return 0;
}
