#include <assert.h>
#include <rtostwin/port.h>
uint32_t mock_primask;
int main(void)
{
    uint32_t outer, inner;
    mock_primask = 0u;
    outer = rtostwin_port_lock();
    assert(outer == 0u && mock_primask == 1u);
    inner = rtostwin_port_lock();
    assert(inner == 1u && mock_primask == 1u);
    rtostwin_port_unlock(inner);
    assert(mock_primask == 1u);
    rtostwin_port_unlock(outer);
    assert(mock_primask == 0u);
    mock_primask = 1u;
    outer = rtostwin_port_lock();
    rtostwin_port_unlock(outer);
    assert(mock_primask == 1u);
    return 0;
}
