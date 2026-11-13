"""Guided construction and safe publication of a fresh project TOML file."""
from dataclasses import dataclass
import json
import math
import os
from pathlib import Path
import tempfile

from .config import ConfigError, ProjectConfig, project_from_mapping, validate_config
from .hardware import HardwareError, load_profile, resolve_hardware
from .paths import reject_links
from .resources import validate_resources

MAX_ANSWERS_BYTES = 128 * 1024
MAX_ANSWER_KEYS = {
    'project_name', 'source', 'target_profile', 'custom_device', 'custom_package', 'cpu',
    'clock', 'frequency_hz', 'resolution_ticks', 'runs_in_sleep', 'guard_frequency_hz',
    'max_guard_gap', 'clock_input_hz', 'transport', 'uart_input_hz', 'baud', 'irq_priority',
    'mode', 'sdk_profile', 'float_abi', 'fpu', 'toolchain_bin', 'cmake', 'ninja', 'sdk', 'rtos',
    'callbacks', 'reservations', 'grants', 'completion_mode',
}


class ConfigureError(ValueError):
    """Guided answers cannot form a valid, safely writable project."""


@dataclass(frozen=True)
class ConfigureAnswers:
    path: Path
    values: dict


def _json_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ConfigureError(f'duplicate JSON key: {key}')
        result[key] = value
    return result


def _reject_constant(value):
    raise ConfigureError(f'non-finite JSON number is not allowed: {value}')


def read_answers_json(path: Path) -> dict:
    try:
        reject_links(path)
        with Path(path).open('rb') as stream:
            content = stream.read(MAX_ANSWERS_BYTES + 1)
        if len(content) > MAX_ANSWERS_BYTES:
            raise ConfigureError('answers file exceeds 128 KiB')
        data = json.loads(content.decode('utf-8'), object_pairs_hook=_json_object,
                          parse_constant=_reject_constant)
    except ConfigureError:
        raise
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError) as error:
        raise ConfigureError(f'cannot read answers JSON: {error}') from error
    if type(data) is not dict or any(type(key) is not str for key in data):
        raise ConfigureError('answers JSON must contain one object with string keys')
    unknown = set(data) - MAX_ANSWER_KEYS
    if unknown:
        raise ConfigureError('unknown answer fields: ' + ', '.join(sorted(unknown)))
    return data


def _string(values, name, *, default=None, required=False):
    value = values.get(name, default)
    if required and (type(value) is not str or not value.strip()):
        raise ConfigureError(f'{name} is required')
    if value is not None and type(value) is not str:
        raise ConfigureError(f'{name} must be a string')
    return value


def _integer(values, name, default=None, required=False):
    value = values.get(name, default)
    if required and value is None:
        raise ConfigureError(f'{name} is required')
    if value is not None and type(value) is not int:
        raise ConfigureError(f'{name} must be an integer (not a boolean)')
    return value


