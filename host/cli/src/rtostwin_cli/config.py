"""Schema 1 configuration. Paths are execution inputs, never shell fragments."""
from dataclasses import dataclass, field
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import tomllib

SDK_VERSION = '0.2.0'
ABI_VERSION = 1
CPUS = ('cortex-m0', 'cortex-m0plus', 'cortex-m3', 'cortex-m4',
        'cortex-m7', 'cortex-m23', 'cortex-m33')
FPUS = {'cortex-m4': ('fpv4-sp-d16',),
        'cortex-m7': ('fpv5-d16', 'fpv5-sp-d16'),
        'cortex-m33': ('fpv5-sp-d16',)}


class ConfigError(ValueError):
    """Invalid or unreadable project configuration."""


def canonical_bytes(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode('utf-8')


@dataclass
class ValidationReport:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    unavailable_hardware_checks: list[str] = field(default_factory=lambda: [
        'Board operation, clock accuracy, transport, DMA and timing require hardware measurements.'])
    tools: dict = field(default_factory=dict)
    coverage: list[dict] = field(default_factory=list)

    @property
    def ok(self):
        return not self.errors

    def to_dict(self):
        result = {'ok': self.ok, 'errors': self.errors, 'warnings': self.warnings,
                'unavailable_hardware_checks': self.unavailable_hardware_checks, 'tools': self.tools}
        if self.coverage:
            result['coverage'] = self.coverage
        return result


@dataclass(frozen=True)
class ProjectConfig:
    path: Path
    name: str
    source: Path
    cpu: str
    toolchain_bin: Path | None = None
    cmake: str = 'cmake'
    ninja: str = 'ninja'
    float_abi: str = 'soft'
    fpu: str = ''
    profile: str = 'minimal'
    abi_version: int = ABI_VERSION
    record_capacity: int = 16
    frame_bytes: int = 128
    compiled_categories: int = 1
    object_capacity: int = 32
    static_worker: int = 0
    panic_capture: int = 0
    retain_history: int = 0
    retain_history_capacity: int | None = None
    rtos_kind: str = 'none'
    rtos_version: str = ''
    kernel_path: Path | None = None
    port_dir: Path | None = None
    config_dir: Path | None = None
    target: dict | None = None
    recorder: dict | None = None
    hardware: dict | None = None

    def normalized(self):
        """Semantic build configuration; relocation/metadata do not change it.

        Source, tool and dependency bytes are separately hashed by the build.
        """
        result = {'schema_version': 1, 'build': {'cpu': self.cpu, 'float_abi': self.float_abi,
                'fpu': self.fpu, 'profile': self.profile},
                'sdk': {'abi_version': self.abi_version, 'record_capacity': self.record_capacity,
                        'frame_bytes': self.frame_bytes, 'compiled_categories': self.compiled_categories},
                'rtos': {'kind': self.rtos_kind, 'version': self.rtos_version}}
        if self.object_capacity != 32 or self.profile != 'minimal':
            result['sdk']['object_capacity'] = self.object_capacity
        if self.static_worker:
            result['sdk']['static_worker'] = self.static_worker
        if self.panic_capture:
            result['sdk']['panic_capture'] = 1
        if self.retain_history:
            result['sdk']['retain_history'] = 1
            result['sdk']['retain_history_capacity'] = self.history_capacity
        for name in ('target', 'recorder', 'hardware'):
            if getattr(self, name) is not None:
                result[name] = deepcopy(getattr(self, name))
        return result

    @property
    def history_capacity(self):
        return self.record_capacity if self.retain_history_capacity is None else self.retain_history_capacity

    @property
    def config_digest(self):
        return hashlib.sha256(canonical_bytes(self.normalized())).hexdigest()

    @property
    def config_fingerprint(self):
        return (0x52540101 ^ self.record_capacity * 0x9e3779b1 ^
                self.frame_bytes * 0x85ebca6b ^ self.compiled_categories ^
                (self.object_capacity ^ 32) * 0xc2b2ae35 ^
                {'minimal': 0, 'disabled': 1, 'trace': 2, 'health': 3, 'flight': 4}.get(self.profile, 0) * 0x27d4eb2d ^ self.static_worker * 0x165667b1 ^
                self.panic_capture * 0x6a09e667 ^
                self.retain_history * (0xbb67ae85 ^ self.history_capacity * 0x3c6ef372)) & 0xffffffff


def load_config(path: Path) -> ProjectConfig:
    from .paths import reject_links
    try:
        reject_links(path)
    except (ValueError, OSError) as exc:
        raise ConfigError(str(exc)) from exc
    path = Path(path).resolve()
    try:
        with path.open('rb') as stream:
            raw = tomllib.load(stream)
    except (OSError, tomllib.TOMLDecodeError) as exc:
        raise ConfigError(f'Cannot read configuration {path}: {exc}') from exc
    return project_from_mapping(raw, path)


def project_from_mapping(raw: dict, path: Path) -> ProjectConfig:
    """Validate an in-memory TOML-shaped mapping using the canonical parser."""
    from .paths import reject_links
    try:
        reject_links(path)
    except (ValueError, OSError) as exc:
        raise ConfigError(str(exc)) from exc
    path = Path(path).resolve()
    if type(raw) is not dict or any(type(key) is not str for key in raw):
        raise ConfigError('configuration must be a table with string keys')

    def table(name, allowed, required=()):
        data = raw if name == 'root' else raw.get(name, {})
        if not isinstance(data, dict):
            raise ConfigError(f'{name} must be a table')
        unknown = set(data) - set(allowed)
        if unknown:
            raise ConfigError(f'{name}: unknown fields: {", ".join(sorted(unknown))}')
        missing = set(required) - set(data)
        if missing:
            raise ConfigError(f'{name}: missing fields: {", ".join(sorted(missing))}')
        return data

    table('root', ('schema_version', 'project', 'build', 'sdk', 'rtos', 'target', 'recorder', 'hardware'),
          ('schema_version', 'project', 'build'))
    if type(raw['schema_version']) is not int or raw['schema_version'] != 1:
        raise ConfigError('schema_version must be integer 1')
    project = table('project', ('name', 'source'), ('name',))
    build = table('build', ('cpu', 'float_abi', 'fpu', 'profile', 'toolchain_bin', 'cmake', 'ninja'), ('cpu',))
    sdk = table('sdk', ('abi_version', 'record_capacity', 'frame_bytes', 'compiled_categories', 'object_capacity', 'static_worker', 'panic_capture', 'retain_history', 'retain_history_capacity'))
    rtos = table('rtos', ('kind', 'version', 'kernel_path', 'port_dir', 'config_dir'))
    from .hardware import HardwareError, parse_hardware_sections
    try:
        definition = parse_hardware_sections(raw)
    except HardwareError as error:
        raise ConfigError(str(error)) from error
    for section in (project, build, rtos):
        for key, value in section.items():
            if not isinstance(value, str):
                raise ConfigError(f'{key} must be a string')
            if '\x00' in value or '\n' in value or '\r' in value:
                raise ConfigError(f'{key} must be a single line without NUL')
    for key, value in sdk.items():
        if type(value) is not int:
            raise ConfigError(f'{key} must be an integer (not boolean)')
    if not project['name'].strip():
        raise ConfigError('project.name must not be empty')
    if project.get('source', '.') == '':
        raise ConfigError('project.source must not be empty; use . for the configuration directory')

    def resolve(value):
        return (path.parent / value).resolve() if value else None

    try:
        reject_links(path.parent / project.get('source', '.'))
    except (ValueError, OSError) as exc:
        raise ConfigError(str(exc)) from exc

    def executable(value):
        return str(resolve(value)) if ('/' in value or '\\' in value) else value

    if 'compiled_categories' not in sdk:
        sdk['compiled_categories'] = {'minimal': 1, 'disabled': 0, 'trace': 15, 'health': 16, 'flight': 1}.get(build.get('profile', 'minimal'), 1)
    return ProjectConfig(path=path, name=project['name'], source=resolve(project.get('source', '.')),
                         cpu=build['cpu'], toolchain_bin=resolve(build.get('toolchain_bin')),
                         cmake=executable(build.get('cmake', 'cmake')),
                         ninja=executable(build.get('ninja', 'ninja')),
                         **{key: build[key] for key in ('float_abi', 'fpu', 'profile') if key in build},
                         **sdk, **(definition.normalized() if definition else {}),
                         rtos_kind=rtos.get('kind', 'none'), rtos_version=rtos.get('version', ''),
                         **{key: resolve(rtos.get(key)) for key in ('kernel_path', 'port_dir', 'config_dir')})


def validate_config(config: ProjectConfig) -> ValidationReport:
    report = ValidationReport()
    if config.profile not in ('minimal', 'disabled', 'trace', 'health', 'flight'):
        report.errors.append('Profile unavailable; choose minimal, disabled, trace, health or flight.')
    if config.cpu not in CPUS:
        report.errors.append(f'Unreviewed CPU: {config.cpu}')
    if config.float_abi not in ('soft', 'softfp', 'hard'):
        report.errors.append('float_abi must be soft, softfp or hard')
    if ((config.float_abi == 'soft' and config.fpu) or
            (config.float_abi != 'soft' and config.fpu not in FPUS.get(config.cpu, ()))):
        report.errors.append('Unreviewed CPU/FPU/float ABI combination; soft requires empty FPU.')
    if config.abi_version != ABI_VERSION:
        report.errors.append(f'SDK ABI must be {ABI_VERSION}, found {config.abi_version}')
    for key, low, high in (('record_capacity', 1, 65535), ('frame_bytes', 54, 65535),
                           ('compiled_categories', 0, 0xffffffff), ('object_capacity', 1, 32)):
        if not low <= getattr(config, key) <= high:
            report.errors.append(f'{key} must be in [{low}, {high}]')
    if config.profile == 'minimal' and (config.record_capacity != 16 or config.frame_bytes != 128 or config.compiled_categories not in (0,1)):
        report.errors.append('minimal requires 16 records, 128 frame bytes and application category mask 0 or 1; select trace for other settings')
    if config.profile == 'disabled' and (config.compiled_categories != 0 or config.rtos_kind != 'none'):
        report.errors.append('disabled requires category mask 0 and rtos none')
    if config.profile in ('trace', 'health', 'flight') and config.compiled_categories & ~31:
        report.errors.append('trace, health and flight support category mask 31 only')
    if config.static_worker not in (0, 1) or (config.static_worker and (config.profile not in ('trace', 'health', 'flight') or config.rtos_kind != 'freertos')):
        report.errors.append('static_worker requires trace, health or flight and FreeRTOS; choose 0 or 1')
    if type(config.panic_capture) is not int or config.panic_capture not in (0, 1) or (config.panic_capture and config.profile not in ('trace', 'health', 'flight')):
        report.errors.append('panic_capture requires trace, health or flight; choose 0 or 1')
    if type(config.retain_history) is not int or config.retain_history not in (0, 1) or (config.retain_history and not config.panic_capture):
        report.errors.append('retain_history requires panic_capture; choose 0 or 1')
    if type(config.history_capacity) is not int or not 1 <= config.history_capacity <= 65535 or (not config.retain_history and config.retain_history_capacity is not None):
        report.errors.append('retain_history_capacity requires retained history and must be in [1, 65535]')
    if config.rtos_kind not in ('none', 'freertos'):
        report.errors.append('rtos.kind must be none or freertos')
    if config.rtos_kind == 'none':
        if config.rtos_version or any((config.kernel_path, config.port_dir, config.config_dir)):
            report.errors.append('rtos none must not specify version or dependency paths')
    elif config.rtos_kind == 'freertos':
        if config.rtos_version != '11.1.0':
            report.errors.append('FreeRTOS version must be pinned 11.1.0')
        for key in ('kernel_path', 'port_dir', 'config_dir'):
            if getattr(config, key) is None:
                report.errors.append(f'FreeRTOS requires explicit {key}')
    report.warnings.append('An SDK archive does not measure linked firmware flash, RAM or stack use.')
    if any(getattr(config, name) is not None for name in ('target', 'recorder', 'hardware')):
        from .hardware import HardwareError, resolve_hardware
        from .resources import validate_resources
        try:
            resource_report = validate_resources(resolve_hardware(config))
            report.errors.extend(resource_report.errors)
            report.warnings.extend(resource_report.warnings)
            report.coverage.extend(resource_report.coverage)
            for message in resource_report.unavailable_hardware_checks:
                if message not in report.unavailable_hardware_checks:
                    report.unavailable_hardware_checks.append(message)
        except HardwareError as error:
            report.errors.append(str(error))
    return report
