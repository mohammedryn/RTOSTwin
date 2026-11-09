#include <assert.h>
#include <rtostwin/rtostwin.h>
#include "core/internal.h"
#include "recording/ring.h"
#include "fakes/fake_port.h"

int main(void)
{
    const rtostwin_config_t config=RTOSTWIN_CONFIG_INIT;
    rtostwin_event_t event;
    rtostwin_clock_info_t context;
    uint32_t epoch, sequence;
    fake_port_reset();
    assert(rtostwin_init(&config)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_start()==RTOSTWIN_STATUS_OK);
    assert(rtostwin_stop()==RTOSTWIN_STATUS_OK);
    assert(rtostwin_start()==RTOSTWIN_STATUS_OK); /* No declared clock: no artificial epoch. */
    assert(rtostwin_get_clock_info(&context)==RTOSTWIN_STATUS_OK && context.epoch==0u);
    assert(!rtostwin_recorder_last_sequence(&sequence));
    assert(rtostwin_clock_discontinuity(1000u,1u)==RTOSTWIN_STATUS_OK);
    fake_time_value=100u;
    assert(rtostwin_record(0x8001u,1u,2u)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_clock_discontinuity(2000u,2u)==RTOSTWIN_STATUS_OK);
    fake_time_value=10u;
    assert(rtostwin_record(0x8002u,3u,4u)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_clock_discontinuity(3000u,3u)==RTOSTWIN_STATUS_OK);
    fake_time_value=5u;
    assert(rtostwin_record(0x8003u,5u,6u)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_ring_peek_epoch(0u,&event,&epoch)==RTOSTWIN_STATUS_OK);
    assert(event.timestamp==100u && event.sequence==0u && epoch==1u);
    rtostwin_clock_context(epoch,&context);
    assert(context.epoch==1u && context.frequency_hz==0u); /* evicted, never relabeled */
    assert(rtostwin_ring_peek_epoch(1u,&event,&epoch)==RTOSTWIN_STATUS_OK);
    rtostwin_clock_context(epoch,&context);
    assert(event.timestamp==10u && epoch==2u && context.frequency_hz==2000u && context.reason==2u);
    assert(rtostwin_ring_consume(2u)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_ring_peek_epoch(0u,&event,&epoch)==RTOSTWIN_STATUS_OK);
    rtostwin_clock_context(epoch,&context);
    assert(event.timestamp==5u && epoch==3u && context.frequency_hz==3000u);
    assert(rtostwin_recorder_last_sequence(&sequence) && sequence==2u);
    assert(rtostwin_stop()==RTOSTWIN_STATUS_OK);
    assert(rtostwin_record(0x8004u,0u,0u)==RTOSTWIN_STATUS_NOT_READY);
    assert(rtostwin_start()==RTOSTWIN_STATUS_OK);
    assert(rtostwin_start()==RTOSTWIN_STATUS_OK);
    assert(rtostwin_get_clock_info(&context)==RTOSTWIN_STATUS_OK);
    assert(context.epoch==4u && context.frequency_hz==3000u && context.reason==RTOSTWIN_CLOCK_REASON_RECORDING_PAUSE);
    assert(rtostwin_recorder_last_sequence(&sequence) && sequence==2u);
    assert(rtostwin_ring_peek_epoch(0u,&event,&epoch)==RTOSTWIN_STATUS_OK && epoch==3u && event.sequence==2u);
    assert(rtostwin_ring_peek_epoch(0u,&event,NULL)==RTOSTWIN_STATUS_INVALID);
    assert(rtostwin_ring_peek_epoch(1u,&event,&epoch)==RTOSTWIN_STATUS_NOT_READY);
    assert(rtostwin_stop()==RTOSTWIN_STATUS_OK);
    assert(rtostwin_init(&config)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_ring_count()==0u && !rtostwin_recorder_last_sequence(&sequence));
    rtostwin_clock_context(3u,&context);
    assert(context.epoch==3u && context.frequency_hz==0u);
    return 0;
}
