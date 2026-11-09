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

@pytest.mark.parametrize("categories", [1, 2, 8, 15, 16, 31])
def test_pinned_kernel_sources_compile_with_opted_in_hooks(tmp_path, categories):
    kernel=Path(os.environ.get('FREERTOS_KERNEL_PATH','D:/rtostwin-tools/FreeRTOS-Kernel-11.1.0'))
    cc=Path(os.environ.get('ARM_NONE_EABI_GCC','D:/rtostwin-tools/arm-13.3/extracted/arm-gnu-toolchain-13.3.rel1-mingw-w64-i686-arm-none-eabi/bin/arm-none-eabi-gcc.exe'))
    if not kernel.is_dir() or not cc.is_file(): pytest.skip('pinned kernel or Arm compiler not provisioned')
    config=(ROOT/'examples/common/freertos/FreeRTOSConfig.h').read_text()
    index=config.rfind('#endif')
    (tmp_path/'FreeRTOSConfig.h').write_text(config[:index]+BINDINGS+config[index:])
    command=[str(cc),'-std=c99','-Wall','-Wextra','-Werror','-mcpu=cortex-m4','-mthumb','-mfloat-abi=hard','-mfpu=fpv4-sp-d16',
             '-DRTOSTWIN_EXAMPLE_CPU_HZ=84000000','-DRTOSTWIN_EXAMPLE_PRIO_BITS=4','-DRTOSTWIN_PROFILE=2','-DRTOSTWIN_COMPILED_CATEGORIES='+str(categories),
             '-I'+str(tmp_path),'-I'+str(ROOT/'sdk/include'),'-I'+str(ROOT/'sdk/adapters/freertos/include'),
             '-I'+str(kernel/'include'),'-I'+str(kernel/'portable/GCC/ARM_CM4F')]
    for source in ('tasks.c','queue.c'):
        result=subprocess.run(command+['-c',str(kernel/source),'-o',str(tmp_path/(source+'.o'))],capture_output=True,text=True)
        assert result.returncode==0, result.stderr