def configure_project(answers: ConfigureAnswers) -> ProjectConfig:
    values = answers.values
    if type(values) is not dict or any(type(key) is not str for key in values):
        raise ConfigureError('answers must be an object with string keys')
    unknown = set(values) - MAX_ANSWER_KEYS
    if unknown:
        raise ConfigureError('unknown answer fields: ' + ', '.join(sorted(unknown)))

    output = Path(answers.path).absolute()
    project_name = _string(values, 'project_name', required=True)
    source = _string(values, 'source', default='.', required=True)
    profile_id = _string(values, 'target_profile', required=True)
    if profile_id not in ('stm32f401re', 'ti_mspm0g3507', 'custom'):
        raise ConfigureError('target_profile must select a reviewed profile or custom')
    profile = None if profile_id == 'custom' else load_profile(profile_id)
    if profile is None:
        device = _string(values, 'custom_device', required=True)
        package = _string(values, 'custom_package', required=True)
        cpu = _string(values, 'cpu', required=True)
        if cpu not in ('cortex-m0', 'cortex-m0plus', 'cortex-m3', 'cortex-m4', 'cortex-m7', 'cortex-m23', 'cortex-m33'):
            raise ConfigureError('custom cpu must be a recognized Cortex-M core')
    else:
        device, package, cpu = profile['device'], profile['package'], profile['cpu']

    clock_kind = _string(values, 'clock', required=True)
    clock_input = _integer(values, 'clock_input_hz')
    frequency = _integer(values, 'frequency_hz')
    callbacks = values.get('callbacks', {})
    if type(callbacks) is not dict or any(type(k) is not str for k in callbacks):
        raise ConfigureError('callbacks must be an object')
    if set(callbacks) - {'lock', 'unlock', 'guard', 'time', 'counter', 'tx', 'submit', 'context'}:
        raise ConfigureError('callbacks contains an unsupported callback name')
    callback_values = dict(callbacks)
    callback_values.setdefault('lock', 'app_lock')
    callback_values.setdefault('unlock', 'app_unlock')
    hardware_clock = {'kind': clock_kind, 'backend_version': 1}
    recorder = {'version': 1, 'resolution_ticks': _integer(values, 'resolution_ticks', 1),
                'runs_in_sleep': values.get('runs_in_sleep', False)}
    if type(recorder['runs_in_sleep']) is not bool:
        raise ConfigureError('runs_in_sleep must be a boolean')
    if clock_kind == 'application':
        if frequency is None:
            raise ConfigureError('frequency_hz is required when the application supplies the clock')
        hardware_clock['application'] = {'time_callback': callback_values.get('time', 'app_time_now')}
        recorder['frequency_hz'] = frequency
    elif clock_kind == 'dwt':
        if profile_id != 'stm32f401re':
            raise ConfigureError('DWT selection is available only for the reviewed STM32F401RE profile')
        clock_input = clock_input or profile['clocks']['dwt']['max_input_hz']
        frequency = clock_input if frequency is None else frequency
        hardware_clock['dwt'] = {'input_hz': clock_input,
                                  'guard_callback': callback_values.get('guard', 'app_guard')}
        recorder.update(frequency_hz=frequency,
                        guard_frequency_hz=_integer(values, 'guard_frequency_hz', 1000),
                        max_guard_gap=_integer(values, 'max_guard_gap', 1000))
    elif clock_kind == 'timer32':
        if profile_id != 'ti_mspm0g3507':
            raise ConfigureError('TIMG12 selection is available only for the reviewed MSPM0G3507 profile')
        capability = profile['clocks']['timer32']
        clock_input = clock_input or 32_000_000
        divisor = capability['divider'] * (capability['prescaler'] + 1)
        frequency = clock_input // divisor if frequency is None and clock_input % divisor == 0 else frequency
        if frequency is None:
            raise ConfigureError('clock_input_hz must produce an integer TIMG12 counter frequency')
        hardware_clock['timer32'] = {'instance': capability['instance'], 'input_hz': clock_input,
                                     'divider': capability['divider'], 'prescaler': capability['prescaler'],
                                     'width': capability['width'],
                                     'counter_callback': callback_values.get('counter', 'app_counter32'),
                                     'guard_callback': callback_values.get('guard', 'app_guard')}
        recorder.update(frequency_hz=frequency,
                        guard_frequency_hz=_integer(values, 'guard_frequency_hz', 1000),
                        max_guard_gap=_integer(values, 'max_guard_gap', 1000))
    else:
        raise ConfigureError('clock must be application, dwt or timer32')

    transport_kind = _string(values, 'transport', required=True)
    hardware_transport = {'kind': transport_kind, 'backend_version': 1}
    if transport_kind == 'application':
        hardware_transport['application'] = {'tx_callback': callback_values.get('tx', 'app_tx_start')}
    elif transport_kind == 'application_uplink':
        hardware_transport['application_uplink'] = {
            'submit_callback': callback_values.get('submit', 'app_submit'),
            'completion_mode': _string(values, 'completion_mode', default='copy'),
            'context': callback_values.get('context', 'app_transport_context')}
    elif transport_kind == 'stm32f4_uart_dma':
        if profile_id != 'stm32f401re' or profile['uart_dma'] is None:
            raise ConfigureError('STM32F4 UART DMA is only available for the reviewed F401 profile')
        route = profile['uart_dma']
        hardware_transport['stm32f4_uart_dma'] = {
            **route, 'input_hz': _integer(values, 'uart_input_hz', route['max_input_hz']),
            'baud': _integer(values, 'baud', 921600), 'word_bits': 8, 'parity': 'none',
            'stop_bits': 1, 'irq_priority': _integer(values, 'irq_priority', 6)}
        hardware_transport['stm32f4_uart_dma'].pop('max_input_hz')
    else:
        raise ConfigureError('transport must be application, application_uplink or stm32f4_uart_dma')

    mode = _string(values, 'mode', default='application')
    if mode not in ('application', 'owned'):
        raise ConfigureError('mode must be application or owned')
    hardware = {'version': 1, 'mode': mode,
                'callbacks': {'lock': callback_values['lock'], 'unlock': callback_values['unlock']},
                'clock': hardware_clock, 'transport': hardware_transport,
                'reservations': values.get('reservations', []), 'grants': values.get('grants', [])}
    if type(hardware['reservations']) is not list or type(hardware['grants']) is not list:
        raise ConfigureError('reservations and grants must be arrays')

    sdk_profile = _string(values, 'sdk_profile', default='minimal')
    sdk = values.get('sdk', {})
    rtos = values.get('rtos', {'kind': 'none'})
    if type(sdk) is not dict or type(rtos) is not dict:
        raise ConfigureError('sdk and rtos answers must be objects')
    raw = {'schema_version': 1,
           'project': {'name': project_name, 'source': source},
           'build': {'cpu': cpu, 'profile': sdk_profile,
                     'float_abi': _string(values, 'float_abi', default='soft'),
                     'fpu': _string(values, 'fpu', default='')},
           'sdk': dict(sdk), 'rtos': dict(rtos),
           'target': {'version': 1, 'profile': profile_id, 'profile_version': 1,
                      'device': device, 'package': package},
           'recorder': recorder, 'hardware': hardware}
    for key in ('toolchain_bin', 'cmake', 'ninja'):
        value = values.get(key)
        if value is not None:
            if type(value) is not str:
                raise ConfigureError(f'{key} must be a string')
            raw['build'][key] = value
    if profile_id == 'custom' and (clock_kind != 'application' or transport_kind not in ('application', 'application_uplink')):
        raise ConfigureError('custom targets require application clock and application/uplink transport')
    try:
        config = project_from_mapping(raw, output)
        report = validate_config(config)
        if not report.ok:
            raise ConfigureError('; '.join(report.errors))
        model = resolve_hardware(config)
        if mode == 'owned':
            target_profile = model.definition.target['profile']
            clock_selection = model.definition.hardware['clock']['kind']
            transport_selection = model.definition.hardware['transport']['kind']
            supported_owned = (
                target_profile == 'stm32f401re' and clock_selection == 'dwt' and
                transport_selection == 'stm32f4_uart_dma'
            ) or (
                target_profile == 'ti_mspm0g3507' and clock_selection == 'timer32' and
                model.definition.hardware['clock']['timer32']['input_hz'] == 32_000_000 and
                model.definition.recorder['frequency_hz'] == 4_000_000 and
                transport_selection in ('application', 'application_uplink')
            )
            if not supported_owned:
                raise ConfigureError('owned mode requires the reviewed F401 DWT/UART or MSPM0 32 MHz BUSCLK/TIMG12 selection')
        resource_report = validate_resources(model)
        if not resource_report.ok:
            raise ConfigureError('; '.join(resource_report.errors))
    except (ConfigError, HardwareError) as error:
        raise ConfigureError(str(error)) from error
    return config


