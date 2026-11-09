#include <assert.h>
#include <rtostwin_freertos_worker.h>
int main(void) {
 rtostwin_worker_config_t config=RTOSTWIN_WORKER_CONFIG_INIT;
 assert(rtostwin_freertos_worker_start(&config)==RTOSTWIN_STATUS_UNSUPPORTED);
 return 0;
}
