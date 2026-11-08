#include <assert.h>
#include <string.h>
#include <rtostwin/rtostwin.h>
#include "core/transfer.h"
#include "fakes/fake_port.h"

int main(void)
{
    const rtostwin_config_t config=RTOSTWIN_CONFIG_INIT;
    uint8_t *first,*second,*unused;
    size_t capacity;
    fake_port_reset();
    assert(rtostwin_init(&config)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_transfer_begin(&first,&capacity)==RTOSTWIN_STATUS_OK);
    assert(capacity==RTOSTWIN_FRAME_BYTES && fake_lock_depth==0u);
    memset(first,0x11,capacity);
    assert(rtostwin_transfer_begin(&unused,&capacity)==RTOSTWIN_STATUS_BUSY);
    assert(rtostwin_transfer_send()==RTOSTWIN_STATUS_NOT_READY);
    assert(rtostwin_init(&config)==RTOSTWIN_STATUS_BUSY);
    assert(rtostwin_transfer_commit(0u,0u)==RTOSTWIN_STATUS_INVALID);
    assert(rtostwin_transfer_commit(10u,2u)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_transfer_send()==RTOSTWIN_STATUS_OK);
    assert(fake_tx_data==first && fake_tx_size==10u && first[9]==0x11u);
    assert(rtostwin_transfer_begin(&second,&capacity)==RTOSTWIN_STATUS_OK);
    assert(second!=first && fake_lock_depth==0u);
    memset(second,0x22,capacity);
    assert(memcmp(first,"\x11\x11\x11\x11",4u)==0);
    rtostwin_transfer_abort();
    assert(rtostwin_transfer_begin(&second,&capacity)==RTOSTWIN_STATUS_OK);
    memset(second,0x33,capacity);
    assert(rtostwin_transfer_commit(7u,1u)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_transfer_begin(&unused,&capacity)==RTOSTWIN_STATUS_FULL);
    rtostwin_tx_complete(true);
    assert(rtostwin_transfer_send()==RTOSTWIN_STATUS_OK);
    assert(fake_tx_data==second && fake_tx_size==7u && second[6]==0x33u);
    rtostwin_tx_complete(true);
    assert(rtostwin_transfer_begin(&unused,&capacity)==RTOSTWIN_STATUS_OK);
    rtostwin_transfer_abort();
    assert(rtostwin_transfer_send()==RTOSTWIN_STATUS_NOT_READY);
    assert(rtostwin_transfer_commit(1u,0u)==RTOSTWIN_STATUS_NOT_READY);
    assert(!rtostwin_transfer_owned());
    return 0;
}
