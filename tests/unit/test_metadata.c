#include <assert.h>
#include <string.h>
#include <rtostwin/rtostwin.h>
#include "protocol/metadata.h"
#include "core/transfer.h"
#include "recording/ring.h"
#include "fakes/fake_port.h"

static uint16_t get16(const uint8_t *p) { return (uint16_t)(p[0]|((uint16_t)p[1]<<8u)); }
static uint32_t get32(const uint8_t *p) { return p[0]|((uint32_t)p[1]<<8u)|((uint32_t)p[2]<<16u)|((uint32_t)p[3]<<24u); }

static void frame(uint8_t type, uint16_t expected_records)
{
    uint16_t records=99u, bytes=99u;
    assert(rtostwin_protocol_prepare(2u,&records,&bytes)==RTOSTWIN_STATUS_OK);
    assert(records==expected_records && bytes>=26u && bytes<=RTOSTWIN_FRAME_BYTES);
    assert(rtostwin_transfer_send()==RTOSTWIN_STATUS_OK);
    assert(fake_tx_data[3]==type && fake_tx_size==bytes);
    rtostwin_tx_complete(true);
}

int main(void)
{
    const rtostwin_config_t config=RTOSTWIN_CONFIG_INIT;
    uint8_t firmware[20],sdk[32],saved[128],zeros[32]={0};
    uint16_t records,bytes;
    unsigned i;
    fake_port_reset();
    memset(firmware,0x11,sizeof(firmware)); memset(sdk,0x22,sizeof(sdk));
    assert(rtostwin_set_session_id(1u)==RTOSTWIN_STATUS_NOT_READY);
    assert(rtostwin_init(&config)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_set_session_id(UINT32_C(0x11223344))==RTOSTWIN_STATUS_OK);
    assert(rtostwin_set_build_identity(firmware,sdk)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_set_build_identity(zeros,sdk)==RTOSTWIN_STATUS_INVALID);
    assert(rtostwin_clock_discontinuity(1000000u,1u)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_start()==RTOSTWIN_STATUS_OK);
    assert(rtostwin_set_build_identity(NULL,NULL)==RTOSTWIN_STATUS_BUSY);
    assert(rtostwin_protocol_prepare(0u,&records,&bytes)==RTOSTWIN_STATUS_OK);
    assert(records==0u && bytes==0u && fake_tx_data==NULL);
    frame(1u,0u);
    assert(fake_tx_size==54u && get32(fake_tx_data+8u)==UINT32_C(0x11223344));
    assert(get16(fake_tx_data+26u)==0x701u && get32(fake_tx_data+28u)==1u);
    frame(2u,0u); assert(fake_tx_data[26u]==1u && fake_tx_size==102u);
    assert(memcmp(fake_tx_data+40u,firmware,20u)==0 && memcmp(fake_tx_data+60u,sdk,32u)==0);
    frame(2u,0u); assert(fake_tx_data[26u]==2u && get16(fake_tx_data+40u)==0u);
    for(i=0u;i<5u;i++) assert(rtostwin_record((uint16_t)(0x8000u+i),i,0u)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_protocol_prepare(2u,&records,&bytes)==RTOSTWIN_STATUS_OK);
    assert(records==2u && bytes==78u && rtostwin_ring_count()==3u);
    assert(rtostwin_transfer_send()==RTOSTWIN_STATUS_OK);
    memcpy(saved,fake_tx_data,bytes);
    assert(rtostwin_protocol_prepare(1u,&records,&bytes)==RTOSTWIN_STATUS_OK);
    assert(records==1u && rtostwin_ring_count()==2u);
    assert(memcmp(saved,fake_tx_data,78u)==0);
    assert(rtostwin_protocol_prepare(2u,&records,&bytes)==RTOSTWIN_STATUS_FULL);
    assert(records==0u && bytes==0u && rtostwin_ring_count()==2u);
    rtostwin_tx_complete(true);
    assert(rtostwin_transfer_send()==RTOSTWIN_STATUS_OK);
    assert(get32(fake_tx_data+12u)==4u); rtostwin_tx_complete(true);
    frame(3u,2u); assert(get32(fake_tx_data+12u)==5u);
    fake_time_value=999999u;
    assert(rtostwin_protocol_prepare(2u,&records,&bytes)==RTOSTWIN_STATUS_NOT_READY);
    fake_time_value=1000000u;
    frame(1u,0u); frame(2u,0u); frame(2u,0u);
    assert(rtostwin_record(0x8001u,0u,0u)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_clock_discontinuity(2000000u,2u)==RTOSTWIN_STATUS_OK);
    fake_time_value=10u;
    assert(rtostwin_record(0x8002u,0u,0u)==RTOSTWIN_STATUS_OK);
    frame(1u,0u); assert(get32(fake_tx_data+28u)==1u);
    frame(2u,0u); frame(2u,0u);
    frame(3u,1u); assert(get16(fake_tx_data+24u)==1u);
    frame(1u,0u); assert(get32(fake_tx_data+28u)==2u && get32(fake_tx_data+32u)==2000000u);
    frame(3u,1u);
    /* A dependent EVENTS frame may already be READY when SESSION fails. */
    assert(rtostwin_transfer_send()==RTOSTWIN_STATUS_NOT_READY);
    assert(rtostwin_clock_discontinuity(3000000u,3u)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_record(0x8003u,0u,0u)==RTOSTWIN_STATUS_OK);
    frame(1u,0u); frame(2u,0u); frame(2u,0u);
    assert(rtostwin_clock_discontinuity(4000000u,4u)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_record(0x8004u,0u,0u)==RTOSTWIN_STATUS_OK);
    frame(1u,0u); frame(2u,0u); frame(2u,0u);
    frame(3u,1u);
    assert(rtostwin_protocol_prepare(1u,&records,&bytes)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_transfer_send()==RTOSTWIN_STATUS_OK && fake_tx_data[3]==1u);
    assert(rtostwin_protocol_prepare(1u,&records,&bytes)==RTOSTWIN_STATUS_OK && records==1u);
    rtostwin_tx_complete(false);
    assert(rtostwin_transfer_send()==RTOSTWIN_STATUS_OK && fake_tx_data[3]==3u);
    rtostwin_tx_complete(true);
    frame(1u,0u); assert(get32(fake_tx_data+28u)==4u);
    assert(rtostwin_ring_count()==0u && rtostwin_stop()==RTOSTWIN_STATUS_OK);
    assert(rtostwin_set_session_id(3u)==RTOSTWIN_STATUS_BUSY);
    assert(rtostwin_init(&config)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_set_build_identity(NULL,NULL)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_clock_discontinuity(1000000u,1u)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_start()==RTOSTWIN_STATUS_OK);
    frame(1u,0u); frame(2u,0u); frame(2u,0u);
    for(i=0u;i<RTOSTWIN_RECORD_CAPACITY;i++)
        assert(rtostwin_record(0x8001u,i,0u)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_record(0x8001u,0u,0u)==RTOSTWIN_STATUS_FULL);
    frame(5u,0u);
    assert(rtostwin_record(0x8001u,0u,0u)==RTOSTWIN_STATUS_FULL);
    frame(3u,2u); /* New drops must not let LOSS reports starve the event queue. */
    return 0;
}
