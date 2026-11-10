import os
from pathlib import Path
import subprocess
import pytest

ROOT = Path(__file__).resolve().parents[2]

@pytest.mark.parametrize('cpu', ['cortex-m0plus', 'cortex-m4'])
def test_emergency_entry_preserves_exception_state_before_switch(tmp_path, cpu):
    cc = os.environ.get('ARM_NONE_EABI_GCC')
    if not cc:
        pytest.skip('pinned Arm compiler unavailable')
    obj = tmp_path / 'entry.o'
    subprocess.run([cc, '-mcpu='+cpu, '-mthumb', '-c', str(ROOT/'sdk/ports/cortex_m/panic_entry.S'), '-o', str(obj)], check=True)
    dump = Path(cc).with_name('arm-none-eabi-objdump.exe')
    text = subprocess.check_output([str(dump), '-dr', str(obj)], text=True).lower()
    msp, psp, switch = text.index('mrs\tr0, msp'), text.index('mrs\tr1, psp'), text.index('msr\tmsp, r3')
    assert msp < switch and psp < switch
    assert text.index('mov\tr2, lr') < switch
    assert 'rtostwin_panic_exception_dispatch' in text
    assert '\tbl\t' not in text

@pytest.mark.parametrize('board,cpu', [('stm32f401re','cortex-m4'), ('ti_mspm0g3507','cortex-m0plus')])
def test_linker_reserves_panic_outside_startup_ranges(tmp_path, board, cpu):
    cc = os.environ.get('ARM_NONE_EABI_GCC')
    if not cc:
        pytest.skip('pinned Arm compiler unavailable')
    source = tmp_path/'fixture.S'
    source.write_text('.syntax unified\n.thumb\n.global Reset_Handler\n.thumb_func\nReset_Handler: b .\n.section .noinit.rtostwin_panic,"aw",%nobits\n.balign 4\n.space 256\n.section .noinit.rtostwin_history,"aw",%nobits\n.balign 4\n.space 204\n')
    elf = tmp_path/'fixture.elf'
    subprocess.run([cc, '-mcpu='+cpu, '-mthumb', '-nostdlib', '-Wl,-T,'+str(ROOT/'examples'/board/'firmware.ld'), str(source), '-o', str(elf)], check=True)
    readelf = Path(cc).with_name('arm-none-eabi-readelf.exe')
    sections = subprocess.check_output([str(readelf), '-SW', str(elf)], text=True)
    symbols = subprocess.check_output([str(readelf), '-sW', str(elf)], text=True)
    assert '.rtostwin_panic' in sections and 'NOBITS' in next(line for line in sections.splitlines() if '.rtostwin_panic' in line)
    def sym(name):
        return int(next(line.split()[1] for line in symbols.splitlines() if line.split()[-1:] == [name]),16)
    start, end = sym('__rtostwin_panic_start'), sym('__rtostwin_panic_end')
    assert end-start == 256 and start % 4 == 0
    bss_end = sym('_ebss' if board == 'stm32f401re' else '__bss_end__')
    assert start >= bss_end
    hstart, hend = sym('__rtostwin_history_start'), sym('__rtostwin_history_end')
    assert hstart >= end and hend-hstart == 204 and hstart % 4 == 0
    assert 'NOBITS' in next(line for line in sections.splitlines() if '.rtostwin_history' in line)

@pytest.mark.parametrize('cpu,core,macro', [('cortex-m0plus','core_cm0plus.h','RTOSTWIN_PANIC_PORT_M0'), ('cortex-m4','core_cm4.h','RTOSTWIN_PANIC_PORT_M4')])
def test_cmsis_fault_port_compiles_on_pinned_core(tmp_path, cpu, core, macro):
    cc = os.environ.get('ARM_NONE_EABI_GCC')
    cmsis = Path('D:/rtostwin-tools/CMSIS_5-5.9.0/CMSIS/Core/Include')
    if not cc or not (cmsis/core).is_file():
        pytest.skip('pinned Arm compiler and CMSIS 5.9.0 required')
    wrapper = tmp_path/'panic_cmsis.h'
    wrapper.write_text('typedef enum { NonMaskableInt_IRQn=-14, SysTick_IRQn=-1 } IRQn_Type;\n#define __NVIC_PRIO_BITS 2\n#define __Vendor_SysTickConfig 0\n#define __MPU_PRESENT 0\n#define __FPU_PRESENT 0\n#include "'+core+'"\n')
    obj = tmp_path/'port.o'
    subprocess.run([cc,'-std=c99','-Wall','-Wextra','-Werror','-Wno-error=cpp','-mcpu='+cpu,'-mthumb',
                    '-D'+macro+'=1','-DRTOSTWIN_PANIC_CMSIS_HEADER="panic_cmsis.h"',
                    '-I'+str(tmp_path),'-I'+str(cmsis),'-I'+str(ROOT/'sdk/include'),
                    '-c',str(ROOT/'sdk/ports/cortex_m/panic_core.c'),'-o',str(obj)],check=True)
    dump = Path(cc).with_name('arm-none-eabi-objdump.exe')
    text = subprocess.check_output([str(dump),'-dr',str(obj)],text=True).lower()
    assert 'rtostwin_panic_cortex_m_capture' in text and 'rtostwin_panic_capture' in text
    assert 'vpush' not in text and 'vldr' not in text

