#include <assert.h>
#include <string.h>
#include <rtostwin/rtostwin.h>
#include <rtostwin/flight.h>
#include "recording/ring.h"
#include "fakes/fake_port.h"

static uint32_t u32(const uint8_t *p)
{ return p[0] | ((uint32_t)p[1]<<8) | ((uint32_t)p[2]<<16) | ((uint32_t)p[3]<<24); }

int main(void)
{
    const rtostwin_config_t config = RTOSTWIN_CONFIG_INIT;
    rtostwin_event_t frozen[16], event;
    rtostwin_flight_info_t info;
    uint32_t epoch;
    unsigned i, events=0, losses=0, terminals=0;
    bool event_failed=false, loss_failed=false, terminal_failed=false;
    fake_port_reset();
    assert(rtostwin_init(&config)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_clock_discontinuity(1000000u,1u)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_start()==RTOSTWIN_STATUS_OK);
    for(i=0;i<40;i++) assert(rtostwin_record(0x8000u,i,0u)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_trigger(7u,0u)==RTOSTWIN_STATUS_OK);
    for(i=0;i<16;i++) assert(rtostwin_ring_peek_epoch((uint16_t)i,&frozen[i],&epoch)==RTOSTWIN_STATUS_OK);
    for(i=0;i<200;i++) {
        fake_tx_data=NULL;
        (void)rtostwin_poll(1u);
        if(!fake_tx_data) continue;
        assert(rtostwin_get_flight_info(&info)==RTOSTWIN_STATUS_OK);
        if(fake_tx_data[3]==3u) {
            events++;
            assert(!event_failed);
            if(info.exported_records==16u) {
                event_failed=true;
                rtostwin_tx_complete(false);
                assert(rtostwin_rearm()==RTOSTWIN_STATUS_BUSY);
                continue;
            }
        } else if(fake_tx_data[3]==5u) {
            losses++;
            if(event_failed && !loss_failed) {
                assert(u32(fake_tx_data+36u)==1u && u32(fake_tx_data+40u)==1u);
                loss_failed=true;
                rtostwin_tx_complete(false);
                assert(rtostwin_rearm()==RTOSTWIN_STATUS_BUSY);
                continue;
            }
            if(loss_failed) assert(u32(fake_tx_data+36u)>=2u && u32(fake_tx_data+40u)==1u);
        } else if(fake_tx_data[3]==6u && fake_tx_data[26u]==4u) {
            terminals++;
            assert(loss_failed && losses>=3u);
            if(!terminal_failed) {
                terminal_failed=true;
                rtostwin_tx_complete(false);
                assert(rtostwin_rearm()==RTOSTWIN_STATUS_BUSY);
                continue;
            }
            assert(losses>=4u);
        }
        rtostwin_tx_complete(true);
        if(terminal_failed && terminals==2u) break;
    }
    assert(i<200 && event_failed && loss_failed && terminal_failed && events==16u);
    for(i=0;i<16;i++) {
        assert(rtostwin_ring_peek_epoch((uint16_t)i,&event,&epoch)==RTOSTWIN_STATUS_OK);
        assert(memcmp(&event,&frozen[i],sizeof(event))==0);
    }
    assert(rtostwin_rearm()==RTOSTWIN_STATUS_OK);
    return 0;
}
