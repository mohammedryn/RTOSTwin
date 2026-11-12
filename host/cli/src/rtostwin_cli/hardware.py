"""Strict schema-1 hardware selections and narrow, cited device capabilities.

Static consistency is distinct from application assertions and live measurements.
No configuration parser, catalog or template belongs in the target archive.
"""
from copy import deepcopy
from dataclasses import dataclass
import json
from pathlib import Path
import re
import site
import sysconfig


class HardwareError(ValueError):
    pass


@dataclass(frozen=True)
class CoverageCheck:
    field: str
    status: str
    detail: str
    source: str = ''


@dataclass(frozen=True)
class HardwareDefinition:
    target: dict
    recorder: dict
    hardware: dict

    def normalized(self):
        return deepcopy({'target': self.target, 'recorder': self.recorder, 'hardware': self.hardware})


@dataclass(frozen=True)
class HardwareModel:
    definition: HardwareDefinition
    profile: dict | None
    required_resources: tuple[str, ...]
    checks: tuple[CoverageCheck, ...]


_KEYWORDS = set('auto break case char const continue default do double else enum extern float for goto if inline int long register restrict return short signed sizeof static struct switch typedef union unsigned void volatile while _Bool _Complex _Imaginary'.split())


def _fields(data, path, required, optional=()):
    if type(data) is not dict:
        raise HardwareError(f'{path}: must be a table')
    unknown = set(data) - set(required) - set(optional)
    missing = set(required) - set(data)
    if unknown:
        raise HardwareError(f'{path}: unknown fields: {", ".join(sorted(unknown))}')
    if missing:
        raise HardwareError(f'{path}: missing fields: {", ".join(sorted(missing))}')
    return data


def _integer(value, path, low=1, high=0xffffffff):
    if type(value) is not int or not low <= value <= high:
        raise HardwareError(f'{path}: must be an integer in {low}..{high}')


def _text(value, path):
    if type(value) is not str or not 1 <= len(value) <= 128 or any(ord(c) < 32 or ord(c) > 126 for c in value):
        raise HardwareError(f'{path}: must be 1..128 printable ASCII characters')


def _callback(value, path):
    if type(value) is not str or len(value) > 96 or not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]*', value) or value in _KEYWORDS:
        raise HardwareError(f'{path}: must be a non-reserved C identifier')


def _version(data, path):
    if type(data.get('version')) is not int or data['version'] != 1:
        raise HardwareError(f'{path}.version: supported version is integer 1')


def _backend(data, path, kinds):
    if type(data) is not dict or type(data.get('kind')) is not str or data['kind'] not in kinds:
        raise HardwareError(f'{path}.kind: choose {", ".join(kinds)}')
    kind = data['kind']
    _fields(data, path, ('kind', 'backend_version', kind))
    if type(data['backend_version']) is not int or data['backend_version'] != 1:
        raise HardwareError(f'{path}.backend_version: supported backend version is integer 1')
    return kind, data[kind]


