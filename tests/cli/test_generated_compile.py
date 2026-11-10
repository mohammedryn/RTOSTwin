"""Generated custom port compiles and fails honestly without callbacks."""
from pathlib import Path
import shutil
import subprocess
from test_generate import config
from rtostwin_cli.generate import generate_bindings

ROOT = Path(__file__).resolve().parents[2]

def compile_fixture(out, source):
    compiler=shutil.which('gcc'); assert compiler
    p=out/'app.c'; p.write_text(source)
    return subprocess.run([compiler,'-std=c99','-Wall','-Wextra','-Werror','-I',str(ROOT/'sdk/include'),'-I',str(out),str(out/'rtostwin_hardware.c'),str(p),'-o',str(out/'app.exe')],capture_output=True,text=True)

def test_custom_callbacks_saved_mask_time_and_tx(tmp_path):
    out=tmp_path/'generated'; generate_bindings(config(tmp_path),out)
    result=compile_fixture(out, '''#include "rtostwin_hardware.h"
#include <assert.h>
static uint32_t mask;
uint32_t app_lock(void) { uint32_t saved=mask; mask=1; return saved; }
void app_unlock(uint32_t saved) { assert(mask==1); mask=saved; }
uint64_t app_time(void) { return 123; }
rtostwin_status_t app_tx(const uint8_t *data, size_t n) { return data && n==1 ? RTOSTWIN_STATUS_OK : RTOSTWIN_STATUS_BUSY; }
int main(void) { uint8_t b=1; uint32_t a=rtostwin_port_lock(), c=rtostwin_port_lock(); rtostwin_port_unlock(c); assert(mask==1); rtostwin_port_unlock(a); assert(mask==0); assert(rtostwin_port_time_now()==123); assert(rtostwin_port_tx_start(&b,1)==RTOSTWIN_STATUS_OK); assert(rtostwin_port_tx_start(&b,0)==RTOSTWIN_STATUS_BUSY); return 0; }
''')
    assert result.returncode==0, result.stderr
    assert subprocess.run([str(out/'app.exe')]).returncode==0

def test_missing_callback_fails_link_and_wrong_prototype_fails_compile(tmp_path):
    out=tmp_path/'generated'; generate_bindings(config(tmp_path),out)
    result=compile_fixture(out, '#include "rtostwin_hardware.h"\nint main(void) { return 0; }\n')
    assert result.returncode != 0 and 'app_time' in result.stderr
    result=compile_fixture(out, '#include "rtostwin_hardware.h"\nint app_time(void) { return 1; }\nint main(void) { return 0; }\n')
    assert result.returncode != 0 and 'conflicting types' in result.stderr

def test_pinned_arm_reference_bindings_compile_and_link(tmp_path):
    import os
    from dataclasses import replace
    from rtostwin_cli.config import ProjectConfig
    from test_hardware_schema import reference_sections, ti_reference_sections
    arm=Path(os.environ.get('ARM_NONE_EABI_GCC',''))
    if not arm.is_file():
        import pytest; pytest.skip('pinned Arm compiler unavailable')
    st=Path('D:/rtostwin-tools/cmsis-device-f4-2.6.10/Include')
    cmsis=Path('D:/rtostwin-tools/CMSIS_5-5.9.0/CMSIS/Core/Include')
    ti=Path('D:/rtostwin-tools/mspm0-sdk-2.05.00.05/source')
    if not (st/'stm32f401xe.h').is_file() or not (ti/'ti/devices/msp/m0p/mspm0g350x.h').is_file():
        import pytest; pytest.skip('pinned vendor headers unavailable')
    for label,sections,cpu in [('m4',reference_sections(),'cortex-m4'),('m0',ti_reference_sections(),'cortex-m0plus')]:
        cfg=ProjectConfig(path=tmp_path/(label+'.toml'), name=label, source=ROOT, cpu=cpu, **sections)
        out=tmp_path/label; generate_bindings(cfg,out)
        # Stubs only satisfy the clock and completion boundary; headers and selected
        # backends are the actual pinned SDK/vendor inputs, never hardware evidence.
        fixture=out/'fixture.c'
        fixture.write_text('''#include "rtostwin_hardware.h"
#include <rtostwin/clock.h>
uint32_t app_lock(void) { return 0; } void app_unlock(uint32_t x) { (void)x; }
uint64_t app_guard(void) { return 0; } uint32_t read_timg12(void) { return 0; }
rtostwin_status_t my_tx(const uint8_t *p,size_t n) { (void)p; (void)n; return RTOSTWIN_STATUS_BUSY; }
rtostwin_status_t rtostwin_clock32_reset(rtostwin_clock32_t *c,uint64_t n) { (void)c;(void)n;return RTOSTWIN_STATUS_OK; }
rtostwin_status_t rtostwin_clock32_sample(rtostwin_clock32_t *c,uint32_t r,uint64_t g,uint64_t *v) { (void)c;(void)r;(void)g;(void)v;return RTOSTWIN_STATUS_OK; }
void rtostwin_tx_complete(bool ok) { (void)ok; }
int main(void) { return (int)rtostwin_port_time_now(); }
''')
        if label == 'm0':
            fixture.write_text('#include <ti/devices/msp/msp.h>\n#include <ti/driverlib/dl_timerg.h>\n' +
                fixture.read_text().replace('uint32_t read_timg12(void) { return 0; }',
                                            'uint32_t read_timg12(void) { return DL_Timer_getTimerCount(TIMG12); }'))
        sources=[out/'rtostwin_hardware.c',fixture,out/('clock_dwt.c' if label=='m4' else 'clock_timer.c')]
        flags=['-D__MSPM0G3507__','-I',str(ti),'-I',str(cmsis)] if label == 'm0' else []
        if label=='m4':
            sources.append(out/'uart_dma.c')
            flags=['-DSTM32F401xE','-DRTOSTWIN_DWT_AVAILABLE=1','-DRTOSTWIN_DEVICE_HEADER="stm32f401xe.h"','-I',str(st),'-I',str(cmsis)]
        cmd=[str(arm),'-mcpu='+cpu,'-mthumb','-std=c99','-Wall','-Wextra','-Werror','-nostdlib','-Wl,-e,main','-I',str(ROOT/'sdk/include'),'-I',str(out),*flags,*map(str,sources),'-o',str(out/'firmware.elf')]
        result=subprocess.run(cmd,capture_output=True,text=True)
        assert result.returncode==0, result.stderr

