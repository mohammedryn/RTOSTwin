#include <assert.h>
#include <rtostwin/panic.h>
int main(void) {
 rtostwin_panic_t out;
 assert(rtostwin_panic_configure(0)==RTOSTWIN_STATUS_UNSUPPORTED);
 assert(rtostwin_panic_capture(0)==RTOSTWIN_STATUS_UNSUPPORTED);
 assert(rtostwin_panic_read(&out)==RTOSTWIN_STATUS_UNSUPPORTED);
 assert(rtostwin_panic_history_rearm()==RTOSTWIN_STATUS_UNSUPPORTED);
 rtostwin_panic_clear(); return 0;
}
