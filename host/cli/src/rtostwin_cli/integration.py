"""Plan application-local integration using existing SDK implementations.

Planning never mutates the application. Apply/undo are separate hash-bound
transactions; compilation and runtime stream verification are separate checks.
"""
from dataclasses import dataclass, replace
from pathlib import Path
import re
import subprocess

from .configure import ConfigureAnswers, configure_project, configuration_toml
from .render import render
from .hardware import resolve_hardware
from .paths import reject_links
from .source_edits import instrument_source, masked_source


class IntegrationError(ValueError):
    pass


F401_RESOURCES = ('pin:PA2', 'uart:USART2', 'dma:DMA1:stream6',
                  'irq:USART2', 'irq:DMA1_Stream6', 'clock:DWT')


@dataclass
class IntegrationOptions:
    sdk_source: Path
    target: str
    entry_file: str | None = None
    init_after: str | None = None
    service_function: str | None = None
    init_function: str = 'main'
    backend: str = 'application'
    clock_frequency_hz: int | None = None
    time_callback: str | None = None
    lock_callback: str | None = None
    unlock_callback: str | None = None
    tx_callback: str | None = None
    guard_symbol: str | None = None
    guard_function: str | None = None
    core_hz: int | None = None
    uart_hz: int | None = None
    resource_grants: tuple[str, ...] = ()
    baud: int = 921600
    heartbeat: bool = False
    poll_budget: int | None = None
    cpu: str = 'cortex-m4'
    float_abi: str = 'soft'
    fpu: str = ''
    observe: str = 'application'
    freertos_config: str | None = None
    kernel_root: Path | None = None
    port_dir: Path | None = None
    kernel_target: str | None = None
    grant_trace_fields: bool = False
    isr_callback: str | None = None
    record_capacity: int | None = None
    frame_bytes: int | None = None


def _identifier(value, label):
    if not isinstance(value, str) or not re.fullmatch(r'[A-Za-z_]\w*', value):
        raise IntegrationError(f'{label} must name an existing C identifier/callback')
    return value


def _cmake_literal(value):
    value = str(value).replace('\\', '/')
    if any(c in value for c in ('\0', '\n', '\r')):
        raise IntegrationError('Invalid CMake path')
    marks = '='
    while ']' + marks + ']' in value:
        marks += '='
    return '[' + marks + '[' + value + ']' + marks + ']'


def cmake_code(text):
    """Mask comments/quoted arguments so text inside them is never a command.

    This supports finding a literal target, not evaluating the CMake language.
    A target assembled by variables, macros or a quoted name stays unresolved.
    """
    pattern = r'(?s)\#\[(=*)\[.*?\]\1\]|\[(=*)\[.*?\]\2\]|"(?:\\.|[^"\\])*"|\#[^\n]*'
    return re.sub(pattern, lambda m: ''.join('\n' if c == '\n' else ' ' for c in m[0]), text)


def _project_file(root, relative):
    if not relative or Path(relative).is_absolute() or '..' in Path(relative).parts:
        raise IntegrationError('Entry path must stay inside the application project')
    path = root / relative
    reject_links(path)
    if not path.is_file() or not path.resolve().is_relative_to(root):
        raise IntegrationError(f'Missing application file: {relative}')
    if path.stat().st_size > 2 * 1024 * 1024:
        raise IntegrationError('Application entry file exceeds 2 MiB limit')
    return path


