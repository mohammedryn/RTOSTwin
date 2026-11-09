#include <rtostwin_freertos.h>
#include <rtostwin/rtostwin.h>
#include <rtostwin/events.h>
#include "objects.h"
#include "protocol/metadata.h"
#include "FreeRTOS.h"
#include "task.h"

#if tskKERNEL_VERSION_MAJOR != 11 || tskKERNEL_VERSION_MINOR != 1 || tskKERNEL_VERSION_BUILD != 0
#error "This adapter is reviewed against reference FreeRTOS V11.1.0"
#endif
#if configUSE_TRACE_FACILITY != 1
#error "The FreeRTOS event adapter requires configUSE_TRACE_FACILITY=1"
#endif
#if defined(configNUMBER_OF_CORES) && configNUMBER_OF_CORES != 1
#error "The FreeRTOS adapter requires a single-core kernel"
#endif

#if (RTOSTWIN_COMPILED_CATEGORIES & 10u) != 0u
typedef char rtostwin_trace_number_requires_32_bits[(sizeof(UBaseType_t)==4u) ? 1 : -1];
#endif

rtostwin_status_t rtostwin_freertos_attach(void)
{
#if (RTOSTWIN_COMPILED_CATEGORIES & 10u) != 0u
    static uint32_t attached_generation;
    uint32_t generation;
#endif
    rtostwin_status_t result;
    rtostwin_clock_info_t info;
    /* This query validates lifecycle without coupling to private core/TCB data.
     * A zero initial frequency remains unknown until the application announces it. */
    result=rtostwin_get_clock_info(&info);
    if(result!=RTOSTWIN_STATUS_OK) return result;
#if (RTOSTWIN_COMPILED_CATEGORIES & 10u) != 0u
    result=rtostwin_set_object_map_provider(rtostwin_objects_snapshot,NULL);
    if(result!=RTOSTWIN_STATUS_OK) return result;
    generation=rtostwin_protocol_generation();
    if(generation!=attached_generation) { rtostwin_objects_reset(); rtostwin_trace_reset(); attached_generation=generation; }
#endif
    return RTOSTWIN_STATUS_OK;
}
