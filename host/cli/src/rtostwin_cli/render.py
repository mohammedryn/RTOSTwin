"""Deterministic application-binding rendering, with no hardware initialization."""
from pathlib import Path
from string import Template
import hashlib
from .hardware import catalog_root
from .paths import reject_links


def sha(data):
    return hashlib.sha256(data).hexdigest()


def render(config, model):
    hw = model.definition.hardware
    clock = hw['clock']['kind']; transport = hw['transport']['kind']
    callbacks = hw['callbacks']
    names = [callbacks['lock'], callbacks['unlock']]
    declarations = [f"uint32_t {names[0]}(void);", f"void {names[1]}(uint32_t saved_state);"]
    definitions = [f"uint32_t rtostwin_port_lock(void) {{ return {names[0]}(); }}",
                   f"void rtostwin_port_unlock(uint32_t saved) {{ {names[1]}(saved); }}"]
    includes = []
    selected = []
    c = hw['clock'][clock]
    if clock == 'application':
        names.append(c['time_callback']); declarations.append(f"uint64_t {names[-1]}(void);")
        definitions.append(f"uint64_t rtostwin_port_time_now(void) {{ return {names[-1]}(); }}")
    else:
        includes.append('#include <rtostwin/cortex_m_clock.h>')
        names.append(c['guard_callback']); declarations.append(f"uint64_t {names[-1]}(void);")
        definitions.append(f"uint64_t rtostwin_application_service_guard(void) {{ return {names[-1]}(); }}")
        if clock == 'timer32':
            names.append(c['counter_callback']); declarations.append(f"uint32_t {names[-1]}(void);")
            definitions.append(f"uint32_t rtostwin_application_counter32(void) {{ return {names[-1]}(); }}")
        selected.append('sdk/ports/cortex_m/clock_' + ('timer' if clock == 'timer32' else 'dwt') + '.c')
    t = hw['transport'][transport]
    if transport == 'application':
        names.append(t['tx_callback']); declarations.append(f"rtostwin_status_t {names[-1]}(const uint8_t *data, size_t length);")
        tx = names[-1]
    elif transport == 'application_uplink':
        includes.append('#include <rtostwin/uplink.h>')
        names.extend((t['submit_callback'], t['context']))
        declarations.extend([f"rtostwin_status_t {names[-2]}(void *context, const uint8_t *data, uint16_t length, uint32_t token);", f"extern void *{names[-1]};", 'rtostwin_status_t rtostwin_generated_uplink_init(void);'])
        mode = 'RTOSTWIN_UPLINK_' + t['completion_mode'].upper()
        definitions.append(f"rtostwin_status_t rtostwin_generated_uplink_init(void) {{ rtostwin_uplink_config_t c = RTOSTWIN_UPLINK_CONFIG_INIT; c.submit = {names[-2]}; c.context = {names[-1]}; c.completion_mode = {mode}; return rtostwin_uplink_configure(&c); }}")
        tx = 'rtostwin_uplink_tx_start'; selected.append('sdk/ports/application/uplink.c')
    else:
        includes.append('#include <rtostwin/stm32f4_uart_dma.h>')
        tx = 'rtostwin_stm32f4_uart_dma_tx_start'; selected.append('sdk/ports/stm32f4/uart_dma.c')
    definitions.append(f"rtostwin_status_t rtostwin_port_tx_start(const uint8_t *data, size_t length) {{ return {tx}(data, length); }}")
    if len(set(names)) != len(names) or any(n.startswith('rtostwin_') or n == 'main' for n in names):
        raise ValueError('callback names must be distinct and may not collide with SDK or generated names')
    reject_links(Path(__file__))
    root = catalog_root()/'templates/application'
    templates = {}
    for name in ('hardware.h.tmpl', 'hardware.c.tmpl'):
        path = root/name
        reject_links(path)
        templates[name] = path.read_bytes()
    def fill(name, **values):
        return Template(templates[name].decode('utf-8')).substitute(**values).replace('\r\n', '\n').encode('utf-8')
    files = {'rtostwin_hardware.h': fill('hardware.h.tmpl', declarations='\n'.join(declarations)),
             'rtostwin_hardware.c': fill('hardware.c.tmpl', includes='\n'.join(includes), definitions='\n'.join(definitions))}
    sources = {}
    for path in selected:
        src = config.source/path
        reject_links(src)
        if not src.is_file(): raise ValueError(f'missing selected source: {path}')
        data = src.read_bytes(); sources[path] = sha(data)
        files[Path(path).name] = data.replace(b'\r\n', b'\n')
    values = {'PROFILE': {'minimal':0,'disabled':1,'trace':2,'health':3,'flight':4}[config.profile],
              'RECORD_CAPACITY':config.record_capacity,'FRAME_BYTES':config.frame_bytes,
              'COMPILED_CATEGORIES':config.compiled_categories,'OBJECT_CAPACITY':config.object_capacity,
              'STATIC_WORKER':config.static_worker,'PANIC_CAPTURE':config.panic_capture,
              'RETAIN_HISTORY':config.retain_history,'RETAIN_HISTORY_CAPACITY':config.history_capacity}
    files['rtostwin_project_config.h'] = ('#ifndef RTOSTWIN_PROJECT_CONFIG_H\n#define RTOSTWIN_PROJECT_CONFIG_H\n' + ''.join(f'#define RTOSTWIN_{k} {v}u\n' for k,v in values.items()) + '#endif\n').encode()
    ownership_note = ('Application owns peripheral initialization, clocks, interrupts and transport service.'
                      if hw['mode'] == 'application' else
                      'Explicit generated initialization owns only the granted reviewed peripherals; application owns startup, system clock, vectors and remaining callbacks.')
    report = ['# Generated integration', '', ownership_note,
              'Include rtostwin_hardware.h in callback definitions so incompatible prototypes fail compilation.',
              'Compile rtostwin_hardware.c and only these copied backend sources: ' + (', '.join(Path(p).name for p in selected) or 'none') + '.',
              'Force-include rtostwin_project_config.h for every SDK and application translation unit; match the installed SDK package build configuration. Supply vendor include paths and defines.',
              'Locks must restore the saved interrupt mask. Ordinary task/IRQ only; no NMI or fault recording.',
              'TX OK owns the immutable span until exactly one completion; failures accept nothing.',
              'Service transport periodically from the caller; no task is created.',
              'Clock frequency, guard interval, sleep and live peripheral state require application verification.',
              'For 32-bit clocks initialize the selected clock explicitly, sample within the guard interval, and handle frequency/sleep discontinuities.',
              'For DWT define RTOSTWIN_DWT_AVAILABLE=1 and RTOSTWIN_DEVICE_HEADER to the pinned CMSIS device header.',
              'For UART DMA initialize its SDK state after application peripheral setup; forward DMA and UART IRQs and call service periodically.',
              'For uplink call rtostwin_generated_uplink_init before use. Copy mode copies before OK; deferred mode must complete the exact token after all reads stop.',
              '', 'Selected resources: ' + (', '.join(model.required_resources) or 'application-defined'),
              'Static checks do not establish physical operation.', '']
    files['INTEGRATION.md'] = '\n'.join(report).encode()
    if hw['mode'] == 'owned':
        target = model.definition.target['profile']
        if target not in ('stm32f401re', 'ti_mspm0g3507'):
            raise ValueError('owned initialization requires an exact reviewed reference profile')
        owned_root = root.parent/'owned'/('stm32f4' if target == 'stm32f401re' else 'ti_mspm0')
        reject_links(owned_root)
        for name in ('owned_init.h.tmpl', 'owned_init.c.tmpl'):
            path = owned_root/name
            reject_links(path)
            templates[name] = path.read_bytes()
        clock_data = hw['clock'][clock]
        if target == 'stm32f401re':
            if clock != 'dwt' or transport != 'stm32f4_uart_dma':
                raise ValueError('F401 owned initialization requires DWT and the reviewed USART2 DMA backend')
            transport_data = hw['transport'][transport]
            owned_values = {'guard_gap': clock_data.get('max_guard_gap', model.definition.recorder['max_guard_gap']),
                            'uart_hz': transport_data['input_hz'], 'dwt_hz': clock_data['input_hz'],
                            'baud': transport_data['baud'],
                            'irq_priority': transport_data['irq_priority']}
        else:
            if clock != 'timer32' or transport not in ('application', 'application_uplink'):
                raise ValueError('MSPM0 owned initialization supports TIMG12 with application-owned transport')
            if clock_data['input_hz'] != 32_000_000 or model.definition.recorder['frequency_hz'] != 4_000_000:
                raise ValueError('MSPM0 owned initialization requires the reviewed 32 MHz BUSCLK / 8 TIMG12 configuration')
            owned_values = {'guard_gap': model.definition.recorder['max_guard_gap']}
        files['rtostwin_owned_init.h'] = fill('owned_init.h.tmpl')
        files['rtostwin_owned_init.c'] = Template(templates['owned_init.c.tmpl'].decode('utf-8')).substitute(
            **owned_values).replace('\r\n', '\n').encode('utf-8')
        files['INTEGRATION.md'] += (
            b'\n\nThis project selected explicit owned initialization. Include and compile '
            b'rtostwin_owned_init.c. Call rtostwin_generated_owned_init() after the '
            b'application establishes its reviewed clock and before SDK recording starts. '
            b'The function does not install vectors, change the system clock or take over '
            b'SysTick. Application code must forward the documented backend IRQs and '
            b'provide any application-owned transport callbacks. Static checks do not '
            b'prove live hardware state or board operation.\n')
    return files, {name:sha(data) for name,data in templates.items()}, sources
