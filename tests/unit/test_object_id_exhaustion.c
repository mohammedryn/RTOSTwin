#include <assert.h>
#include <rtostwin/port.h>
#include "objects.h"
uint32_t rtostwin_port_lock(void) { return 0u; }
void rtostwin_port_unlock(uint32_t saved) { (void)saved; }
int main(void)
{
    uint32_t token,id,generation;
    rtostwin_objects_reset();
    assert(rtostwin_objects_create(1u,&token,&id,&generation)==RTOSTWIN_STATUS_OK && id==1u);
    assert(rtostwin_objects_remove(token,1u)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_objects_create(1u,&token,&id,&generation)==RTOSTWIN_STATUS_OK && id==2u);
    assert(rtostwin_objects_remove(token,1u)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_objects_create(1u,&token,&id,&generation)==RTOSTWIN_STATUS_FULL);
    return 0;
}
