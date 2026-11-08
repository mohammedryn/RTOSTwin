#include <assert.h>
#include <rtostwin/rtostwin.h>
#include "internal.h"
#include "ring.h"
#include "fakes/fake_port.h"
int main(void)
{
    rtostwin_config_t config=RTOSTWIN_CONFIG_INIT;
    rtostwin_event_t event;
    rtostwin_stats_t stats;
    assert(rtostwin_init(&config)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_clock_discontinuity(1000000u,1u)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_start()==RTOSTWIN_STATUS_OK);
    for(uint32_t i=0u;i<RTOSTWIN_RECORD_CAPACITY;i++)
        assert(rtostwin_record(0x8001u,i,~i)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_record(0x8001u,99u,0u)==RTOSTWIN_STATUS_FULL);
    assert(rtostwin_ring_count()==RTOSTWIN_RECORD_CAPACITY);
    for(uint16_t i=0u;i<RTOSTWIN_RECORD_CAPACITY;i++) {
        assert(rtostwin_ring_peek_at(i,&event)==RTOSTWIN_STATUS_OK);
        assert(event.sequence==i && event.arg0==i && event.arg1==~(uint32_t)i);
    }
    rtostwin_stats.recorder_dropped=UINT32_MAX;
    assert(rtostwin_record(0x8001u,100u,0u)==RTOSTWIN_STATUS_FULL);
    rtostwin_get_stats(&stats); assert(stats.recorder_dropped==UINT32_MAX);
    assert(rtostwin_ring_consume(1u)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_record(0x8001u,101u,0u)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_ring_peek_at(RTOSTWIN_RECORD_CAPACITY-1u,&event)==RTOSTWIN_STATUS_OK);
    assert(event.sequence==RTOSTWIN_RECORD_CAPACITY+2u && event.arg0==101u);
    /* Deterministic bounded reference queue: force repeated index wraps. */
    assert(rtostwin_stop()==RTOSTWIN_STATUS_OK);
    assert(rtostwin_init(&config)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_clock_discontinuity(1000000u,1u)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_start()==RTOSTWIN_STATUS_OK);
    {
        uint32_t expected_sequence[RTOSTWIN_RECORD_CAPACITY];
        uint32_t expected_arg[RTOSTWIN_RECORD_CAPACITY];
        uint32_t random=0x91b4u, sequence=0u;
        uint16_t count=0u;
        for(uint32_t operation=0u;operation<10000u;operation++) {
            random=random*1664525u+1013904223u;
            if((random & 3u)!=0u) {
                rtostwin_status_t result=rtostwin_record(0x8001u,random,~random);
                if(count==RTOSTWIN_RECORD_CAPACITY) assert(result==RTOSTWIN_STATUS_FULL);
                else {
                    assert(result==RTOSTWIN_STATUS_OK);
                    expected_sequence[count]=sequence; expected_arg[count]=random; count++;
                }
                sequence++;
            } else if(count>0u) {
                assert(rtostwin_ring_consume(1u)==RTOSTWIN_STATUS_OK);
                count--;
                for(uint16_t i=0u;i<count;i++) {
                    expected_sequence[i]=expected_sequence[i+1u]; expected_arg[i]=expected_arg[i+1u];
                }
            }
            assert(rtostwin_ring_count()==count);
            for(uint16_t i=0u;i<count;i++) {
                assert(rtostwin_ring_peek_at(i,&event)==RTOSTWIN_STATUS_OK);
                assert(event.sequence==expected_sequence[i] && event.arg0==expected_arg[i]);
                assert(event.arg1==~expected_arg[i]);
            }
        }
    }
    return 0;
}