@pytest.mark.parametrize('board,cpu,core,macro,vector', [
    ('stm32f401re','cortex-m4','core_cm4.h','RTOSTWIN_PANIC_PORT_M4','.isr_vector'),
    ('ti_mspm0g3507','cortex-m0plus','core_cm0plus.h','RTOSTWIN_PANIC_PORT_M0','.intvecs')])
def test_actual_panic_entry_links_to_retained_slot(tmp_path, board, cpu, core, macro, vector):
    cc=os.environ.get('ARM_NONE_EABI_GCC')
    cmsis=Path('D:/rtostwin-tools/CMSIS_5-5.9.0/CMSIS/Core/Include')
    if not cc or not (cmsis/core).is_file(): pytest.skip('pinned toolchain unavailable')
    (tmp_path/'panic_cmsis.h').write_text('typedef enum { NonMaskableInt_IRQn=-14, SysTick_IRQn=-1 } IRQn_Type;\n#define __NVIC_PRIO_BITS 2\n#define __Vendor_SysTickConfig 0\n#define __MPU_PRESENT 0\n#define __FPU_PRESENT 0\n#include "'+core+'"\n')
    fixture=tmp_path/'fixture.c'
    fixture.write_text('''#include <stdint.h>\n#include <rtostwin/cortex_m_panic.h>\nextern void rtostwin_panic_exception_entry(void);\n__attribute__((section("'''+vector+'''"),used)) void (*vectors[])(void)={rtostwin_panic_exception_entry};\n__attribute__((aligned(8))) char emergency[1024];\n__asm__(".global __rtostwin_emergency_stack_top\\n.set __rtostwin_emergency_stack_top, emergency + 1024");\nvoid Reset_Handler(void){for(;;){}}\nvoid rtostwin_panic_exception_dispatch(uint32_t a,uint32_t b,uint32_t c){(void)rtostwin_panic_cortex_m_capture(a,b,c,1);for(;;){}}\n''')
    elf=tmp_path/'fixture.elf'
    sources=[fixture,ROOT/'sdk/ports/cortex_m/panic_entry.S',ROOT/'sdk/ports/cortex_m/panic_core.c',ROOT/'sdk/src/panic/panic.c',ROOT/'sdk/src/panic/panic_slot.c',ROOT/'sdk/src/panic/panic_crc.c',ROOT/'sdk/src/panic/panic_history.c']
    subprocess.run([cc,'-std=c99','-Wall','-Wextra','-Werror','-Wno-error=cpp','-Os','-fstack-usage','-ffunction-sections','-fdata-sections',
                    '-mcpu='+cpu,'-mthumb','-D'+macro+'=1','-DRTOSTWIN_PANIC_CMSIS_HEADER="panic_cmsis.h"',
                    '-DRTOSTWIN_PROFILE=2','-DRTOSTWIN_COMPILED_CATEGORIES=1','-DRTOSTWIN_PANIC_CAPTURE=1','-DRTOSTWIN_RETAIN_HISTORY=1','-DRTOSTWIN_RETAIN_HISTORY_CAPACITY=3',
                    '-I'+str(tmp_path),'-I'+str(cmsis),'-I'+str(ROOT/'sdk/include'),'-I'+str(ROOT/'sdk/src'),'-I'+str(ROOT/'sdk/src/panic'),
                    '-nostdlib','-Wl,--gc-sections','-Wl,-T,'+str(ROOT/'examples'/board/'firmware.ld'),
                    *map(str,sources),'-o',str(elf)],check=True,cwd=tmp_path)
    readelf=Path(cc).with_name('arm-none-eabi-readelf.exe')
    sections=subprocess.check_output([str(readelf),'-SW',str(elf)],text=True)
    symbols=subprocess.check_output([str(readelf),'-sW',str(elf)],text=True)
    def sym(name): return int(next(line.split()[1] for line in symbols.splitlines() if line.split()[-1:]==[name]),16)
    assert 'NOBITS' in next(line for line in sections.splitlines() if '.rtostwin_panic' in line)
    assert sym('__rtostwin_panic_end')-sym('__rtostwin_panic_start')==256
    assert sym('__rtostwin_emergency_stack_top')%8==0
    assert sym('__rtostwin_emergency_stack_top')<=sym('__rtostwin_panic_start')
    assert list(tmp_path.glob('*.su'))