def _toml_string(value):
    if type(value) is not str:
        raise ConfigureError('TOML string values must be strings')
    return json.dumps(value, ensure_ascii=False)


def _toml_value(value):
    if type(value) is str:
        return _toml_string(value)
    if type(value) is bool:
        return 'true' if value else 'false'
    if type(value) is int:
        return str(value)
    if type(value) is float and math.isfinite(value):
        return repr(value)
    if type(value) is list and all(type(item) is not dict for item in value):
        return '[' + ', '.join(_toml_value(item) for item in value) + ']'
    raise ConfigureError(f'unsupported TOML value type: {type(value).__name__}')


def _toml_table(data, path=()):
    lines = []
    scalar = [(key, value) for key, value in data.items()
              if type(value) is not dict and not (type(value) is list and value and type(value[0]) is dict)]
    for key, value in scalar:
        if type(key) is not str or not key or any(c not in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-' for c in key):
            raise ConfigureError('invalid TOML key')
        lines.append(f'{key} = {_toml_value(value)}')
    for key, value in data.items():
        if type(value) is dict:
            lines.append('')
            lines.append('[' + '.'.join((*path, key)) + ']')
            lines.extend(_toml_table(value, (*path, key)))
        elif type(value) is list and value and type(value[0]) is dict:
            if not all(type(entry) is dict for entry in value):
                raise ConfigureError(f'{key} must not mix TOML table and scalar array values')
            for entry in value:
                lines.append('')
                lines.append('[[' + '.'.join((*path, key)) + ']]')
                lines.extend(_toml_table(entry, (*path, key)))
    return lines


def configuration_toml(config: ProjectConfig) -> str:
    raw = config.normalized()
    raw['project'] = {'name': config.name, 'source': str(config.source)}
    raw['build'] = {'cpu': config.cpu, 'profile': config.profile,
                    'float_abi': config.float_abi, 'fpu': config.fpu,
                    'cmake': config.cmake, 'ninja': config.ninja}
    if config.toolchain_bin is not None:
        raw['build']['toolchain_bin'] = str(config.toolchain_bin)
    raw['rtos'] = {'kind': config.rtos_kind, 'version': config.rtos_version}
    for key in ('kernel_path', 'port_dir', 'config_dir'):
        value = getattr(config, key)
        if value is not None:
            raw['rtos'][key] = str(value)
    sections = ['schema_version = 1']
    for key in ('project', 'build', 'sdk', 'rtos', 'target', 'recorder', 'hardware'):
        if key in raw:
            sections.append('')
            sections.append(f'[{key}]')
            sections.extend(_toml_table(raw[key], (key,)))
    return '\n'.join(sections).rstrip() + '\n'


def write_configuration(config: ProjectConfig, output: Path, *, replace=False) -> None:
    target = Path(output).absolute()
    if target.suffix.lower() != '.toml':
        raise ConfigureError('configuration output must use the .toml extension')
    try:
        reject_links(target)
        target.parent.mkdir(parents=True, exist_ok=True)
        reject_links(target)
        content = configuration_toml(config).encode('utf-8')
        if not replace:
            descriptor = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(descriptor, 'wb') as stream:
                stream.write(content)
                stream.flush()
                os.fsync(stream.fileno())
            return
        if target.exists() and not target.is_file():
            raise ConfigureError('replace target must be a regular file')
        descriptor, temporary = tempfile.mkstemp(prefix='.rtostwin-config-', suffix='.tmp', dir=target.parent)
        try:
            with os.fdopen(descriptor, 'wb') as stream:
                stream.write(content)
                stream.flush()
                os.fsync(stream.fileno())
            reject_links(target)
            os.replace(temporary, target)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)
    except FileExistsError as error:
        raise ConfigureError(f'configuration already exists: {target}; pass --replace explicitly to replace it') from error
    except (OSError, ValueError) as error:
        if isinstance(error, ConfigureError):
            raise
        raise ConfigureError(str(error)) from error


