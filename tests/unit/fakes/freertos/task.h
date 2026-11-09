#ifndef MODERN_TEST_TASK_H
#define MODERN_TEST_TASK_H
#ifndef tskKERNEL_VERSION_MAJOR
#define tskKERNEL_VERSION_MAJOR 11
#endif
#ifndef tskKERNEL_VERSION_MINOR
#define tskKERNEL_VERSION_MINOR 1
#endif
#ifndef tskKERNEL_VERSION_BUILD
#define tskKERNEL_VERSION_BUILD 0
#endif
typedef void (*TaskFunction_t)(void *);
typedef void *TaskHandle_t;
TaskHandle_t xTaskCreateStatic(TaskFunction_t,const char *,configSTACK_DEPTH_TYPE,void *,UBaseType_t,StackType_t *,StaticTask_t *);
void vTaskDelay(TickType_t);
UBaseType_t uxTaskGetTaskNumber(TaskHandle_t);
#if defined(configGENERATE_RUN_TIME_STATS) && configGENERATE_RUN_TIME_STATS == 1
uint32_t ulTaskGetRunTimeCounter(TaskHandle_t);
#endif
#endif
