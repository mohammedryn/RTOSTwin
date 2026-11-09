#ifndef RTOSTWIN_FREERTOS_TRACE_H
#define RTOSTWIN_FREERTOS_TRACE_H
#include <stdint.h>
#include <rtostwin/config.h>
#if defined(RTOSTWIN_FREERTOS_TRACE_ENABLE) && (RTOSTWIN_COMPILED_CATEGORIES & 10u) != 0u
#if (RTOSTWIN_COMPILED_CATEGORIES & 8u) != 0u && defined(configUSE_QUEUE_SETS) && configUSE_QUEUE_SETS != 0
#error "RTOSTwin trace helpers do not support FreeRTOS queue sets"
#endif
#if !defined(INCLUDE_xTaskGetCurrentTaskHandle) || INCLUDE_xTaskGetCurrentTaskHandle != 1
#error "RTOSTwin trace helpers require INCLUDE_xTaskGetCurrentTaskHandle=1"
#endif
#endif
#ifdef __cplusplus
extern "C" {
#endif
/* Internal hook ABI. Task/resource tokens live only in application-owned
 * FreeRTOS trace-number fields; zero means registration unavailable. */
uint32_t rtostwin_trace_create(uint8_t kind);
/* Rebind an existing task(1), queue(2), or nonrecursive mutex(3) after
 * attach and before start, while the application excludes kernel mutations. */
uint32_t rtostwin_trace_rebind(uint8_t kind);
void rtostwin_trace_delete(uint32_t token, uint8_t kind);
void rtostwin_trace_task(uint32_t token, uint16_t event, uint16_t flags);
void rtostwin_trace_resource(uint32_t resource, uint32_t task, uint16_t event, uint8_t kind);
#ifdef __cplusplus
}
#endif

/* Helpers are deliberately not bound to FreeRTOS trace macros automatically.
 * Applications must compose them explicitly and provide a context predicate
 * RTOSTWIN_FREERTOS_IN_ISR() safe in ordinary kernel interrupt contexts. */
#if (RTOSTWIN_COMPILED_CATEGORIES & 10u) != 0u
#define RTOSTWIN_TRACE_TASK_CREATE(t) ((t)->uxTaskNumber=rtostwin_trace_create(1u))
#define RTOSTWIN_TRACE_TASK_DELETE(t) rtostwin_trace_delete((t)->uxTaskNumber,1u)
#else
#define RTOSTWIN_TRACE_TASK_CREATE(t) ((void)0)
#define RTOSTWIN_TRACE_TASK_DELETE(t) ((void)0)
#endif
#if (RTOSTWIN_COMPILED_CATEGORIES & 2u) != 0u
#define RTOSTWIN_TRACE_TASK_SWITCHED_IN() rtostwin_trace_task(pxCurrentTCB->uxTaskNumber,0x1000u,0u)
#define RTOSTWIN_TRACE_TASK_READY(t) rtostwin_trace_task((t)->uxTaskNumber,0x1004u,(uint16_t)(RTOSTWIN_FREERTOS_IN_ISR() ? 1u : 0u))
#define RTOSTWIN_TRACE_TASK_DELAY() rtostwin_trace_task(pxCurrentTCB->uxTaskNumber,0x1003u,0u)
#define RTOSTWIN_TRACE_QUEUE_BLOCK() rtostwin_trace_task(RTOSTWIN_TRACE_CURRENT_TOKEN(),0x1003u,0u)
#else
#define RTOSTWIN_TRACE_TASK_SWITCHED_IN() ((void)0)
#define RTOSTWIN_TRACE_TASK_READY(t) ((void)0)
#define RTOSTWIN_TRACE_TASK_DELAY() ((void)0)
#define RTOSTWIN_TRACE_QUEUE_BLOCK() ((void)0)
#endif
#define RTOSTWIN_TRACE_CURRENT_TOKEN() uxTaskGetTaskNumber(xTaskGetCurrentTaskHandle())
#define RTOSTWIN_TRACE_QUEUE_KIND(q) ((q)->ucQueueType==queueQUEUE_TYPE_BASE ? 2u : ((q)->ucQueueType==queueQUEUE_TYPE_MUTEX ? 3u : 0u))
#if (RTOSTWIN_COMPILED_CATEGORIES & 8u) != 0u
#define RTOSTWIN_TRACE_QUEUE_CREATE(q) ((q)->uxQueueNumber=rtostwin_trace_create(RTOSTWIN_TRACE_QUEUE_KIND(q)))
#define RTOSTWIN_TRACE_QUEUE_DELETE(q) rtostwin_trace_delete((q)->uxQueueNumber,RTOSTWIN_TRACE_QUEUE_KIND(q))
#define RTOSTWIN_TRACE_QUEUE_SEND(q) do { uint8_t rtostwin_k=RTOSTWIN_TRACE_QUEUE_KIND(q); if(rtostwin_k && (rtostwin_k==3u || xTaskGetCurrentTaskHandle()!=NULL)) rtostwin_trace_resource((q)->uxQueueNumber,RTOSTWIN_TRACE_CURRENT_TOKEN(),rtostwin_k==3u ? 0x3002u : 0x3010u,rtostwin_k); } while(0)
#define RTOSTWIN_TRACE_QUEUE_RECEIVE(q) do { uint8_t rtostwin_k=RTOSTWIN_TRACE_QUEUE_KIND(q); if(rtostwin_k && xTaskGetCurrentTaskHandle()!=NULL) rtostwin_trace_resource((q)->uxQueueNumber,RTOSTWIN_TRACE_CURRENT_TOKEN(),rtostwin_k==3u ? 0x3001u : 0x3011u,rtostwin_k); } while(0)
#define RTOSTWIN_TRACE_MUTEX_REQUEST(q) do { if((q)!=NULL && (q)->ucQueueType==queueQUEUE_TYPE_MUTEX) rtostwin_trace_resource((q)->uxQueueNumber,RTOSTWIN_TRACE_CURRENT_TOKEN(),0x3000u,3u); } while(0)
#else
#define RTOSTWIN_TRACE_QUEUE_CREATE(q) ((void)0)
#define RTOSTWIN_TRACE_QUEUE_DELETE(q) ((void)0)
#define RTOSTWIN_TRACE_QUEUE_SEND(q) ((void)0)
#define RTOSTWIN_TRACE_QUEUE_RECEIVE(q) ((void)0)
#define RTOSTWIN_TRACE_MUTEX_REQUEST(q) ((void)0)
#endif
#endif
