/* Deterministic host service model, not a hardware UART/timing measurement. */
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <rtostwin/rtostwin.h>
#include "protocol/metadata.h"
#include "core/transfer.h"
#include "fakes/fake_port.h"

static void emit(unsigned step, bool success)
{
    unsigned i;
    printf("%u %c ",step,success ? 'S' : 'F');
    for(i=0u;i<fake_tx_size;i++) printf("%02x",fake_tx_data[i]);
    puts("");
    rtostwin_tx_complete(success);
}

static void prepare_send(unsigned step)
{
    uint16_t records, bytes;
    assert(rtostwin_protocol_prepare(4u,&records,&bytes)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_transfer_send()==RTOSTWIN_STATUS_OK);
    emit(step,true);
}

static void failure_scenario(void)
{
    const rtostwin_config_t config=RTOSTWIN_CONFIG_INIT;
    uint16_t records,bytes;
    unsigned i;
    fake_port_reset();
    assert(rtostwin_init(&config)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_set_session_id(42u)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_clock_discontinuity(1000000u,1u)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_start()==RTOSTWIN_STATUS_OK);
    for(i=0;i<7;i++) prepare_send(i); /* 54-byte BUILD spans five chunks. */
    assert(rtostwin_record(0x8001u,0u,0u)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_clock_discontinuity(2000000u,2u)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_record(0x8001u,0u,0u)==RTOSTWIN_STATUS_OK);
    for(i=8;i<15;i++) prepare_send(i);
    prepare_send(16); /* old epoch event */
    assert(rtostwin_protocol_prepare(4u,&records,&bytes)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_transfer_send()==RTOSTWIN_STATUS_OK && fake_tx_data[3]==1u);
    assert(rtostwin_protocol_prepare(4u,&records,&bytes)==RTOSTWIN_STATUS_OK && records==1u);
    emit(17,false); /* EVENTS already READY before completion failure. */
    assert(rtostwin_transfer_send()==RTOSTWIN_STATUS_OK && fake_tx_data[3]==3u);
    emit(18,true);
    for(i=19;i<40;i++) {
        if(i==23u) fake_time_value=2000000u;
        assert(rtostwin_record(0x8001u,i,0u)==RTOSTWIN_STATUS_OK);
        prepare_send(i);
    }
}

int main(int argc, char **argv)
{
    const rtostwin_config_t config=RTOSTWIN_CONFIG_INIT;
    uint8_t pending[RTOSTWIN_FRAME_BYTES];
    uint32_t now,done=0u;
    uint16_t pending_bytes=0u,records,bytes;
    unsigned i;
    (void)argv;
    if(argc>1) { failure_scenario(); return 0; }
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
