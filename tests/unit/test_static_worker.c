#include <assert.h>
#include <setjmp.h>
#include <string.h>
#include <rtostwin_freertos_worker.h>
#include <rtostwin/rtostwin.h>
#include <rtostwin/port.h>
static StaticTask_t tcb;
static StackType_t stack[configMINIMAL_STACK_SIZE];
static TaskFunction_t entry;
static void *entry_arg;
static unsigned calls, polls, delays, locked, fail_create;
static rtostwin_worker_config_t *reentrant_config;
static jmp_buf stop;
uint32_t rtostwin_port_lock(void) { assert(!locked); locked=1; return 0; }
void rtostwin_port_unlock(uint32_t state) { (void)state; assert(locked); locked=0; }
rtostwin_poll_result_t rtostwin_poll(uint16_t budget) { rtostwin_poll_result_t r={0,0,RTOSTWIN_STATUS_BUSY}; assert(budget==7); polls++; return r; }
TaskHandle_t xTaskCreateStatic(TaskFunction_t fn,const char *name,configSTACK_DEPTH_TYPE depth,void *arg,UBaseType_t priority,StackType_t *buffer,StaticTask_t *control)
{ assert(!locked); calls++; if (depth!=configMINIMAL_STACK_SIZE) return NULL; assert(name && priority==2 && buffer==stack && control==&tcb); if (reentrant_config) assert(rtostwin_freertos_worker_start(reentrant_config)==RTOSTWIN_STATUS_BUSY); entry=fn; entry_arg=arg; if(fail_create) return NULL; return (TaskHandle_t)control; }
void vTaskDelay(TickType_t period) { assert(period==3); delays++; longjmp(stop,1); }
int main(void)
{
 rtostwin_worker_config_t c=RTOSTWIN_WORKER_CONFIG_INIT;
 assert(rtostwin_freertos_worker_start(NULL)==RTOSTWIN_STATUS_INVALID);
 c.task_buffer=&tcb; c.stack_buffer=stack; c.stack_depth=128; c.priority=2; c.period_ticks=3; c.poll_budget=7;
 c.abi_version++; assert(rtostwin_freertos_worker_start(&c)==RTOSTWIN_STATUS_CONFIG_MISMATCH); c.abi_version--;
 c.struct_size--; assert(rtostwin_freertos_worker_start(&c)==RTOSTWIN_STATUS_CONFIG_MISMATCH); c.struct_size++;
 c.task_buffer=NULL; assert(rtostwin_freertos_worker_start(&c)==RTOSTWIN_STATUS_INVALID); c.task_buffer=&tcb;
 c.stack_buffer=NULL; assert(rtostwin_freertos_worker_start(&c)==RTOSTWIN_STATUS_INVALID); c.stack_buffer=stack;
 c.stack_buffer=(StackType_t *)((char *)stack+1); assert(rtostwin_freertos_worker_start(&c)==RTOSTWIN_STATUS_INVALID); c.stack_buffer=stack;
 c.period_ticks=0; assert(rtostwin_freertos_worker_start(&c)==RTOSTWIN_STATUS_INVALID); c.period_ticks=3;
 c.poll_budget=0; assert(rtostwin_freertos_worker_start(&c)==RTOSTWIN_STATUS_INVALID); c.poll_budget=7;
 c.priority=configMAX_PRIORITIES; assert(rtostwin_freertos_worker_start(&c)==RTOSTWIN_STATUS_INVALID); c.priority=2;
 c.period_ticks=65536; assert(rtostwin_freertos_worker_start(&c)==RTOSTWIN_STATUS_INVALID); c.period_ticks=3;
 c.stack_depth=65536; assert(rtostwin_freertos_worker_start(&c)==RTOSTWIN_STATUS_INVALID); c.stack_depth=128;
 c.stack_depth=configMINIMAL_STACK_SIZE-1u; assert(rtostwin_freertos_worker_start(&c)==RTOSTWIN_STATUS_INVALID); assert(calls==0);
 c.stack_depth=1; assert(rtostwin_freertos_worker_start(&c)==RTOSTWIN_STATUS_INVALID); assert(calls==0);
 c.stack_depth=0; assert(rtostwin_freertos_worker_start(&c)==RTOSTWIN_STATUS_INVALID); c.stack_depth=configMINIMAL_STACK_SIZE;
 assert(calls==0);
 c.stack_buffer=(StackType_t *)&tcb; assert(rtostwin_freertos_worker_start(&c)==RTOSTWIN_STATUS_INVALID); c.stack_buffer=stack;
 fail_create=1; assert(rtostwin_freertos_worker_start(&c)==RTOSTWIN_STATUS_NOT_READY); assert(calls==1);
 fail_create=0; reentrant_config=&c; assert(rtostwin_freertos_worker_start(&c)==RTOSTWIN_STATUS_OK);
 assert(rtostwin_freertos_worker_start(&c)==RTOSTWIN_STATUS_BUSY); assert(calls==2);
 memset(&c,0,sizeof(c)); if(!setjmp(stop)) entry(entry_arg); assert(polls==1 && delays==1);
 return 0;
}