def test_app_only_bound_hooks_do_not_link_or_call_registry(tmp_path):
    import shutil
    import subprocess
    compiler=shutil.which('gcc') or 'C:/MinGW/bin/gcc.exe'
    nm=shutil.which('nm') or 'C:/MinGW/bin/nm.exe'
    source=tmp_path/'app_only.c'
    source.write_text(r'''
#include <assert.h>
#include <stdint.h>
#define RTOSTWIN_FREERTOS_TRACE_ENABLE 1
#define INCLUDE_xTaskGetCurrentTaskHandle 1
#include <rtostwin_freertos_trace.h>
#include <rtostwin/rtostwin.h>
static unsigned attempts, kernel_queries;
uint32_t __wrap_rtostwin_objects_create(uint8_t kind, uint32_t *token, uint32_t *id, uint32_t *generation)
{ (void)kind; (void)token; (void)id; (void)generation; ++attempts; return 4u; }
struct task { uint32_t uxTaskNumber; } task={123u};
struct queue { uint32_t uxQueueNumber; uint8_t ucQueueType; } queue={456u,0u};
#define pxCurrentTCB (&task)
#define queueQUEUE_TYPE_BASE 0u
#define queueQUEUE_TYPE_MUTEX 1u
#define RTOSTWIN_FREERTOS_IN_ISR() (++kernel_queries)
void *xTaskGetCurrentTaskHandle(void) { ++kernel_queries; return &task; }
uint32_t uxTaskGetTaskNumber(void *p) { (void)p; ++kernel_queries; return 123u; }
int main(void) {
    const rtostwin_config_t config=RTOSTWIN_CONFIG_INIT;
    struct queue *q=&queue; (void)q;
    assert(rtostwin_init(&config)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_start()==RTOSTWIN_STATUS_OK);
    RTOSTWIN_TRACE_TASK_CREATE(&task); RTOSTWIN_TRACE_TASK_READY(&task);
    RTOSTWIN_TRACE_TASK_SWITCHED_IN(); RTOSTWIN_TRACE_TASK_DELAY();
    RTOSTWIN_TRACE_TASK_DELETE(&task); RTOSTWIN_TRACE_QUEUE_CREATE(q);
    RTOSTWIN_TRACE_QUEUE_SEND(q); RTOSTWIN_TRACE_QUEUE_RECEIVE(q);
    RTOSTWIN_TRACE_MUTEX_REQUEST(q); RTOSTWIN_TRACE_QUEUE_BLOCK();
    RTOSTWIN_TRACE_QUEUE_DELETE(q);
    assert(rtostwin_trace_create(1u)==0u && rtostwin_trace_rebind(1u)==0u);
    rtostwin_trace_delete(123u,1u); rtostwin_trace_task(123u,0x1000u,0u);
    rtostwin_trace_resource(456u,123u,0x3010u,2u);
    assert(task.uxTaskNumber==123u && queue.uxQueueNumber==456u);
    assert(attempts==0u && kernel_queries==0u);
    return 0;
}
''')
    binary=tmp_path/'app_only.exe'
    roots=['core/lifecycle.c','core/config.c','core/stats.c','core/clock.c','core/transfer.c',
           'recording/ring.c','recording/recorder.c','protocol/v2_encoder.c','protocol/v2_framer.c','protocol/metadata.c']
    cmd=[compiler,'-std=c99','-Wall','-Wextra','-Werror','-ffunction-sections','-fdata-sections',
         '-Wl,--gc-sections','-Wl,--wrap=rtostwin_objects_create']
    for path in ('sdk/include','sdk/src','sdk/adapters/freertos/include','sdk/adapters/freertos/src','tests/unit'):
        cmd+=['-I'+str(ROOT/path)]
    cmd += [str(ROOT/'sdk/src'/name) for name in roots]
    cmd += [str(ROOT/path) for path in ('sdk/adapters/freertos/src/objects.c','sdk/adapters/freertos/src/trace_hooks.c',
                                        'tests/unit/fakes/fake_port.c')]+[str(source),'-o',str(binary)]
    result=subprocess.run(cmd,capture_output=True,text=True)
    assert result.returncode==0,result.stderr
    result=subprocess.run([str(binary)],capture_output=True,text=True)
    assert result.returncode==0,result.stderr
    symbols=subprocess.check_output([nm,'-a',str(binary)],text=True)
    assert 'rtostwin_objects_create' not in symbols.replace('__wrap_rtostwin_objects_create','')
    assert 'rtostwin_objects_snapshot' not in symbols and 'rtostwin_objects_reset' not in symbols
    obj=tmp_path/'registry.o'
    result=subprocess.run([compiler,'-std=c99','-I'+str(ROOT/'sdk/include'),
        '-I'+str(ROOT/'sdk/adapters/freertos/src'),'-c',
        str(ROOT/'sdk/adapters/freertos/src/objects.c'),'-o',str(obj)],capture_output=True,text=True)
    assert result.returncode==0,result.stderr
    object_symbols=subprocess.check_output([nm,'-a',str(obj)],text=True)
    assert 'rtostwin_object_slots' not in object_symbols and 'rtostwin_objects_create' not in object_symbols


