"""Compile opt-in trace macros in the pinned kernel sources, when provisioned."""
from pathlib import Path
import os
import subprocess
import pytest

ROOT=Path(__file__).resolve().parents[2]
BINDINGS='''
#define INCLUDE_xTaskGetCurrentTaskHandle 1
#define RTOSTWIN_FREERTOS_TRACE_ENABLE 1
#include <rtostwin_freertos_trace.h>
#define RTOSTWIN_FREERTOS_IN_ISR() 0 /* compile fixture only */
#define traceTASK_CREATE(t) RTOSTWIN_TRACE_TASK_CREATE(t)
#define traceTASK_DELETE(t) RTOSTWIN_TRACE_TASK_DELETE(t)
#define traceTASK_SWITCHED_IN() RTOSTWIN_TRACE_TASK_SWITCHED_IN()
#define traceMOVED_TASK_TO_READY_STATE(t) RTOSTWIN_TRACE_TASK_READY(t)
#define traceTASK_DELAY() RTOSTWIN_TRACE_TASK_DELAY()
#define traceTASK_DELAY_UNTIL(t) RTOSTWIN_TRACE_TASK_DELAY()
#define traceQUEUE_CREATE(q) RTOSTWIN_TRACE_QUEUE_CREATE(q)
#define traceQUEUE_DELETE(q) RTOSTWIN_TRACE_QUEUE_DELETE(q)
#define traceQUEUE_SEND(q) RTOSTWIN_TRACE_QUEUE_SEND(q)
#define traceQUEUE_RECEIVE(q) RTOSTWIN_TRACE_QUEUE_RECEIVE(q)
#define traceENTER_xQueueSemaphoreTake(q,t) RTOSTWIN_TRACE_MUTEX_REQUEST(((Queue_t *)(q)))
#define traceBLOCKING_ON_QUEUE_RECEIVE(q) RTOSTWIN_TRACE_QUEUE_BLOCK()
#define traceBLOCKING_ON_QUEUE_SEND(q) RTOSTWIN_TRACE_QUEUE_BLOCK()
#define traceBLOCKING_ON_QUEUE_PEEK(q) RTOSTWIN_TRACE_QUEUE_BLOCK()
'''

def test_pinned_kernel_sources_compile_with_opted_in_hooks(tmp_path):
    kernel=Path(os.environ.get('FREERTOS_KERNEL_PATH','D:/rtostwin-tools/FreeRTOS-Kernel-11.1.0'))
    cc=Path(os.environ.get('ARM_NONE_EABI_GCC','D:/rtostwin-tools/arm-13.3/extracted/arm-gnu-toolchain-13.3.rel1-mingw-w64-i686-arm-none-eabi/bin/arm-none-eabi-gcc.exe'))
    if not kernel.is_dir() or not cc.is_file(): pytest.skip('pinned kernel or Arm compiler not provisioned')
    config=(ROOT/'examples/common/freertos/FreeRTOSConfig.h').read_text()
    index=config.rfind('#endif')
    (tmp_path/'FreeRTOSConfig.h').write_text(config[:index]+BINDINGS+config[index:])
    command=[str(cc),'-std=c99','-Wall','-Wextra','-Werror','-mcpu=cortex-m4','-mthumb','-mfloat-abi=hard','-mfpu=fpv4-sp-d16',
             '-DRTOSTWIN_EXAMPLE_CPU_HZ=84000000','-DRTOSTWIN_EXAMPLE_PRIO_BITS=4',
             '-I'+str(tmp_path),'-I'+str(ROOT/'sdk/adapters/freertos/include'),
             '-I'+str(kernel/'include'),'-I'+str(kernel/'portable/GCC/ARM_CM4F')]
    for source in ('tasks.c','queue.c'):
        result=subprocess.run(command+['-c',str(kernel/source),'-o',str(tmp_path/(source+'.o'))],capture_output=True,text=True)
        assert result.returncode==0, result.stderr
