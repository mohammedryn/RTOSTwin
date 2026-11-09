#include <assert.h>
#include "objects.h"
#include "fakes/fake_port.h"

int main(void)
{
    uint32_t tokens[RTOSTWIN_OBJECT_CAPACITY], id, generation, old_id, old_generation, old_token;
    unsigned i;
    uint8_t map[2u + 12u * RTOSTWIN_OBJECT_CAPACITY];
    uint16_t length;
    uint32_t tx, prior_tx;
    fake_port_reset();
    rtostwin_objects_reset();
    assert(rtostwin_objects_create(1u, &tokens[0], &id, &generation) == RTOSTWIN_STATUS_OK);
    old_id=id; old_generation=generation; old_token=tokens[0];
    assert(rtostwin_objects_snapshot(NULL,map,sizeof(map),&length,&tx)==RTOSTWIN_STATUS_OK);
    assert(length==14u && map[0]==1u && map[2]==id && map[10]==1u);
    prior_tx=tx;
    assert(rtostwin_objects_lookup(old_token, 1u, &id, &generation) == RTOSTWIN_STATUS_OK);
    assert(id == old_id && generation == old_generation);
    assert(rtostwin_objects_remove(old_token, 1u) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_objects_create(1u, &tokens[0], &id, &generation) == RTOSTWIN_STATUS_OK);
    assert(id != old_id && generation != old_generation && tokens[0] != old_token);
    assert(rtostwin_objects_snapshot(NULL,map,sizeof(map),&length,&tx)==RTOSTWIN_STATUS_OK);
    assert(tx>prior_tx && map[2]==id);
    assert(rtostwin_objects_lookup(old_token, 1u, &id, &generation) == RTOSTWIN_STATUS_INVALID);
    assert(rtostwin_objects_lookup(tokens[0], 2u, &id, &generation) == RTOSTWIN_STATUS_INVALID);
    for (i=1u; i<RTOSTWIN_OBJECT_CAPACITY; ++i)
        assert(rtostwin_objects_create(2u, &tokens[i], &id, &generation) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_objects_create(1u, &old_token, &id, &generation) == RTOSTWIN_STATUS_FULL);
    rtostwin_objects_reset();
    assert(rtostwin_objects_create(1u,&old_token,&id,&generation)==RTOSTWIN_STATUS_OK);
    rtostwin_objects_reset();
    assert(rtostwin_objects_create(1u,&tokens[0],&id,&generation)==RTOSTWIN_STATUS_OK);
    assert(tokens[0]!=old_token);
    assert(rtostwin_objects_lookup(old_token,1u,&id,&generation)==RTOSTWIN_STATUS_INVALID);
    assert(fake_lock_depth == 0u);
    return 0;
}