def _runtime(f401, options):
    headers = '#include "rtostwin_integration.h"\n#include <rtostwin/rtostwin.h>\n'
    if f401:
        headers += '#include "rtostwin_owned_init.h"\n#include <rtostwin/stm32f4_uart_dma.h>\n#include <rtostwin/port.h>\n#include <stm32f4xx.h>\n'
    if options.observe == 'scheduler':
        headers += '#include <rtostwin_freertos.h>\n'
    hardware_init = 'rtostwin_generated_owned_init()' if f401 else 'RTOSTWIN_STATUS_OK'
    body = headers + '''
volatile rtostwin_status_t rtostwin_integration_status=RTOSTWIN_STATUS_NOT_READY;
volatile rtostwin_poll_result_t rtostwin_integration_poll_result;
static bool active;
rtostwin_status_t rtostwin_integration_init(void)
{
    const rtostwin_config_t config=RTOSTWIN_CONFIG_INIT;
    rtostwin_status_t status;
    if(active) return RTOSTWIN_STATUS_BUSY;
    status=HARDWARE_INIT;
    if(status==RTOSTWIN_STATUS_OK) status=rtostwin_init(&config);
    if(status==RTOSTWIN_STATUS_OK) status=rtostwin_clock_discontinuity(CLOCK_HZ,
        RTOSTWIN_CLOCK_REASON_FREQUENCY);
    if(status==RTOSTWIN_STATUS_OK) status=rtostwin_start();
    rtostwin_integration_status=status;
    active=status==RTOSTWIN_STATUS_OK;
    return status;
}
void rtostwin_integration_service(void)
{
    if(!active) return;
SERVICE
    rtostwin_integration_poll_result=rtostwin_poll(POLL_BUDGET);
}
'''.replace('HARDWARE_INIT', hardware_init).replace('CLOCK_HZ', str(options.core_hz if f401 else options.clock_frequency_hz) + 'u').replace('POLL_BUDGET', str(options.poll_budget) + 'u')
    service = '    (void)rtostwin_stm32f4_uart_dma_service();\n' if f401 else ''
    if options.heartbeat:
        service += '    static uint32_t service_sequence;\n    rtostwin_integration_status=rtostwin_record(0x8000u,service_sequence++,0u);\n'
    body = body.replace('SERVICE\n', service)
    if options.observe == 'scheduler':
        body = body.replace('    if(status==RTOSTWIN_STATUS_OK) status=rtostwin_start();',
                            '    if(status==RTOSTWIN_STATUS_OK) status=rtostwin_freertos_attach();\n    if(status==RTOSTWIN_STATUS_OK) status=rtostwin_start();')
        if f401:
            body += '\nint app_rtostwin_in_isr(void) { return __get_IPSR()!=0u; }\n'
    if f401:
        body += '''
uint32_t app_rtostwin_lock(void) { uint32_t saved=__get_PRIMASK(); __disable_irq(); return saved; }
void app_rtostwin_unlock(uint32_t saved) { __set_PRIMASK(saved); }
void USART2_IRQHandler(void) { rtostwin_stm32f4_uart_dma_uart_irq(); }
void DMA1_Stream6_IRQHandler(void) { rtostwin_stm32f4_uart_dma_irq(); }
'''
        if options.guard_symbol:
            body += f'extern volatile uint64_t {options.guard_symbol};\nuint64_t app_rtostwin_guard(void) {{ return {options.guard_symbol}; }}\n'
        else:
            body += f'extern uint64_t {options.guard_function}(void);\nuint64_t app_rtostwin_guard(void) {{ return {options.guard_function}(); }}\n'
    return body.encode('utf-8')