@pytest.mark.parametrize('board,cpu,core,macro,startup', [
    ('stm32f401re','cortex-m4','core_cm4.h','RTOSTWIN_PANIC_PORT_M4',Path('D:/rtostwin-tools/cmsis-device-f4-2.6.10/Source/Templates/gcc/startup_stm32f401xe.s')),
    ('ti_mspm0g3507','cortex-m0plus','core_cm0plus.h','RTOSTWIN_PANIC_PORT_M0',Path('D:/rtostwin-tools/mspm0-sdk-2.05.00.05/source/ti/devices/msp/m0p/startup_system_files/gcc/startup_mspm0g350x_gcc.c'))])
def test_real_startup_link_excludes_retained_ranges(tmp_path, board, cpu, core, macro, startup):
    cc=os.environ.get('ARM_NONE_EABI_GCC'); cmsis=Path('D:/rtostwin-tools/CMSIS_5-5.9.0/CMSIS/Core/Include')
    if not cc or not startup.is_file() or not (cmsis/core).is_file(): pytest.skip('pinned startup and toolchain unavailable')
    (tmp_path/'panic_cmsis.h').write_text('typedef enum { NonMaskableInt_IRQn=-14, SysTick_IRQn=-1 } IRQn_Type;\n#define __NVIC_PRIO_BITS 2\n#define __Vendor_SysTickConfig 0\n#define __MPU_PRESENT 0\n#define __FPU_PRESENT 0\n#include "'+core+'"\n')
    fixture=tmp_path/'fixture.c'
    fixture.write_text('''#include <stdint.h>\n#include <rtostwin/cortex_m_panic.h>\n__attribute__((aligned(8))) char emergency[1024];\n__asm__(".global __rtostwin_emergency_stack_top\\n.set __rtostwin_emergency_stack_top, emergency + 1024");\nvoid SystemInit(void){}\nvoid __libc_init_array(void){}\nint main(void){for(;;){}}\nvoid rtostwin_panic_exception_dispatch(uint32_t a,uint32_t b,uint32_t c){(void)rtostwin_panic_cortex_m_capture(a,b,c,1);for(;;){}}\n''')
    elf=tmp_path/'real-startup.elf'
    sources=[fixture,startup,ROOT/'sdk/ports/cortex_m/panic_entry.S',ROOT/'sdk/ports/cortex_m/panic_core.c',ROOT/'sdk/src/panic/panic.c',ROOT/'sdk/src/panic/panic_slot.c',ROOT/'sdk/src/panic/panic_crc.c',ROOT/'sdk/src/panic/panic_history.c']
    subprocess.run([cc,'-std=c99','-Os','-fno-builtin','-ffunction-sections','-fdata-sections','-mcpu='+cpu,'-mthumb',
                    '-D'+macro+'=1','-DRTOSTWIN_PANIC_CMSIS_HEADER="panic_cmsis.h"','-DRTOSTWIN_PROFILE=2',
                    '-DRTOSTWIN_COMPILED_CATEGORIES=1','-DRTOSTWIN_PANIC_CAPTURE=1','-DRTOSTWIN_RETAIN_HISTORY=1',
                    '-DRTOSTWIN_RETAIN_HISTORY_CAPACITY=3','-I'+str(tmp_path),'-I'+str(cmsis),
                    '-I'+str(ROOT/'sdk/include'),'-I'+str(ROOT/'sdk/src'),'-I'+str(ROOT/'sdk/src/panic'),
                    '-nostdlib','-Wl,--gc-sections','-Wl,-u,rtostwin_panic_exception_entry',
                    '-Wl,-T,'+str(ROOT/'examples'/board/'firmware.ld'),*map(str,sources),'-o',str(elf)],check=True,cwd=tmp_path)
    readelf=Path(cc).with_name('arm-none-eabi-readelf.exe')
    symbols=subprocess.check_output([str(readelf),'-sW',str(elf)],text=True)
    def sym(name): return int(next(line.split()[1] for line in symbols.splitlines() if line.split()[-1:]==[name]),16)
    end_data=sym('_edata' if board=='stm32f401re' else '__data_end__')
    end_bss=sym('_ebss' if board=='stm32f401re' else '__bss_end__')
    assert max(end_data,end_bss)<=sym('__rtostwin_panic_start')
    if board!='stm32f401re': assert sym('__ramfunct_end__')<=sym('__rtostwin_panic_start')
    assert sym('__rtostwin_panic_end')-sym('__rtostwin_panic_start')==256
    assert sym('__rtostwin_history_end')-sym('__rtostwin_history_start')==164