def test_generated_custom_port_runs_handwritten_port_conformance(tmp_path):
    out=tmp_path/'generated'; generate_bindings(config(tmp_path),out)
    compiler=shutil.which('gcc'); assert compiler
    result=subprocess.run([compiler,'-std=c99','-Wall','-Wextra','-Werror',
        '-Drtostwin_app_time_now=app_time','-Drtostwin_app_lock=app_lock',
        '-Drtostwin_app_unlock=app_unlock','-Drtostwin_app_tx_start=app_tx',
        '-I',str(ROOT/'sdk/include'),'-I',str(out),str(out/'rtostwin_hardware.c'),
        str(ROOT/'tests/unit/test_application_port.c'),'-o',str(out/'handwritten.exe')],capture_output=True,text=True)
    assert result.returncode==0, result.stderr
    assert subprocess.run([str(out/'handwritten.exe')]).returncode==0

def test_generated_uplink_copy_and_deferred_completion(tmp_path):
    from dataclasses import replace
    for mode in ('copy','deferred'):
        cfg=config(tmp_path); hw=cfg.hardware.copy()
        hw['transport']={'kind':'application_uplink','backend_version':1,'application_uplink':{
            'submit_callback':'submit_bytes','context':'app_context','completion_mode':mode}}
        out=tmp_path/mode; generate_bindings(replace(cfg,hardware=hw),out)
        app=out/'uplink_app.c'
        app.write_text('''#include "rtostwin_hardware.h"
#include <rtostwin/uplink.h>
#include <assert.h>
void *app_context; static uint32_t token, completed;
uint32_t app_lock(void) { return 0; } void app_unlock(uint32_t x) { (void)x; }
uint64_t app_time(void) { return 7; }
rtostwin_status_t submit_bytes(void *ctx,const uint8_t *data,uint16_t n,uint32_t t) { (void)ctx; assert(data && n==1); token=t; return RTOSTWIN_STATUS_OK; }
void rtostwin_tx_complete(bool ok) { assert(ok); ++completed; }
int main(void) { uint8_t b=1; assert(rtostwin_generated_uplink_init()==RTOSTWIN_STATUS_OK); assert(rtostwin_port_tx_start(&b,1)==RTOSTWIN_STATUS_OK);
#if DEFERRED
assert(completed==0); assert(rtostwin_uplink_complete(token,true)==RTOSTWIN_STATUS_OK); assert(rtostwin_uplink_complete(token,true)!=RTOSTWIN_STATUS_OK);
#endif
assert(completed==1); return 0; }
''')
        compiler=shutil.which('gcc'); assert compiler
        cmd=[compiler,'-std=c99','-Wall','-Wextra','-Werror',f'-DDEFERRED={int(mode=="deferred")}','-I',str(ROOT/'sdk/include'),'-I',str(out),str(out/'rtostwin_hardware.c'),str(out/'uplink.c'),str(app),'-o',str(out/'uplink.exe')]
        result=subprocess.run(cmd,capture_output=True,text=True)
        assert result.returncode==0, result.stderr
        assert subprocess.run([str(out/'uplink.exe')]).returncode==0