def plan_integration(project_root, options: IntegrationOptions):
    from .integration_transaction import make_plan
    try:
        if options.poll_budget is None:
            options = replace(options, poll_budget=16 if options.observe == 'scheduler' else 4)
        reject_links(project_root)
        root = Path(project_root).resolve()
        reject_links(options.sdk_source)
        sdk = Path(options.sdk_source).resolve()
        if not root.is_dir() or not (sdk / 'sdk/include/rtostwin/rtostwin.h').is_file():
            raise IntegrationError('Select an application directory and valid RTOSTwin SDK source')
        if root == sdk or root.is_relative_to(sdk / 'sdk'):
            raise IntegrationError('Choose the application project, not the SDK source repository')
        if not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_.-]*', options.target or ''):
            raise IntegrationError('Select one literal CMake executable target')
        cmake = _project_file(root, 'CMakeLists.txt')
        cmake_data = cmake.read_bytes()
        cmake_text = cmake_data.decode('utf-8')
        if re.search(r'(?im)^\s*(?:add_subdirectory\([^\n]*[/\\]sdk|include\([^\n]*\.rtostwin)', cmake_text):
            raise IntegrationError('Existing SDK/build integration found; inspect status before reintegrating')
        cmake_plain = cmake_code(cmake_text)
        definitions = re.findall(r'(?im)^\s*add_executable\s*\(\s*([A-Za-z_][A-Za-z0-9_.-]*)(?:\s|\))', cmake_plain)
        if definitions.count(options.target) != 1:
            raise IntegrationError('Selected target must be a literal executable in the project CMakeLists.txt')
        entry = _project_file(root, options.entry_file)
        if not options.init_after or not options.service_function:
            raise IntegrationError('Select startup and bounded service anchors')
        if not 1 <= options.poll_budget <= 65535:
            raise IntegrationError('Poll budget must be 1..65535')
        f401 = options.backend == 'f401-uart'
        if options.backend not in ('application', 'f401-uart'):
            raise IntegrationError('No implemented integration recipe for this transport')
        if options.observe not in ('application','scheduler'):
            raise IntegrationError('Choose application events or supported FreeRTOS scheduler observations')
        if f401:
            if options.cpu != 'cortex-m4':
                raise IntegrationError('The F401 binding requires the application cortex-m4 build, not a different CPU')
            if not set(F401_RESOURCES) <= set(options.resource_grants):
                raise IntegrationError('F401 UART/DMA/DWT resources require explicit grants: ' + ', '.join(F401_RESOURCES))
            if options.core_hz != 84000000 or options.uart_hz != 42000000:
                raise IntegrationError('Initial F401 integration recipe requires verified 84 MHz core / 42 MHz APB1')
            if bool(options.guard_symbol) == bool(options.guard_function):
                raise IntegrationError('Provide one existing independent 64-bit millisecond guard symbol or callback')
            _identifier(options.guard_symbol or options.guard_function, 'Clock guard')
            callbacks = {'lock':'app_rtostwin_lock','unlock':'app_rtostwin_unlock','guard':'app_rtostwin_guard'}
            # Reuse the bounded, link-rejecting project inventory. Never walk
            # arbitrary dependency, archive or build trees to find handlers.
            from .discovery import discover_project
            inventory = discover_project(root)
            if inventory.get('blockers') and any('limit' in b.lower() for b in inventory['blockers']):
                raise IntegrationError('Project inventory exceeded its inspection limit')
            for name in inventory.get('candidate_sources', []):
                p = _project_file(root, Path(name).relative_to(root).as_posix())
                code = masked_source(p.read_text(encoding='utf-8'))
                for symbol in ('USART2_IRQHandler', 'DMA1_Stream6_IRQHandler', 'rtostwin_port_tx_start'):
                    if re.search(r'\b' + symbol + r'\s*\([^;{}]*\)\s*\{', code):
                        raise IntegrationError(f'Existing {symbol} requires a composed driver binding; automatic takeover refused')
            values = {'project_name':root.name,'source':str(sdk),'target_profile':'stm32f401re',
                      'mode':'owned','clock':'dwt','frequency_hz':options.core_hz,'clock_input_hz':options.core_hz,
                      'transport':'stm32f4_uart_dma','uart_input_hz':options.uart_hz,'baud':options.baud,
                      'float_abi':options.float_abi,'fpu':options.fpu,'callbacks':callbacks,'grants':list(options.resource_grants)}
        else:
            if not isinstance(options.clock_frequency_hz, int) or not 1 <= options.clock_frequency_hz <= 0xffffffff:
                raise IntegrationError('Application clock callback needs its actual ticks-per-second frequency')
            callbacks = {key:_identifier(value, key + ' callback') for key,value in
                         (('time', options.time_callback), ('lock', options.lock_callback),
                          ('unlock',options.unlock_callback), ('tx',options.tx_callback))}
            values = {'project_name':root.name,'source':str(sdk),'target_profile':'custom',
                      'custom_device':'application-defined','custom_package':'application-defined','cpu':options.cpu,
                      'clock':'application','frequency_hz':options.clock_frequency_hz,'transport':'application',
                      'callbacks':callbacks,'float_abi':options.float_abi,'fpu':options.fpu}
        tracing = options.observe == 'scheduler'
        record_capacity = options.record_capacity if options.record_capacity is not None else (64 if tracing else 16)
        frame_bytes = options.frame_bytes if options.frame_bytes is not None else (512 if tracing else 128)
        if type(record_capacity) is not int or not 1 <= record_capacity <= 65535:
            raise IntegrationError('Record capacity must be 1..65535')
        if type(frame_bytes) is not int or not 54 <= frame_bytes <= 512:
            raise IntegrationError('Frame size must be 54..512 bytes')
        if not tracing and (record_capacity != 16 or frame_bytes != 128):
            raise IntegrationError('Application-only minimal profile requires 16 records and 128-byte frames')
        config_path = None
        config_changes = None
        if tracing:
            if not options.grant_trace_fields:
                raise IntegrationError('Scheduler tracing requires an explicit grant of FreeRTOS task/queue trace-number fields')
            from .source_edits import function_body
            entry_code, init_begin, init_end = function_body(entry.read_text(encoding='utf-8'), options.init_function)
            init_body = entry_code[init_begin:init_end]
            anchor = re.search(r'\b' + re.escape(options.init_after) + r'\s*\(', init_body)
            if anchor and (re.search(r'\b(?:xTaskCreate\w*|vTaskStartScheduler)\s*\(', init_body[:anchor.end()]) or
                           re.fullmatch(r'xTaskCreate\w*|vTaskStartScheduler', options.init_after)):
                raise IntegrationError('Initialize scheduler tracing before creating tasks or starting the scheduler; existing objects cannot be rebound automatically')
            config_path = _project_file(root, options.freertos_config)
            if not options.kernel_root or not options.port_dir or not options.kernel_target:
                raise IntegrationError('Scheduler tracing requires kernel_root, port_dir and the existing kernel_target')
            _identifier(options.kernel_target,'FreeRTOS kernel target')
            for path in (options.kernel_root, options.port_dir):
                reject_links(path)
                if not Path(path).is_dir():
                    raise IntegrationError('FreeRTOS kernel/port directories must exist')
            task_header = Path(options.kernel_root) / 'include/task.h'
            reject_links(task_header)
            text = task_header.read_text(encoding='utf-8')
            if not re.search(r'#\s*define\s+tskKERNEL_VERSION_NUMBER\s+"V11\.1\.0"',text):
                raise IntegrationError('Scheduler integration currently supports the reviewed single-core FreeRTOS 11.1.0')
            config_data = config_path.read_bytes()
            config_text = config_data.decode('utf-8')
            plain = masked_source(config_text)
            macros = ('traceTASK_CREATE','traceTASK_DELETE','traceTASK_SWITCHED_IN',
                      'traceMOVED_TASK_TO_READY_STATE','traceTASK_DELAY','traceTASK_DELAY_UNTIL')
            if any(re.search(r'#\s*define\s+'+name+r'\b',plain) for name in macros):
                raise IntegrationError('Existing scheduler trace macros need explicit composition; they will not be replaced')
            cores = re.findall(r'#\s*define\s+configNUMBER_OF_CORES\s+([^\r\n]+)', plain)
            if cores and (len(cores) != 1 or cores[0].strip() != '1'):
                raise IntegrationError('Only single-core FreeRTOS is supported')
            for macro in ('configUSE_TRACE_FACILITY','INCLUDE_xTaskGetCurrentTaskHandle'):
                matches=list(re.finditer(r'(?m)^([ \t]*#[ \t]*define[ \t]+'+macro+r'[ \t]+)([^\r\n]+)',config_text))
                if len(matches)>1:
                    raise IntegrationError('Ambiguous conditional FreeRTOS configuration: '+macro)
                if matches:
                    match=matches[0]
                    if match[2].strip() not in ('0','1'):
                        raise IntegrationError('Nonliteral FreeRTOS setting requires explicit configuration: '+macro)
                    config_text=config_text[:match.start(2)]+'1'+config_text[match.end(2):]
            nl='\r\n' if b'\r\n' in config_data else '\n'
            ends=list(re.finditer(r'(?m)^[ \t]*#[ \t]*endif\b[^\r\n]*',config_text))
            include='#include "rtostwin_kernel_hooks.h"'+nl
            if ends and not config_text[ends[-1].end():].strip():
                config_text=config_text[:ends[-1].start()]+include+config_text[ends[-1].start():]
            else:
                config_text+=nl+include
            config_changes=config_text.encode('utf-8')
            values.update(sdk_profile='trace',sdk={'compiled_categories':3},
                          rtos={'kind':'freertos','version':'11.1.0','kernel_path':str(Path(options.kernel_root).resolve()),
                                'port_dir':str(Path(options.port_dir).resolve()),'config_dir':str(config_path.parent)})
        values.setdefault('sdk', {}).update(record_capacity=record_capacity, frame_bytes=frame_bytes)
        config = configure_project(ConfigureAnswers(root / '.rtostwin/rtostwin.toml', values))
        files, _, _ = render(config, resolve_hardware(config))
        changes = {'.rtostwin/' + name:content for name,content in files.items()}
        changes['.rtostwin/rtostwin.toml'] = configuration_toml(config).encode('utf-8')
        changes['.rtostwin/runtime.c'] = _runtime(f401, options)
        if tracing:
            predicate='app_rtostwin_in_isr' if f401 else _identifier(options.isr_callback,'Ordinary ISR context predicate callback')
            changes['.rtostwin/rtostwin_kernel_hooks.h']=f'''#ifndef RTOSTWIN_KERNEL_HOOKS_H
#define RTOSTWIN_KERNEL_HOOKS_H
#ifndef configUSE_TRACE_FACILITY
#define configUSE_TRACE_FACILITY 1
#endif
#ifndef INCLUDE_xTaskGetCurrentTaskHandle
#define INCLUDE_xTaskGetCurrentTaskHandle 1
#endif
#define RTOSTWIN_FREERTOS_TRACE_ENABLE 1
#ifdef __cplusplus
extern "C" {{
#endif
int {predicate}(void);
#ifdef __cplusplus
}}
#endif
#define RTOSTWIN_FREERTOS_IN_ISR() ({predicate}()!=0)
#include <rtostwin_freertos_trace.h>
#define traceTASK_CREATE(t) RTOSTWIN_TRACE_TASK_CREATE(t)
#define traceTASK_DELETE(t) RTOSTWIN_TRACE_TASK_DELETE(t)
#define traceTASK_SWITCHED_IN() RTOSTWIN_TRACE_TASK_SWITCHED_IN()
#define traceMOVED_TASK_TO_READY_STATE(t) RTOSTWIN_TRACE_TASK_READY(t)
#define traceTASK_DELAY() RTOSTWIN_TRACE_TASK_DELAY()
#define traceTASK_DELAY_UNTIL(t) RTOSTWIN_TRACE_TASK_DELAY()
#endif
'''.encode('utf-8')
            changes[config_path.relative_to(root).as_posix()]=config_changes
        changes['.rtostwin/rtostwin_integration.h'] = b'''#ifndef RTOSTWIN_INTEGRATION_H
#define RTOSTWIN_INTEGRATION_H
#include <rtostwin/rtostwin.h>
#ifdef __cplusplus
extern "C" {
#endif
extern volatile rtostwin_status_t rtostwin_integration_status;
rtostwin_status_t rtostwin_integration_init(void);
void rtostwin_integration_service(void);
#ifdef __cplusplus
}
#endif
#endif
'''
        generated_sources = ['rtostwin_hardware.c','runtime.c'] + [n for n in files if n.endswith('.c') and n != 'rtostwin_hardware.c']
        fragment = f'''# Generated RTOSTwin integration; compiler/optimization settings remain application-owned.
if(TARGET rtostwin)
  message(FATAL_ERROR "RTOSTwin already exists: use one matching integration")
endif()
set(RTOSTWIN_PROFILE {'trace' if tracing else 'minimal'} CACHE STRING "" FORCE)
set(RTOSTWIN_COMPILED_CATEGORIES {3 if tracing else 1} CACHE STRING "" FORCE)
set(RTOSTWIN_RECORD_CAPACITY {record_capacity} CACHE STRING "" FORCE)
set(RTOSTWIN_FRAME_BYTES {frame_bytes} CACHE STRING "" FORCE)
set(RTOSTWIN_BUILD_FREERTOS_ADAPTER {'ON' if tracing else 'OFF'} CACHE BOOL "" FORCE)
# Architecture metadata describes the selected application flags. It does not
# add or replace compiler flags supplied by the application's toolchain.
if(CMAKE_CROSSCOMPILING)
  set(RTOSTWIN_CPU {_cmake_literal(config.cpu)})
  set(RTOSTWIN_FLOAT_ABI {_cmake_literal(config.float_abi)})
  set(RTOSTWIN_FPU {_cmake_literal(config.fpu)})
endif()
'''
        if tracing:
            fragment+=f'''set(FREERTOS_KERNEL_PATH {_cmake_literal(Path(options.kernel_root).resolve())})
set(FREERTOS_PORT_DIR {_cmake_literal(Path(options.port_dir).resolve())})
set(FREERTOS_CONFIG_DIR {_cmake_literal(config_path.parent)})
'''
        fragment+=f'''
add_subdirectory({_cmake_literal(sdk / 'sdk')} "${{CMAKE_CURRENT_BINARY_DIR}}/rtostwin-sdk")
target_link_libraries({options.target} PRIVATE RTOSTwin::{'freertos' if tracing else 'rtostwin'})
target_include_directories({options.target} PRIVATE "${{CMAKE_CURRENT_LIST_DIR}}")
'''
        if tracing:
            fragment+=f'''if(NOT TARGET {options.kernel_target})
 message(FATAL_ERROR "Selected FreeRTOS kernel target does not exist")
endif()
target_link_libraries({options.kernel_target} PUBLIC RTOSTwin::rtostwin)
target_include_directories({options.kernel_target} PUBLIC "${{CMAKE_CURRENT_LIST_DIR}}" {_cmake_literal(sdk/'sdk/adapters/freertos/include')})
target_include_directories(rtostwin_freertos PRIVATE "${{CMAKE_CURRENT_LIST_DIR}}")
target_link_libraries(rtostwin_freertos PRIVATE "$<BUILD_INTERFACE:{options.kernel_target}>")
target_include_directories({options.target} PRIVATE {_cmake_literal(config_path.parent)} {_cmake_literal(Path(options.kernel_root)/'include')})
'''
        for name in generated_sources:
            fragment += f'target_sources({options.target} PRIVATE "${{CMAKE_CURRENT_LIST_DIR}}/{name}")\n'
        if f401:
            fragment += f'target_compile_definitions({options.target} PRIVATE STM32F401xE RTOSTWIN_DWT_AVAILABLE=1 RTOSTWIN_DEVICE_HEADER="stm32f4xx.h")\n'
        changes['.rtostwin/integration.cmake'] = fragment.encode('utf-8')
        nl = b'\r\n' if b'\r\n' in cmake_data else b'\n'
        changes['CMakeLists.txt'] = cmake_data + nl + b'include("${CMAKE_CURRENT_LIST_DIR}/.rtostwin/integration.cmake")' + nl
        changes[entry.relative_to(root).as_posix()] = instrument_source(entry.read_bytes(), init_after=options.init_after,
                service_function=options.service_function, init_function=options.init_function)
        metadata = {'integration_complete':True,'recipe':options.backend,'target':options.target,
                    'observations':'application events and supported FreeRTOS scheduler hooks' if tracing else 'application events only; kernel trace hooks are not enabled',
                    'heartbeat':options.heartbeat,'build_verified':False,'runtime_verified':False,
                    'resource_grants':list(options.resource_grants),
                    'limitations':['Actual clock, callback ownership, sleep behaviour, deadlines and runtime stream require target verification.',
                                   'Scheduler event rate may exceed transport bandwidth or service frequency; inspect device LOSS and sequence gaps.']}
        return make_plan(root, changes, metadata=metadata)
    except (ValueError, OSError, UnicodeError) as error:
        if isinstance(error, IntegrationError):
            raise
        raise IntegrationError(str(error)) from error


def verify_build(project_root, build_dir, *, cmake='cmake', target=None):
    reject_links(project_root)
    reject_links(build_dir)
    root = Path(project_root).resolve()
    directory = Path(build_dir).resolve()
    cache = directory / 'CMakeCache.txt'
    if not cache.is_file():
        raise IntegrationError('Select the existing configured application build directory; no toolchain is guessed')
    content = cache.read_text(encoding='utf-8')
    homes = re.findall(r'^CMAKE_HOME_DIRECTORY:INTERNAL=(.*)$', content, re.M)
    if len(homes) != 1 or Path(homes[0].strip()).resolve() != root:
        raise IntegrationError('Selected build directory belongs to a different application')
    args = [cmake, '--build', str(directory)]
    if target:
        args += ['--target', target]
    try:
        result = subprocess.run(args, capture_output=True, text=True, timeout=300, shell=False)
    except subprocess.TimeoutExpired as error:
        raise IntegrationError('Application build timed out after 300 seconds; runtime remains unverified') from error
    return {'build_verified':result.returncode==0,'runtime_verified':False,
            'returncode':result.returncode,'command':args,'stdout':result.stdout,'stderr':result.stderr}