def collect_interactive_answers(path: Path, input_fn=input, output_fn=print) -> ConfigureAnswers:
    def ask(label, default=None, choices=None):
        suffix = f' [{default}]' if default is not None else ''
        if choices:
            suffix += ' (' + '/'.join(choices) + ')'
        value = input_fn(label + suffix + ': ').strip()
        value = value or (str(default) if default is not None else '')
        if choices and value not in choices:
            raise ConfigureError(f'{label}: choose one of {", ".join(choices)}')
        return value

    output_fn('Create a new RTOSTwin project configuration. Application owns clocks and interrupts by default.')
    name = ask('Project name', 'RTOSTwin application')
    source = ask('RTOSTwin SDK source directory (not your application)', '.')
    target = ask('Target profile', choices=('stm32f401re', 'ti_mspm0g3507', 'custom'))
    profile = load_profile(target) if target in ('stm32f401re', 'ti_mspm0g3507') else None
    values = {'project_name': name, 'source': source, 'target_profile': target,
              'mode': ask('Hardware ownership', 'application', ('application', 'owned')),
              'sdk_profile': ask('SDK profile', 'minimal', ('disabled', 'minimal', 'health', 'trace', 'flight')),
              'float_abi': ask('Floating-point ABI', 'soft', ('soft', 'softfp', 'hard'))}
    if target == 'custom':
        values.update(custom_device=ask('Device name'), custom_package=ask('Package'),
                      cpu=ask('Cortex-M core', choices=('cortex-m0', 'cortex-m0plus', 'cortex-m3', 'cortex-m4', 'cortex-m7', 'cortex-m23', 'cortex-m33')))
    if values['float_abi'] != 'soft':
        cpu = values.get('cpu', profile['cpu'] if profile else '')
        allowed_fpus = {'cortex-m4': ('fpv4-sp-d16',), 'cortex-m7': ('fpv5-d16', 'fpv5-sp-d16'),
                        'cortex-m33': ('fpv5-sp-d16',)}
        choices = allowed_fpus.get(cpu, ())
        if not choices:
            raise ConfigureError(f'{cpu} has no reviewed FPU for {values["float_abi"]}')
        values['fpu'] = ask('FPU', choices=choices)
    clock_choices = ('application', 'dwt') if target == 'stm32f401re' else ('application', 'timer32') if target == 'ti_mspm0g3507' else ('application',)
    clock = ask('Clock backend', choices=clock_choices)
    values['clock'] = clock
    values['frequency_hz'] = int(ask('Counter frequency in Hz', 84_000_000 if clock == 'dwt' else 4_000_000 if clock == 'timer32' else None))
    if clock in ('dwt', 'timer32'):
        values['clock_input_hz'] = int(ask('Clock source frequency in Hz', 84_000_000 if clock == 'dwt' else 32_000_000))
        values['callbacks'] = {'lock': ask('Saved-state lock callback', 'app_lock'),
                               'unlock': ask('Saved-state unlock callback', 'app_unlock'),
                               'guard': ask('Service guard callback', 'app_guard')}
        if clock == 'timer32':
            values['callbacks']['counter'] = ask('32-bit counter callback', 'app_counter32')
    else:
        values['callbacks'] = {'lock': ask('Saved-state lock callback', 'app_lock'),
                               'unlock': ask('Saved-state unlock callback', 'app_unlock'),
                               'time': ask('64-bit time callback', 'app_time_now')}
    transport_choices = ('application', 'application_uplink', 'stm32f4_uart_dma') if target == 'stm32f401re' else ('application', 'application_uplink')
    transport = ask('Transport backend', choices=transport_choices)
    values['transport'] = transport
    if transport == 'stm32f4_uart_dma':
        values['uart_input_hz'] = int(ask('USART2 APB1 input frequency', 42_000_000))
        values['baud'] = int(ask('USART2 baud rate', 921600))
        values['callbacks'].update(lock=values['callbacks']['lock'], unlock=values['callbacks']['unlock'])
    elif transport == 'application_uplink':
        values['callbacks'].update(submit=ask('Application submit callback', 'app_submit'),
                                   context=ask('Application transport context symbol', 'app_transport_context'))
        values['completion_mode'] = ask('Submit ownership mode', 'copy', ('copy', 'deferred'))
    else:
        values['callbacks']['tx'] = ask('Application TX callback', 'app_tx_start')
    values['callbacks']['lock'] = values['callbacks'].get('lock', 'app_lock')
    values['callbacks']['unlock'] = values['callbacks'].get('unlock', 'app_unlock')
    if values['mode'] == 'owned':
        preview_values = dict(values, mode='application')
        model = resolve_hardware(configure_project(ConfigureAnswers(Path(path), preview_values)))
        grants = []
        output_fn('Owned mode reserves these exact resources: ' + ', '.join(model.required_resources))
        for resource in model.required_resources:
            supplied = input_fn(f'Type {resource} exactly to grant it: ').strip()
            if supplied != resource:
                raise ConfigureError(f'owned initialization requires an explicit grant for {resource}')
            grants.append(resource)
        values['grants'] = grants
    return ConfigureAnswers(Path(path), values)
