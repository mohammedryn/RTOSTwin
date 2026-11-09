#include <assert.h>
#include <string.h>
#include <rtostwin/rtostwin.h>
#include <rtostwin/events.h>
#include "protocol/metadata.h"
#include "core/transfer.h"
#include "fakes/fake_port.h"

static uint8_t body[122];
static uint32_t transaction=1u;
static rtostwin_status_t snapshot(void *context, uint8_t *out, uint16_t capacity, uint16_t *length, uint32_t *tx)
{
    (void)context;
    assert(capacity >= sizeof(body));
    memcpy(out,body,sizeof(body)); *length=sizeof(body); *tx=transaction;
    return RTOSTWIN_STATUS_OK;
}
static void frame(uint8_t type)
{
    uint16_t records, bytes;
    assert(rtostwin_protocol_prepare(1u,&records,&bytes)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_transfer_send()==RTOSTWIN_STATUS_OK);
    assert(fake_tx_data[3]==type);
    rtostwin_tx_complete(true);
}
int main(void)
{
    const rtostwin_config_t config=RTOSTWIN_CONFIG_INIT;
    unsigned i;
    fake_port_reset();
    body[0]=10u; body[1]=0u;
    for(i=0u;i<10u;i++) { body[2u+12u*i]=(uint8_t)(i+1u); body[6u+12u*i]=1u; body[10u+12u*i]=1u; }
    assert(rtostwin_init(&config)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_set_object_map_provider(snapshot,NULL)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_clock_discontinuity(1000000u,1u)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_start()==RTOSTWIN_STATUS_OK);
    frame(1u); assert((fake_tx_data[26u] & 0x10u)!=0u); frame(2u); frame(2u);
    assert(fake_tx_data[26u]==2u && fake_tx_data[40u]==10u);
    body[88u]=77u; /* Must not alter the in-progress snapshot. */
    frame(2u);
    assert(fake_tx_data[26u]==2u && fake_tx_data[40u+2u]==0u);
    fake_time_value=1000000u;
    { uint16_t records,bytes; assert(rtostwin_protocol_prepare(1u,&records,&bytes)==RTOSTWIN_STATUS_INVALID); }
    transaction=2u;
    frame(1u); frame(2u); frame(2u); frame(2u);
    return 0;
}