@pytest.mark.parametrize('categories', [2, 8])
def test_mixed_category_hooks_preserve_only_required_identities(tmp_path, categories):
    import shutil
    compiler=shutil.which('gcc') or 'C:/MinGW/bin/gcc.exe'
    source=tmp_path/'mixed.c'
    source.write_text(r'''
#include <assert.h>
#include <rtostwin/rtostwin.h>
#include <rtostwin_freertos_trace.h>
#include "objects.h"
#include "recording/ring.h"
#include "fakes/fake_port.h"
int main(void) {
    const rtostwin_config_t c=RTOSTWIN_CONFIG_INIT;
    uint32_t task,queue; rtostwin_event_t e;
    fake_port_reset(); assert(rtostwin_init(&c)==RTOSTWIN_STATUS_OK);
    rtostwin_objects_reset(); assert(rtostwin_clock_discontinuity(1000000u,1u)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_start()==RTOSTWIN_STATUS_OK);
    task=rtostwin_trace_create(1u); queue=rtostwin_trace_create(2u); assert(task);
#if (RTOSTWIN_COMPILED_CATEGORIES & 8u) != 0u
    assert(queue); assert(rtostwin_ring_count()==0u);
    rtostwin_trace_task(task,0x1000u,0u); assert(rtostwin_ring_count()==0u);
    rtostwin_trace_resource(queue,task,0x3010u,2u);
    assert(rtostwin_ring_peek(&e)==RTOSTWIN_STATUS_OK && e.id==0x3010u);
#else
    assert(queue==0u); assert(rtostwin_ring_count()==1u);
    rtostwin_trace_resource(0u,task,0x3010u,2u);
    assert(rtostwin_ring_count()==1u);
    assert(rtostwin_ring_peek(&e)==RTOSTWIN_STATUS_OK && e.id==0x1001u);
#endif
    return 0;
}
''')
    binary=tmp_path/'mixed.exe'
    names=['core/lifecycle.c','core/config.c','core/stats.c','core/clock.c','core/transfer.c',
           'recording/ring.c','recording/recorder.c','protocol/v2_encoder.c','protocol/v2_framer.c','protocol/metadata.c']
    cmd=[compiler,'-std=c99','-Wall','-Wextra','-Werror','-DRTOSTWIN_PROFILE=2','-DRTOSTWIN_COMPILED_CATEGORIES='+str(categories)]
    for path in ('sdk/include','sdk/src','sdk/adapters/freertos/include','sdk/adapters/freertos/src','tests/unit'):
        cmd+=['-I'+str(ROOT/path)]
    cmd += [str(ROOT/'sdk/src'/name) for name in names]
    cmd += [str(ROOT/path) for path in ('sdk/adapters/freertos/src/objects.c','sdk/adapters/freertos/src/trace_hooks.c',
                                        'tests/unit/fakes/fake_port.c')]+[str(source),'-o',str(binary)]
    result=subprocess.run(cmd,capture_output=True,text=True)
    assert result.returncode==0,result.stderr
    result=subprocess.run([str(binary)],capture_output=True,text=True,timeout=20)
    assert result.returncode==0,result.stderr


@pytest.mark.parametrize('counter_type',['uint32_t','uint64_t'])
def test_health_provider_compiles_with_pinned_runtime_types(tmp_path,counter_type):
    kernel=Path(os.environ.get('FREERTOS_KERNEL_PATH','D:/rtostwin-tools/FreeRTOS-Kernel-11.1.0'))
    cc=Path(os.environ.get('ARM_NONE_EABI_GCC','D:/rtostwin-tools/arm-13.3/extracted/arm-gnu-toolchain-13.3.rel1-mingw-w64-i686-arm-none-eabi/bin/arm-none-eabi-gcc.exe'))
    if not kernel.is_dir() or not cc.is_file(): pytest.skip('pinned kernel or Arm compiler not provisioned')
    config=(ROOT/'examples/common/freertos/FreeRTOSConfig.h').read_text()
    index=config.rfind('#endif')
    extra=f'\n#define configGENERATE_RUN_TIME_STATS 1\n#define configRUN_TIME_COUNTER_TYPE {counter_type}\n#define portCONFIGURE_TIMER_FOR_RUN_TIME_STATS() ((void)0)\n#define portGET_RUN_TIME_COUNTER_VALUE() (0u)\n'
    (tmp_path/'FreeRTOSConfig.h').write_text(config[:index]+extra+config[index:])
    command=[str(cc),'-std=c99','-Wall','-Wextra','-Werror','-mcpu=cortex-m4','-mthumb','-mfloat-abi=hard','-mfpu=fpv4-sp-d16',
             '-DRTOSTWIN_EXAMPLE_CPU_HZ=84000000','-DRTOSTWIN_EXAMPLE_PRIO_BITS=4','-DRTOSTWIN_PROFILE=3',
             '-I'+str(tmp_path),'-I'+str(ROOT/'sdk/include'),'-I'+str(ROOT/'sdk/src'),'-I'+str(ROOT/'sdk/adapters/freertos/include'),
             '-I'+str(ROOT/'sdk/adapters/freertos/src'),'-I'+str(kernel/'include'),'-I'+str(kernel/'portable/GCC/ARM_CM4F')]
    for source in (ROOT/'sdk/adapters/freertos/src/health.c',kernel/'tasks.c'):
        result=subprocess.run(command+['-c',str(source),'-o',str(tmp_path/(source.name+'.o'))],capture_output=True,text=True)
        assert result.returncode==0,result.stderr
