#include <assert.h>
#include <stdint.h>
#include "health/stack.h"
int main(void) {
    uint32_t words[8]={0xa5u,0xa5u,0xa5u,0xa5u,0xa5u,0u,0u,0u};
    rtostwin_health_stack_scan_t scan={0};
    uint32_t value=99u, read=99u;
    assert(rtostwin_health_stack_begin(&scan,words,8u,0xa5u,5u));
    assert(!rtostwin_health_stack_step(&scan,5u,2u,&value,&read) && read==2u);
    assert(!rtostwin_health_stack_step(&scan,5u,2u,&value,&read) && read==2u);
    assert(rtostwin_health_stack_step(&scan,5u,2u,&value,&read) && value==5u && read==2u);
    assert(!rtostwin_health_stack_step(&scan,6u,2u,&value,&read) && read==0u);
    assert(!rtostwin_health_stack_begin(&scan,words,8u,0xa5u,0u));
    {
        uint32_t many[100]={0};
        assert(rtostwin_health_stack_begin(&scan,many,100u,0u,9u));
        assert(!rtostwin_health_stack_step(&scan,10u,100u,&value,&read) && read==0u);
        assert(!rtostwin_health_stack_step(&scan,9u,100u,&value,&read) && read==64u);
        assert(rtostwin_health_stack_step(&scan,9u,100u,&value,&read) && value==100u && read==36u);
    }
    return 0;
}