def parse_hardware_sections(raw):
    if type(raw) is not dict:
        raise HardwareError('configuration: must be a table')
    present = set(raw).intersection(('target', 'recorder', 'hardware'))
    if not present:
        return None
    if present != {'target', 'recorder', 'hardware'}:
        raise HardwareError('target, recorder and hardware must be supplied together')
    target = _fields(raw['target'], 'target', ('version', 'profile', 'profile_version', 'device', 'package'), ('board',))
    recorder = _fields(raw['recorder'], 'recorder', ('version', 'frequency_hz', 'resolution_ticks', 'runs_in_sleep'),
                       ('guard_frequency_hz', 'max_guard_gap'))
    hardware = deepcopy(_fields(raw['hardware'], 'hardware', ('version', 'callbacks', 'clock', 'transport'),
                       ('mode', 'reservations', 'grants')))
    hardware.setdefault('mode', 'application')
    for name, section in (('target', target), ('recorder', recorder), ('hardware', hardware)):
        _version(section, name)
    for name in ('profile', 'device', 'package', 'board'):
        if name in target: _text(target[name], 'target.'+name)
    if type(target['profile_version']) is not int or target['profile_version'] != 1:
        raise HardwareError('target.profile_version: supported version is integer 1')
    for name in ('frequency_hz', 'resolution_ticks', 'guard_frequency_hz', 'max_guard_gap'):
        if name in recorder: _integer(recorder[name], 'recorder.'+name)
    if type(recorder['runs_in_sleep']) is not bool:
        raise HardwareError('recorder.runs_in_sleep: must be a boolean')
    if hardware['mode'] not in ('application', 'owned'):
        raise HardwareError('hardware.mode: choose application or owned')
    callbacks = _fields(hardware['callbacks'], 'hardware.callbacks', ('lock', 'unlock'))
    for name, value in callbacks.items(): _callback(value, 'hardware.callbacks.'+name)
    if callbacks['lock'] == callbacks['unlock']:
        raise HardwareError('hardware.callbacks.unlock: lock and unlock require distinct functions')
    kind, clock = _backend(hardware['clock'], 'hardware.clock', ('application', 'dwt', 'timer32'))
    if kind == 'application':
        _fields(clock, 'hardware.clock.application', ('time_callback',))
        _callback(clock['time_callback'], 'hardware.clock.application.time_callback')
    else:
        required = ('input_hz', 'guard_callback') if kind == 'dwt' else (
            'instance', 'input_hz', 'divider', 'prescaler', 'width', 'counter_callback', 'guard_callback')
        _fields(clock, 'hardware.clock.'+kind, required)
        for name in required:
            if name.endswith('_callback'): _callback(clock[name], 'hardware.clock.'+kind+'.'+name)
            elif name == 'instance': _text(clock[name], 'hardware.clock.timer32.instance')
            else: _integer(clock[name], 'hardware.clock.'+kind+'.'+name, 0 if name == 'prescaler' else 1)
        if not {'guard_frequency_hz', 'max_guard_gap'} <= set(recorder):
            raise HardwareError('recorder.guard_frequency_hz and max_guard_gap: required for a 32-bit clock')
        if recorder['max_guard_gap'] * recorder['frequency_hz'] >= recorder['guard_frequency_hz'] * 2**32:
            raise HardwareError('recorder.max_guard_gap: guard interval must be shorter than one counter wrap')
        if recorder['resolution_ticks'] != 1:
            raise HardwareError('recorder.resolution_ticks: these counter backends require 1')
    kind, transport = _backend(hardware['transport'], 'hardware.transport',
                                ('application', 'application_uplink', 'stm32f4_uart_dma'))
    path = 'hardware.transport.'+kind
    if kind == 'application':
        _fields(transport, path, ('tx_callback',)); _callback(transport['tx_callback'], path+'.tx_callback')
    elif kind == 'application_uplink':
        _fields(transport, path, ('submit_callback', 'completion_mode', 'context'))
        _callback(transport['submit_callback'], path+'.submit_callback')
        _callback(transport['context'], path+'.context')
        if transport['completion_mode'] not in ('copy', 'deferred'):
            raise HardwareError(path+'.completion_mode: choose copy or deferred')
    else:
        names = ('instance', 'tx_pin', 'tx_function', 'alternate_function', 'input_hz', 'baud',
                 'word_bits', 'parity', 'stop_bits', 'dma_controller', 'dma_stream', 'dma_channel', 'dma_memory', 'irq_priority')
        _fields(transport, path, names)
        for name in names:
            if name in ('alternate_function', 'input_hz', 'baud', 'word_bits', 'stop_bits', 'dma_stream', 'dma_channel', 'irq_priority'):
                _integer(transport[name], path+'.'+name, 0, 0xffffffff)
            else: _text(transport[name], path+'.'+name)
        if not 1 <= transport['baud'] <= transport['input_hz'] // 16:
            raise HardwareError(path+'.baud: outside the reviewed oversampling-16 clock range')
    for name in ('reservations', 'grants'):
        if name in hardware and (type(hardware[name]) is not list or len(hardware[name]) > 128):
            raise HardwareError('hardware.'+name+': must be an array of at most 128 entries')
    grants = hardware.get('grants', [])
    if any(type(g) is not str for g in grants) or len(set(grants)) != len(grants):
        raise HardwareError('hardware.grants: require unique resource strings')
    result = HardwareDefinition(deepcopy(target), deepcopy(recorder), deepcopy(hardware))
    result.hardware.setdefault('reservations', [])
    result.hardware.setdefault('grants', [])
    return result


