#include <assert.h>
#include "objects.h"
#include <rtostwin/port.h>
uint32_t rtostwin_port_lock(void) { return 0; }
void rtostwin_port_unlock(uint32_t saved) { (void)saved; }
int main(void) {
    uint32_t a,b,id,gen,tx; uint16_t len; uint8_t map[26];
    rtostwin_objects_reset();
    assert(rtostwin_objects_create(1,&a,&id,&gen)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_objects_create(1,&b,&id,&gen)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_objects_create(1,&id,&gen,&tx)==RTOSTWIN_STATUS_FULL);
    assert(rtostwin_objects_snapshot(NULL,map,sizeof(map),&len,&tx)==RTOSTWIN_STATUS_OK && len==26);
    assert(rtostwin_objects_remove(a,1)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_objects_create(1,&b,&id,&gen)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_objects_lookup(a,1,&id,&gen)==RTOSTWIN_STATUS_INVALID);
    return 0;
}
