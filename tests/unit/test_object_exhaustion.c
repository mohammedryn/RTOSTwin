#include <assert.h>
#include <rtostwin/port.h>
#include "objects.h"
static unsigned lock_depth, unlock_count;
static int inject;
uint32_t rtostwin_port_lock(void) { return lock_depth++; }
void rtostwin_port_unlock(uint32_t saved)
{
    uint32_t token,id,generation;
    assert(lock_depth==saved+1u); lock_depth=saved;
    if(inject && ++unlock_count==3u) {
        inject=0;
        assert(rtostwin_objects_create(2u,&token,&id,&generation)==RTOSTWIN_STATUS_OK);
    }
}
int main(void)
{
    uint32_t first,second,third,fourth,id,generation,tx;
    uint16_t length;
    uint8_t out[386];
    rtostwin_objects_reset();
    assert(rtostwin_objects_create(1u,&first,&id,&generation)==RTOSTWIN_STATUS_OK);
    inject=1; unlock_count=0u;
    assert(rtostwin_objects_snapshot(0,out,sizeof(out),&length,&tx)==RTOSTWIN_STATUS_BUSY);
    assert(rtostwin_objects_remove(first,1u)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_objects_create(1u,&second,&id,&generation)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_objects_remove(second,1u)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_objects_create(1u,&third,&id,&generation)==RTOSTWIN_STATUS_OK);
    assert((third & 63u)!=(first & 63u)); /* exhausted slot retired */
    assert(rtostwin_objects_lookup(first,1u,&id,&generation)==RTOSTWIN_STATUS_INVALID);
    assert(rtostwin_objects_create(1u,&fourth,&id,&generation)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_objects_remove(fourth,1u)==RTOSTWIN_STATUS_FULL);
    assert(rtostwin_objects_lookup(fourth,1u,&id,&generation)==RTOSTWIN_STATUS_INVALID);
    assert(rtostwin_objects_snapshot(0,out,sizeof(out),&length,&tx)==RTOSTWIN_STATUS_FULL);
    assert(lock_depth==0u);
    return 0;
}