def catalog_root():
    source = Path(__file__).resolve().parents[4]/'hardware'
    if source.is_dir(): return source
    # Select the data directory belonging to the imported package, not an
    # unrelated user installation that may shadow a virtual environment.
    user_site = site.getusersitepackages()
    if site.ENABLE_USER_SITE and Path(__file__).resolve().is_relative_to(Path(user_site).resolve()):
        return Path(site.getuserbase())/'share/rtostwin/hardware'
    return Path(sysconfig.get_path('data'))/'share/rtostwin/hardware'


def load_profile(name, catalog=None):
    if name not in ('stm32f401re', 'ti_mspm0g3507'):
        raise HardwareError('target.profile: no reviewed profile; select custom with application bindings')
    try:
        from .paths import reject_links
        reject_links(Path(__file__))
        path = Path(catalog or catalog_root())/'profiles'/name/'profile.json'
        reject_links(path)
        with path.open('rb') as source: data = source.read(65537)
        if len(data) > 65536: raise ValueError('profile exceeds 64 KiB')
        profile = json.loads(data)
        _fields(profile, 'profile', ('schema_version', 'id', 'version', 'device', 'package', 'cpu', 'clocks',
                                     'uart_dma', 'provenance', 'coverage'))
        if (type(profile['schema_version']) is not int or profile['schema_version'] != 1 or profile['id'] != name or
                type(profile['version']) is not int or profile['version'] != 1 or
                type(profile['provenance']) is not list or not profile['provenance']):
            raise ValueError('unsupported profile identity/version or absent provenance')
        for field in ('id', 'device', 'package', 'cpu'):
            _text(profile[field], 'profile.'+field)
        if type(profile['coverage']) is not str or not 1 <= len(profile['coverage']) <= 1024:
            raise ValueError('invalid profile coverage text')
        _fields(profile['clocks'], 'profile.clocks', (), ('dwt', 'timer32'))
        for kind, clock in profile['clocks'].items():
            fields = ('max_input_hz',) if kind == 'dwt' else ('instance', 'divider', 'prescaler', 'width', 'max_input_hz')
            _fields(clock, 'profile.clocks.'+kind, fields)
            for field, value in clock.items():
                if field == 'instance': _text(value, 'profile.clocks.'+kind+'.'+field)
                else: _integer(value, 'profile.clocks.'+kind+'.'+field, 0 if field == 'prescaler' else 1)
        if profile['uart_dma'] is not None:
            _fields(profile['uart_dma'], 'profile.uart_dma', ('instance', 'tx_pin', 'tx_function', 'alternate_function',
                'word_bits', 'parity', 'stop_bits', 'dma_controller', 'dma_stream', 'dma_channel', 'dma_memory', 'max_input_hz'))
            for field, value in profile['uart_dma'].items():
                if field in ('alternate_function', 'word_bits', 'stop_bits', 'dma_stream', 'dma_channel', 'max_input_hz'):
                    _integer(value, 'profile.uart_dma.'+field, 0)
                else: _text(value, 'profile.uart_dma.'+field)
        for source in profile['provenance']:
            _fields(source, 'profile.provenance', ('title', 'url', 'license'), ('section', 'commit', 'path', 'sha256'))
            for field, value in source.items():
                if type(value) is not str or not value or len(value) > 1024:
                    raise ValueError('invalid profile provenance text')
        return profile
    except (OSError, ValueError, TypeError, RecursionError) as error:
        raise HardwareError(f'target.profile: cannot load reviewed profile {name}: {error}') from error


