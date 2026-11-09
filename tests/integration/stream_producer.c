/* Deterministic host service model, not a hardware UART/timing measurement. */
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <rtostwin/rtostwin.h>
#include "protocol/metadata.h"
#include "core/transfer.h"
#include "fakes/fake_port.h"

int main(void)
{
    const rtostwin_config_t config=RTOSTWIN_CONFIG_INIT;
    uint8_t pending[RTOSTWIN_FRAME_BYTES];
    uint32_t now,done=0u;
    uint16_t pending_bytes=0u,records,bytes;
    unsigned i;
    fake_port_reset();
    assert(rtostwin_init(&config)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_set_session_id(42u)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_clock_discontinuity(1000000u,1u)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_start()==RTOSTWIN_STATUS_OK);
    for(now=0u;now<=3200000u;now+=100u) {
        fake_time_value=now;
        if(pending_bytes!=0u && now>=done) {
            printf("%u ",now);
            for(i=0u;i<pending_bytes;i++) printf("%02x",pending[i]);
            puts("");
            rtostwin_tx_complete(true); pending_bytes=0u;
        }
        if(now%1000u==0u) (void)rtostwin_record(0x8001u,now,0u);
        if(now%2000u==0u) {
            rtostwin_status_t result=rtostwin_protocol_prepare(4u,&records,&bytes);
            assert(result==RTOSTWIN_STATUS_OK || result==RTOSTWIN_STATUS_FULL || result==RTOSTWIN_STATUS_NOT_READY);
            assert(records<=4u && bytes<=RTOSTWIN_FRAME_BYTES);
            if(rtostwin_transfer_send()==RTOSTWIN_STATUS_OK) {
                assert(pending_bytes==0u && fake_tx_size<=sizeof(pending));
                pending_bytes=(uint16_t)fake_tx_size;
                memcpy(pending,fake_tx_data,pending_bytes);
                /* 921600 baud, 8N1 = ten line bits per byte, rounded upward. */
                done=now+((uint32_t)pending_bytes*10000000u+921599u)/921600u;
            }
        }
    }
    return 0;
}
