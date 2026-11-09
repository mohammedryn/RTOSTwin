#include <assert.h>
#include <stdio.h>
#include <rtostwin/rtostwin.h>
#include <rtostwin/events.h>
#include <rtostwin_freertos_trace.h>
#include "objects.h"
#include "protocol/metadata.h"
#include "core/transfer.h"
#include "fakes/fake_port.h"
int main(int argc, char **argv)
{
    rtostwin_config_t config=RTOSTWIN_CONFIG_INIT;
    uint32_t task,queue;
    uint16_t records,bytes;
    unsigned i;
    (void)argv;
    fake_port_reset();
    assert(rtostwin_init(&config)==RTOSTWIN_STATUS_OK);
    rtostwin_objects_reset();
    assert(rtostwin_set_object_map_provider(rtostwin_objects_snapshot,0)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_clock_discontinuity(1000000u,1u)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_start()==RTOSTWIN_STATUS_OK);
    fake_time_value=10u; task=rtostwin_trace_create(1u); queue=rtostwin_trace_create(2u);
    assert(task && queue);
    rtostwin_trace_task(task,0x1000u,0u);
    fake_time_value=20u; rtostwin_trace_task(task,0x1003u,0u);
    fake_time_value=30u; rtostwin_trace_task(task,0x1004u,0u);
    fake_time_value=35u; rtostwin_trace_task(task,0x1000u,0u);
    fake_time_value=40u; assert(rtostwin_isr_enter(5u)==RTOSTWIN_STATUS_OK);
    fake_time_value=45u; assert(rtostwin_isr_exit(5u)==RTOSTWIN_STATUS_OK);
    fake_time_value=50u; rtostwin_trace_resource(queue,task,0x3010u,2u);
    fake_time_value=55u; rtostwin_trace_task(task,0x1003u,0u);
    if(argc>1) {
        fake_time_value=56u; assert(rtostwin_isr_enter(6u)==RTOSTWIN_STATUS_OK);
        assert(rtostwin_stop()==RTOSTWIN_STATUS_OK);
        assert(rtostwin_isr_exit(6u)==RTOSTWIN_STATUS_NOT_READY);
        fake_time_value=60u; rtostwin_trace_task(task,0x1004u,0u);
        assert(rtostwin_start()==RTOSTWIN_STATUS_OK);
        fake_time_value=70u; rtostwin_trace_task(task,0x1004u,0u);
        fake_time_value=72u; assert(rtostwin_isr_enter(7u)==RTOSTWIN_STATUS_OK);
        fake_time_value=75u; assert(rtostwin_isr_exit(7u)==RTOSTWIN_STATUS_OK);
        fake_time_value=80u; rtostwin_trace_task(task,0x1000u,0u);
        fake_time_value=90u; rtostwin_trace_task(task,0x1003u,0u);
    }
    for(i=0u;i<24u;i++) {
        unsigned j;
        rtostwin_status_t status=rtostwin_protocol_prepare(16u,&records,&bytes);
        if(status==RTOSTWIN_STATUS_NOT_READY) break;
        assert(status==RTOSTWIN_STATUS_OK);
        assert(rtostwin_transfer_send()==RTOSTWIN_STATUS_OK);
        for(j=0u;j<bytes;j++) printf("%02x",fake_tx_data[j]);
        puts(""); rtostwin_tx_complete(true);
    }
    assert(i<24u);
    return 0;
}