def resolve_hardware(config, catalog=None):
    raw = config.normalized() if hasattr(config, 'normalized') else config
    definition = parse_hardware_sections(raw)
    if definition is None:
        raise HardwareError('target, recorder and hardware: configuration extension is absent')
    target, recorder, hardware = definition.target, definition.recorder, definition.hardware
    checks, resources = [], []
    profile = None if target['profile'] == 'custom' else load_profile(target['profile'], catalog)
    if profile is None:
        if hardware['mode'] != 'application':
            raise HardwareError('hardware.mode: owned initialization requires a reviewed device profile')
        if hardware['clock']['kind'] != 'application' or hardware['transport']['kind'] not in ('application', 'application_uplink'):
            raise HardwareError('hardware: custom targets require application clock and transport bindings')
        checks.append(CoverageCheck('target', 'unavailable', 'No device catalog: pins, peripherals and DMA are unvalidated.'))
    else:
        for name in ('device', 'package'):
            if target[name] != profile[name]: raise HardwareError('target.'+name+': does not match reviewed profile')
        if type(raw) is dict and 'build' in raw and raw['build'].get('cpu') != profile['cpu']:
            raise HardwareError('build.cpu: does not match the selected device profile')
        checks.append(CoverageCheck('target.device/package', 'proven', 'Matches narrow static device profile.', profile['id']))
    kind = hardware['clock']['kind']; clock = hardware['clock'][kind]
    if kind != 'application':
        capability = (profile or {}).get('clocks', {}).get(kind)
        if capability is None:
            raise HardwareError('hardware.clock.'+kind+': capability is absent from reviewed profile')
        if clock['input_hz'] > capability['max_input_hz']:
            raise HardwareError('hardware.clock.'+kind+'.input_hz: exceeds reviewed device limit')
        for name, value in capability.items():
            if name in clock and clock[name] != value:
                raise HardwareError('hardware.clock.'+kind+'.'+name+': outside narrow reviewed profile')
        divisor = 1 if kind == 'dwt' else clock['divider'] * (clock['prescaler'] + 1)
        if clock['input_hz'] % divisor:
            raise HardwareError('recorder.frequency_hz: selected divisor does not produce integer counter ticks per second')
        actual = clock['input_hz'] // divisor
        if actual != recorder['frequency_hz']:
            raise HardwareError('recorder.frequency_hz: contradicts selected counter input/divider/prescaler')
        resources.append('clock:DWT' if kind == 'dwt' else 'timer:'+clock['instance'])
        checks.append(CoverageCheck('hardware.clock.'+kind, 'proven', 'Counter capability matches the cited static profile.', profile['id']))
    kind = hardware['transport']['kind']; transport = hardware['transport'][kind]
    if kind == 'stm32f4_uart_dma':
        capability = (profile or {}).get('uart_dma')
        if not capability:
            raise HardwareError('hardware.transport.stm32f4_uart_dma: no reviewed backend for this device')
        if not 1 <= transport['input_hz'] <= capability['max_input_hz']:
            raise HardwareError('hardware.transport.stm32f4_uart_dma.input_hz: outside reviewed APB1 range')
        for name, value in capability.items():
            if name in transport and transport[name] != value:
                raise HardwareError('hardware.transport.stm32f4_uart_dma.'+name+': outside narrow reviewed profile')
        if transport['irq_priority'] > 15:
            raise HardwareError('hardware.transport.stm32f4_uart_dma.irq_priority: F401 has four implemented priority bits')
        resources.extend(('pin:'+transport['tx_pin'], 'uart:'+transport['instance'],
                          f"dma:{transport['dma_controller']}:stream{transport['dma_stream']}",
                          'irq:USART2', 'irq:DMA1_Stream6'))
        checks.append(CoverageCheck('hardware.transport.pin/dma', 'proven', 'Matches the one reviewed TX route and dedicated backend.', profile['id']))
    if set(hardware['grants']) - set(resources):
        raise HardwareError('hardware.grants: contains a resource outside the selected backends; system clock, SysTick and vectors cannot be granted')
    checks.extend((CoverageCheck('recorder.clock', 'user_asserted', 'Frequency, guard timing, sleep behavior and initialized clock state require application verification.'),
                   CoverageCheck('hardware.runtime', 'unavailable', 'No live register readback, wiring, undeclared resource discovery or physical timing measurement.')))
    return HardwareModel(definition, profile, tuple(resources), tuple(checks))
