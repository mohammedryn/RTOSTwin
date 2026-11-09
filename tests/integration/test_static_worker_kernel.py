"""Pinned-kernel compile and linked caller-owned storage evidence; not hardware."""
import os
from pathlib import Path
import subprocess
import pytest

ROOT=Path(__file__).resolve().parents[2]
pytestmark=pytest.mark.skipif(not os.environ.get('FREERTOS_KERNEL_PATH') or not os.environ.get('ARM_NONE_EABI_GCC'), reason='pinned kernel and Arm compiler unavailable')

@pytest.mark.parametrize('static', [0, 1])
def test_worker_compiles_against_pinned_kernel(tmp_path,static):
    kernel=Path(os.environ['FREERTOS_KERNEL_PATH'])
    cc=Path(os.environ['ARM_NONE_EABI_GCC'])
    text=(ROOT/'examples/common/freertos/FreeRTOSConfig.h').read_text()
    text=text.replace('#define configSUPPORT_STATIC_ALLOCATION 1',f'#define configSUPPORT_STATIC_ALLOCATION {static}')
    if not static:
        text=text.replace('#define configSUPPORT_DYNAMIC_ALLOCATION 0','#define configSUPPORT_DYNAMIC_ALLOCATION 1')
    (tmp_path/'FreeRTOSConfig.h').write_text(text)
    args=[str(cc),'-std=c99','-Wall','-Wextra','-Werror','-mcpu=cortex-m4','-mthumb','-mfloat-abi=hard','-mfpu=fpv4-sp-d16',
          '-DRTOSTWIN_EXAMPLE_CPU_HZ=84000000','-DRTOSTWIN_EXAMPLE_PRIO_BITS=4','-DRTOSTWIN_PROFILE=2','-DRTOSTWIN_STATIC_WORKER=1',
          '-I'+str(tmp_path),'-I'+str(ROOT/'sdk/include'),'-I'+str(ROOT/'sdk/adapters/freertos/include'),
          '-I'+str(kernel/'include'),'-I'+str(kernel/'portable/GCC/ARM_CM4F'),'-c',str(ROOT/'sdk/adapters/freertos/src/worker.c'),'-o',str(tmp_path/'worker.o')]
    result=subprocess.run(args,capture_output=True,text=True)
    assert result.returncode==0,result.stderr
    nm=cc.with_name(cc.name.replace('gcc','nm'))
    symbols=subprocess.check_output([str(nm),'-u',str(tmp_path/'worker.o')],text=True)
    if not static:
        assert 'xTaskCreate' not in symbols and 'pvPortMalloc' not in symbols
    else:
        assert 'xTaskCreateStatic' in symbols and 'pvPortMalloc' not in symbols

def test_linked_worker_separates_control_tcb_and_caller_stack(tmp_path):
    kernel=Path(os.environ['FREERTOS_KERNEL_PATH']); cc=Path(os.environ['ARM_NONE_EABI_GCC'])
    config=(ROOT/'examples/common/freertos/FreeRTOSConfig.h').read_text()
    (tmp_path/'FreeRTOSConfig.h').write_text(config)
    source=tmp_path/'consumer.c'
    source.write_text(r'''
#include <rtostwin_freertos_worker.h>
#include <rtostwin/rtostwin.h>
#include <rtostwin/port.h>
StaticTask_t caller_tcb;
StackType_t caller_stack[128];
uint32_t rtostwin_port_lock(void) { return 0; }
void rtostwin_port_unlock(uint32_t v) { (void)v; }
rtostwin_poll_result_t rtostwin_poll(uint16_t n) { rtostwin_poll_result_t r={n,0,0}; return r; }
TaskHandle_t xTaskCreateStatic(TaskFunction_t f,const char *n,configSTACK_DEPTH_TYPE d,void *a,UBaseType_t p,StackType_t *s,StaticTask_t *t)
{ (void)f;(void)n;(void)d;(void)a;(void)p;(void)s;return t; }
void vTaskDelay(TickType_t t) { (void)t; }
int main(void) {
#ifdef START_WORKER
 rtostwin_worker_config_t c=RTOSTWIN_WORKER_CONFIG_INIT;
 c.task_buffer=&caller_tcb;c.stack_buffer=caller_stack;c.stack_depth=128;c.period_ticks=1;c.poll_budget=1;
 return (int)rtostwin_freertos_worker_start(&c);
#else
 return 0;
#endif
}
''')
    base=[str(cc),'-std=c99','-Os','-ffunction-sections','-fdata-sections','-mcpu=cortex-m4','-mthumb','-mfloat-abi=hard','-mfpu=fpv4-sp-d16',
          '-DRTOSTWIN_EXAMPLE_CPU_HZ=84000000','-DRTOSTWIN_EXAMPLE_PRIO_BITS=4','-DRTOSTWIN_PROFILE=2','-DRTOSTWIN_STATIC_WORKER=1',
          '-I'+str(tmp_path),'-I'+str(ROOT/'sdk/include'),'-I'+str(ROOT/'sdk/adapters/freertos/include'),
          '-I'+str(kernel/'include'),'-I'+str(kernel/'portable/GCC/ARM_CM4F')]
    nm=cc.with_name(cc.name.replace('gcc','nm'))
    results=[]
    for enabled in (False,True):
        output=tmp_path/('start.elf' if enabled else 'unused.elf')
        command=base+(['-DSTART_WORKER'] if enabled else [])+[str(source),str(ROOT/'sdk/adapters/freertos/src/worker.c'),'-nostdlib','-Wl,--gc-sections,-e,main','-o',str(output)]
        result=subprocess.run(command,capture_output=True,text=True)
        assert result.returncode==0,result.stderr
        results.append(subprocess.check_output([str(nm),'-S','--defined-only',str(output)],text=True))
    assert 'rtostwin_worker_storage' not in results[0] and 'xTaskCreateStatic' not in results[0]
    assert 'rtostwin_worker_storage' in results[1] and 'caller_tcb' in results[1] and 'caller_stack' in results[1]
    assert '00000200 B caller_stack' in results[1]
