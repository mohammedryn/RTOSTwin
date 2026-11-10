"""Content-addressed SDK package integrity (not a release signature)."""
from dataclasses import dataclass
import hashlib
import json
import re
import struct
from pathlib import Path, PurePosixPath, PureWindowsPath

from .config import ABI_VERSION, SDK_VERSION, ProjectConfig, canonical_bytes, validate_config


class ManifestError(ValueError):
    """Package schema or byte identity failed inspection."""


# Schema-1 worker-enabled contract for SDK 0.2.0. These canonical headers bind
# the active preprocessor guard and fingerprint expression to the package ABI.
# A future incompatible header revision must deliberately version this rule;
# legacy feature-off packages continue through the existing compatibility path.
_WORKER_ENABLED_BUILD_HEADER_V1 = """#ifndef RTOSTWIN_BUILD_CONFIG_H
#define RTOSTWIN_BUILD_CONFIG_H

#if defined(RTOSTWIN_STATIC_WORKER) && RTOSTWIN_STATIC_WORKER != @RTOSTWIN_STATIC_WORKER_VALUE@
#error "Static worker conflicts with the compiled SDK archive"
#endif
#ifndef RTOSTWIN_STATIC_WORKER
#define RTOSTWIN_STATIC_WORKER @RTOSTWIN_STATIC_WORKER_VALUE@u
#endif

#if defined(RTOSTWIN_PROFILE) && RTOSTWIN_PROFILE != @RTOSTWIN_PROFILE_ID@
#error "Profile conflicts with the compiled SDK archive"
#endif
#ifndef RTOSTWIN_PROFILE
#define RTOSTWIN_PROFILE @RTOSTWIN_PROFILE_ID@u
#endif

#if defined(RTOSTWIN_OBJECT_CAPACITY) && RTOSTWIN_OBJECT_CAPACITY != @RTOSTWIN_OBJECT_CAPACITY@
#error "Object capacity conflicts with the compiled SDK archive"
#endif
#ifndef RTOSTWIN_OBJECT_CAPACITY
#define RTOSTWIN_OBJECT_CAPACITY @RTOSTWIN_OBJECT_CAPACITY@u
#endif

#if defined(RTOSTWIN_RECORD_CAPACITY) && RTOSTWIN_RECORD_CAPACITY != @RTOSTWIN_RECORD_CAPACITY@
#error "Record capacity conflicts with the compiled SDK archive"
#endif
#if defined(RTOSTWIN_FRAME_BYTES) && RTOSTWIN_FRAME_BYTES != @RTOSTWIN_FRAME_BYTES@
#error "Frame capacity conflicts with the compiled SDK archive"
#endif
#if defined(RTOSTWIN_COMPILED_CATEGORIES) && RTOSTWIN_COMPILED_CATEGORIES != @RTOSTWIN_COMPILED_CATEGORIES@
#error "Categories conflict with the compiled SDK archive"
#endif
#ifndef RTOSTWIN_RECORD_CAPACITY
#define RTOSTWIN_RECORD_CAPACITY @RTOSTWIN_RECORD_CAPACITY@u
#endif
#ifndef RTOSTWIN_FRAME_BYTES
#define RTOSTWIN_FRAME_BYTES @RTOSTWIN_FRAME_BYTES@u
#endif
#ifndef RTOSTWIN_COMPILED_CATEGORIES
#define RTOSTWIN_COMPILED_CATEGORIES @RTOSTWIN_COMPILED_CATEGORIES@u
#endif

#if @RTOSTWIN_BUILD_IS_ARM@
#if !defined(__arm__) && !defined(__thumb__)
#error "This SDK archive requires an Arm consumer"
#endif
#if @RTOSTWIN_BUILD_HARD_FLOAT@ && !defined(__ARM_PCS_VFP)
#error "This SDK archive requires the hard float ABI"
#endif
#if !@RTOSTWIN_BUILD_HARD_FLOAT@ && defined(__ARM_PCS_VFP)
#error "This SDK archive requires a base float ABI"
#endif
#elif defined(__arm__) || defined(__thumb__)
#error "A native SDK archive cannot be used by an Arm consumer"
#endif
#endif
"""
_WORKER_ENABLED_HEADERS_V1 = {
    'install/include/rtostwin/config.h': 'e6ca9e60eb4c11e0fa3e61339bfd8b656b6a407d4fd7d9114f749fe4693e7cc7',
    'install/include/rtostwin_freertos.h': 'ff1cc337a735489f37c8ea932ee5d6c5dcb6af9dac423dd4da0613b2639b583d',
    'install/include/rtostwin_freertos_worker.h': '29ba7d90e7b64e0a2839c4039499772035e730cf541b1c7487dce76408f19b9d',
}


# Version 2 of the canonical SDK 0.2.0 header rule adds health. Version 1
# remains accepted only for its original trace/feature-off worker contract.
_HEALTH_HEADERS_V2 = {
    'install/include/rtostwin/config.h': '26634e155f1d242e82997b09d336de544be57bdc16e67c0c5735b377354a34ed',
    'install/include/rtostwin/health.h': 'ce101ebe0394ed45cac72a29eaeeffc37d97efad103d34e0ab0fda270fb48c00',
}
# The provider context generation API is required by the v3 health contract.
_HEALTH_HEADERS_V3 = dict(_HEALTH_HEADERS_V2, **{
    'install/include/rtostwin/health.h': '8d8577b7256e14090f30b01f546301c9858cb10a0c08600f7b18398cdbae91f2',
})
# V4 adds the distinct flight selector and optional worker eligibility.
_HEALTH_HEADERS_V4 = dict(_HEALTH_HEADERS_V3, **{
    'install/include/rtostwin/config.h': 'c7cc36e22b8ddbe4929b5d60d4de3348a913a963d26e79628cecb6342e3fca6f',
})
# V5 adds opt-in retained panic and history; V4 and earlier remain frozen.
_PANIC_CONFIG_V5 = '61a91b03f023678f59d656ed0b402b30834f4f5c645236d307ddc9ffbc59314a'
_PANIC_HEADER_V1 = 'd3d88f03a7cf51aa688a032848c0378613c4c6a40a9f8e44f6bfeff2bb836d06'
_PANIC_BUILD_PREFIX_V1 = '#if defined(RTOSTWIN_PANIC_CAPTURE) && RTOSTWIN_PANIC_CAPTURE != @RTOSTWIN_PANIC_CAPTURE_VALUE@\n#error "Panic selection conflicts with the compiled SDK archive"\n#endif\n#ifndef RTOSTWIN_PANIC_CAPTURE\n#define RTOSTWIN_PANIC_CAPTURE @RTOSTWIN_PANIC_CAPTURE_VALUE@u\n#endif\n#if defined(RTOSTWIN_RETAIN_HISTORY) && RTOSTWIN_RETAIN_HISTORY != @RTOSTWIN_RETAIN_HISTORY_VALUE@\n#error "Retained history selection conflicts with the compiled SDK archive"\n#endif\n#ifndef RTOSTWIN_RETAIN_HISTORY\n#define RTOSTWIN_RETAIN_HISTORY @RTOSTWIN_RETAIN_HISTORY_VALUE@u\n#endif\n#if defined(RTOSTWIN_RETAIN_HISTORY_CAPACITY) && RTOSTWIN_RETAIN_HISTORY_CAPACITY != @RTOSTWIN_RETAIN_HISTORY_CAPACITY@\n#error "Retained history capacity conflicts with the compiled SDK archive"\n#endif\n#ifndef RTOSTWIN_RETAIN_HISTORY_CAPACITY\n#define RTOSTWIN_RETAIN_HISTORY_CAPACITY @RTOSTWIN_RETAIN_HISTORY_CAPACITY@u\n#endif\n'
_FLIGHT_HEADER_V1 = ('install/include/rtostwin/flight.h', 'a5be2eb9517ca5d6c974cb2d99a1903625bd999c13fb4732127c3da9c954159c')
_FREERTOS_HEALTH_HEADER_V2 = ('install/include/rtostwin_freertos_health.h', 'c8c34609d3f05794ee51406a38d8468b5b60a7b555859da425164ae9ad4cdeaf')

def _verify_health_header_contract(root, files, config):
    expected = dict(_HEALTH_HEADERS_V3)
    config_name = 'install/include/rtostwin/config.h'
    if config_name in files and hashlib.sha256((root / config_name).read_text(encoding='utf-8').encode()).hexdigest() == _HEALTH_HEADERS_V4[config_name]:
        expected = dict(_HEALTH_HEADERS_V4)
    if config_name in files and hashlib.sha256((root / config_name).read_text(encoding='utf-8').encode()).hexdigest() == _PANIC_CONFIG_V5:
        expected[config_name] = _PANIC_CONFIG_V5
    if config.rtos_kind == 'freertos': expected.update([_FREERTOS_HEALTH_HEADER_V2])
    for name, digest in expected.items():
        if name not in files: raise ManifestError('Missing health contract header: ' + name)
        actual = hashlib.sha256((root / name).read_text(encoding='utf-8').encode('utf-8')).hexdigest()
        if actual != digest: raise ManifestError('Health contract header differs from canonical v3: ' + name)


def _verify_worker_header_contract(root, files, config):
    contract = dict(_WORKER_ENABLED_HEADERS_V1)
    config_name = 'install/include/rtostwin/config.h'
    actual_config = hashlib.sha256((root / config_name).read_text(encoding='utf-8').encode('utf-8')).hexdigest()
    if actual_config in (_HEALTH_HEADERS_V2[config_name], _HEALTH_HEADERS_V4[config_name], _PANIC_CONFIG_V5):
        contract[config_name] = actual_config
    elif config.profile != 'trace' or config.compiled_categories & 16:
        raise ManifestError('Legacy worker contract does not support health')
    for name, expected in contract.items():
        if name not in files:
            raise ManifestError('Missing worker contract header: ' + name)
        # Universal newlines make the contract independent of checkout CRLF.
        actual = hashlib.sha256((root / name).read_text(encoding='utf-8').encode('utf-8')).hexdigest()
        if actual != expected:
            raise ManifestError('Worker contract header differs from schema-1 SDK 0.2.0: ' + name)
    _verify_generated_header_v2(root, config)

def _verify_generated_header_v2(root, config):
    expected = _WORKER_ENABLED_BUILD_HEADER_V1
    config_header = (root / 'install/include/rtostwin/config.h').read_text(encoding='utf-8')
    is_v5 = hashlib.sha256(config_header.encode()).hexdigest() == _PANIC_CONFIG_V5
    if is_v5:
        expected = expected.replace('#define RTOSTWIN_BUILD_CONFIG_H\n\n', '#define RTOSTWIN_BUILD_CONFIG_H\n\n' + _PANIC_BUILD_PREFIX_V1, 1)
    substitutions = {
        'RTOSTWIN_PANIC_CAPTURE_VALUE': config.panic_capture,
        'RTOSTWIN_RETAIN_HISTORY_VALUE': config.retain_history,
        'RTOSTWIN_RETAIN_HISTORY_CAPACITY': config.history_capacity,
        'RTOSTWIN_STATIC_WORKER_VALUE': config.static_worker, 'RTOSTWIN_PROFILE_ID': {'minimal': 0, 'disabled': 1, 'trace': 2, 'health': 3, 'flight': 4}[config.profile],
        'RTOSTWIN_OBJECT_CAPACITY': config.object_capacity,
        'RTOSTWIN_RECORD_CAPACITY': config.record_capacity,
        'RTOSTWIN_FRAME_BYTES': config.frame_bytes,
        'RTOSTWIN_COMPILED_CATEGORIES': config.compiled_categories,
        'RTOSTWIN_BUILD_IS_ARM': 1,
        'RTOSTWIN_BUILD_HARD_FLOAT': int(config.float_abi == 'hard'),
    }
    for key, value in substitutions.items():
        expected = expected.replace('@' + key + '@', str(value))
    actual = (root / 'install/include/rtostwin/build_config.h').read_text(encoding='utf-8')
    if actual != expected:
        raise ManifestError('Generated worker header differs from schema-1 SDK 0.2.0 contract')


def digest_file(path: Path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def digest_object(value):
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


@dataclass(frozen=True)
class BuildManifest:
    data: dict

    @property
    def sdk_artifact_id(self):
        return self.data['sdk_artifact_id']


def create_manifest(output: Path, identity: dict, execution: dict | None = None) -> BuildManifest:
    output = Path(output)
    files = {path.relative_to(output).as_posix(): digest_file(path)
             for path in sorted((output / 'install').rglob('*')) if path.is_file()}
    for name in ('inputs.json', 'NOTICE.txt', 'resource-report.json'):
        if (output / name).is_file():
            files[name] = digest_file(output / name)
    data = {'schema_version': 1, 'kind': 'rtostwin-sdk-package', 'identity': identity,
            'files': files, 'sdk_artifact_id': digest_object({'identity': identity, 'files': files}),
            'firmware_elf_id': None, 'resources': {'status': 'unmeasured',
                'reason': 'No linked firmware and baseline ELF; archive bytes are not flash or RAM use.'},
            'execution': execution or {}}
    (output / 'manifest.json').write_bytes(canonical_bytes(data) + b'\n')
    return BuildManifest(data)


def _safe_member(root: Path, name: str):
    if (not isinstance(name, str) or '\\' in name or ':' in name or
            PureWindowsPath(name).is_absolute() or PurePosixPath(name).is_absolute() or
            any(part in ('..', '.') for part in name.split('/')) or not name):
        raise ManifestError(f'Invalid package member path: {name!r}')
    member = root / name
    if root not in member.resolve().parents or member.is_symlink():
        raise ManifestError(f'Package member escapes root: {name}')
    return member


def _configuration(identity):
    normalized = identity['configuration']
    if type(normalized) is not dict:
        raise ManifestError('Invalid normalized configuration schema')
    shapes = {'build': {'cpu', 'float_abi', 'fpu', 'profile'},
              'sdk': {'abi_version', 'record_capacity', 'frame_bytes', 'compiled_categories'},
              'rtos': {'kind', 'version'}}
    extensions = {'target', 'recorder', 'hardware'}
    present = set(normalized).intersection(extensions)
    if (present and present != extensions or
            set(normalized) != {'schema_version', *shapes} | present or
            type(normalized['schema_version']) is not int or normalized['schema_version'] != 1):
        raise ManifestError('Invalid normalized configuration schema')
    if any(type(normalized[section]) is not dict for section in shapes):
        raise ManifestError('Invalid normalized configuration section types')
    definition = None
    if present:
        from .hardware import HardwareError, parse_hardware_sections
        try:
            definition = parse_hardware_sections(normalized)
        except HardwareError as error:
            raise ManifestError('Invalid normalized hardware configuration: '+str(error)) from error
        if definition.normalized() != {name: normalized[name] for name in extensions}:
            raise ManifestError('Invalid noncanonical hardware configuration')
    for section, fields in shapes.items():
        actual = set(normalized[section])
        if section == 'sdk' and normalized['build']['profile'] != 'minimal':
            fields = fields | {'object_capacity'}
        if section == 'sdk':
            fields = fields | (actual & {'panic_capture', 'retain_history', 'retain_history_capacity'})
        if section == 'sdk' and 'static_worker' in actual:
            fields = fields | {'static_worker'}
        if actual != fields and not (section == 'sdk' and actual == fields | {'object_capacity'}):
            raise ManifestError(f'Invalid normalized {section} fields')
        for value in normalized[section].values():
            if (type(value) is not int if section == 'sdk' else not isinstance(value, str)):
                raise ManifestError('Invalid normalized configuration types')
    if 'static_worker' in normalized['sdk'] and normalized['sdk']['static_worker'] != 1:
        raise ManifestError('Invalid static worker feature metadata')
    sdk = normalized['sdk']
    if ('panic_capture' in sdk and sdk['panic_capture'] != 1) or ('retain_history' in sdk and (sdk['retain_history'] != 1 or sdk.get('panic_capture') != 1)) or (('retain_history_capacity' in sdk) != ('retain_history' in sdk)):
        raise ManifestError('Invalid panic/history feature metadata')
    rtos = normalized['rtos']
    config = ProjectConfig(path=Path('.'), name='inspection', source=Path('.'),
                           **normalized['build'], **normalized['sdk'],
                           **(definition.normalized() if definition else {}),
                           rtos_kind=rtos['kind'], rtos_version=rtos['version'],
                           kernel_path=Path('.') if rtos['kind'] == 'freertos' else None,
                           port_dir=Path('.') if rtos['kind'] == 'freertos' else None,
                           config_dir=Path('.') if rtos['kind'] == 'freertos' else None)
    report = validate_config(config)
    if not report.ok or config.abi_version != identity['abi_version']:
        raise ManifestError('Invalid normalized configuration/ABI identity: ' + '; '.join(report.errors))
    if config.config_fingerprint != identity['config_fingerprint']:
        raise ManifestError('Configuration fingerprint mismatch')
    return config


def _verify_arm_attributes(elf, config):
    """Validate bounded AEABI file attributes without invoking a toolchain."""
    def fail():
        raise ManifestError('Invalid or incompatible Arm ELF attributes/ABI')

    def u32(data, offset):
        if offset + 4 > len(data):
            fail()
        return struct.unpack_from('<I', data, offset)[0]

    def uleb(data, offset, end):
        value = 0
        for shift in range(0, 35, 7):
            if offset >= end:
                fail()
            byte = data[offset]; offset += 1
            value |= (byte & 127) << shift
            if byte < 128:
                return value, offset
        fail()

    def string(data, offset, end):
        stop = data.find(b'\0', offset, end)
        if stop < 0:
            fail()
        return data[offset:stop], stop + 1

    flags = u32(elf, 36)
    float_flags = flags & 0x600
    hard = config.float_abi == 'hard'
    if float_flags == 0x600 or (hard and float_flags == 0x200) or (not hard and float_flags == 0x400):
        fail()
    shoff = u32(elf, 32)
    shentsize, shnum = struct.unpack_from('<HH', elf, 46)
    if shentsize < 40 or not shnum or shoff + shentsize * shnum > len(elf):
        fail()
    found = []
    for i in range(shnum):
        sh = shoff + i * shentsize
        if u32(elf, sh + 4) != 0x70000003:
            continue
        offset, size = u32(elf, sh + 16), u32(elf, sh + 20)
        if offset + size > len(elf) or size < 1:
            fail()
        data = elf[offset:offset + size]
        if data[0] != 65:
            fail()
        cursor = 1
        while cursor < len(data):
            length = u32(data, cursor); end = cursor + length
            if length < 5 or end > len(data):
                fail()
            vendor, at = string(data, cursor + 4, end)
            if vendor == b'aeabi':
                while at < end:
                    subsection = at
                    tag, at = uleb(data, at, end)
                    length = u32(data, at); at += 4
                    stop = subsection + length
                    if stop > end or stop < at:
                        fail()
                    if tag != 1:
                        fail()  # No unchecked section/symbol overrides.
                    values = {}
                    while at < stop:
                        attr, at = uleb(data, at, stop)
                        if attr in (4, 5) or (attr >= 32 and attr % 2):
                            _, at = string(data, at, stop)
                        elif attr == 32:
                            _, at = uleb(data, at, stop)
                            _, at = string(data, at, stop)
                        else:
                            value, at = uleb(data, at, stop)
                            if attr in values:
                                fail()
                            values[attr] = value
                    found.append(values)
                    at = stop
            cursor = end
    architectures = {'cortex-m0': 12, 'cortex-m0plus': 12, 'cortex-m3': 10,
                     'cortex-m4': 13, 'cortex-m7': 13, 'cortex-m23': 16, 'cortex-m33': 17}
    if not found:
        fail()
    for attrs in found:
        vfp = attrs.get(28, 0)
        if (attrs.get(6) != architectures[config.cpu] or attrs.get(7) != ord('M') or
                vfp not in ((1, 3) if hard else (0, 3))):
            fail()


def _verify_archive(path, config):
    data = path.read_bytes()
    if not data.startswith(b'!<arch>\n'):
        raise ManifestError('SDK archive has invalid archive signature')
    offset, objects = 8, 0
    while offset < len(data):
        header = data[offset:offset + 60]
        if len(header) != 60 or header[58:] != b'`\n':
            raise ManifestError('Truncated/invalid SDK archive member header')
        try:
            size = int(header[48:58])
        except ValueError as exc:
            raise ManifestError('Invalid SDK archive member size') from exc
        start = offset + 60
        end = start + size
        if size < 0 or end > len(data):
            raise ManifestError('Truncated SDK archive member')
        name = header[:16].strip()
        if name not in (b'/', b'//', b'/SYM64/'):
            payload = data[start:end]
            if (len(payload) < 52 or payload[:7] != b'\x7fELF\x01\x01\x01' or
                    int.from_bytes(payload[16:18], 'little') != 1 or
                    int.from_bytes(payload[18:20], 'little') != 40):
                raise ManifestError('SDK archive member must be an Arm ELF32 relocatable object')
            _verify_arm_attributes(payload, config)
            objects += 1
        offset = end + (size % 2)
    if offset != len(data) or objects == 0:
        raise ManifestError('SDK archive has invalid padding or no Arm objects')


def _archive_defines_function(path, wanted):
    """Require a defined global ELF function, not text or an undefined reference."""
    data = path.read_bytes()
    offset = 8
    wanted = wanted.encode('ascii')
    while offset < len(data):
        header = data[offset:offset + 60]
        size = int(header[48:58])
        obj = data[offset + 60:offset + 60 + size]
        offset += 60 + size + (size % 2)
        if not obj.startswith(b'\x7fELF'):
            continue
        shoff = struct.unpack_from('<I', obj, 32)[0]
        shsize, shnum = struct.unpack_from('<HH', obj, 46)
        if shsize != 40 or shoff + shsize * shnum > len(obj):
            raise ManifestError('Invalid worker object section table')
        sections = [struct.unpack_from('<IIIIIIIIII', obj, shoff + i * 40) for i in range(shnum)]
        for row in sections:
            if row[1] != 2:
                continue
            if row[6] >= shnum or row[9] != 16 or row[4] + row[5] > len(obj) or row[5] % 16:
                raise ManifestError('Invalid worker symbol table')
            strings = sections[row[6]]
            if strings[1] != 3 or strings[4] + strings[5] > len(obj):
                raise ManifestError('Invalid worker symbol strings')
            names = obj[strings[4]:strings[4] + strings[5]]
            for at in range(row[4], row[4] + row[5], 16):
                name, _, _, info, _, index = struct.unpack_from('<IIIBBH', obj, at)
                if name < len(names) and names[name:].split(b'\0', 1)[0] == wanted and info == 0x12 and 0 < index < shnum and sections[index][2] & 4:
                    return True
    return False


def _archive_defines_worker(path):
    return _archive_defines_function(path, 'rtostwin_freertos_worker_start')

def inspect_artifact(path: Path) -> BuildManifest:
    path = Path(path).resolve()
    if path.is_dir():
        path /= 'manifest.json'
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
        required = {'schema_version', 'kind', 'identity', 'files', 'sdk_artifact_id',
                    'firmware_elf_id', 'resources', 'execution'}
        if (not isinstance(data, dict) or set(data) != required or
                type(data['schema_version']) is not int or data['schema_version'] != 1 or
                data['kind'] != 'rtostwin-sdk-package'):
            raise ManifestError('Unsupported manifest schema/kind/fields')
        identity = data['identity']
        identity_fields = {'sdk_version', 'abi_version', 'configuration', 'config_digest',
                           'config_fingerprint', 'source_digest', 'dependency_digest',
                           'dependencies', 'compiler', 'build_tools', 'compile_flags'}
        if not isinstance(identity, dict) or set(identity) != identity_fields:
            raise ManifestError('Invalid SDK identity fields')
        if type(identity['abi_version']) is not int or identity['abi_version'] != ABI_VERSION or identity['sdk_version'] != SDK_VERSION:
            raise ManifestError('SDK version/ABI identity mismatch')
        config = _configuration(identity)
        if (identity['compiler']['version'] != '13.3.1' or
                identity['configuration']['build']['profile'] not in ('minimal', 'disabled', 'trace', 'health', 'flight')):
            raise ManifestError('Unsupported compiler/profile identity')
        tools = identity['build_tools']
        if set(tools) != {'compiler', 'cmake', 'ninja'} or tools['compiler'] != identity['compiler']:
            raise ManifestError('Invalid build tool identity')
        for name, version in (('compiler', '13.3.1'), ('cmake', '3.31.6'), ('ninja', '1.11.1.git.kitware.jobserver-1')):
            if (set(tools[name]) != {'version', 'sha256'} or tools[name]['version'] != version or
                    re.fullmatch('[0-9a-f]{64}', tools[name]['sha256']) is None):
                raise ManifestError('Unpinned build tool identity')
        if (not isinstance(identity['compile_flags'], list) or not identity['compile_flags'] or
                any(not isinstance(flags, str) or not flags for flags in identity['compile_flags'])):
            raise ManifestError('Missing compiler flags identity')
        if data['firmware_elf_id'] is not None or data['resources']['status'] != 'unmeasured':
            raise ManifestError('SDK package cannot assert firmware identity or measured resources')
        files = data['files']
        required_files = {'inputs.json', 'NOTICE.txt', 'resource-report.json', 'install/lib/librtostwin.a',
                          'install/include/rtostwin/build_config.h', 'install/include/rtostwin/config.h'}
        if not isinstance(files, dict) or not required_files <= set(files):
            raise ManifestError('Missing required SDK package inputs/archive/header')
        config_header_digest = hashlib.sha256((path.parent / 'install/include/rtostwin/config.h').read_text(encoding='utf-8').encode()).hexdigest()
        generated_header = (path.parent / 'install/include/rtostwin/build_config.h').read_text(encoding='utf-8')
        has_panic_guard = bool(re.search(r'^\s*#\s*define\s+RTOSTWIN_PANIC_CAPTURE\b', generated_header, re.MULTILINE))
        if has_panic_guard and config_header_digest != _PANIC_CONFIG_V5:
            raise ManifestError('Panic guard requires canonical V5 configuration contract')
        if config.panic_capture and config_header_digest != _PANIC_CONFIG_V5:
            raise ManifestError('Panic requires canonical V5 configuration contract')
        if config_header_digest == _PANIC_CONFIG_V5:
            _verify_generated_header_v2(path.parent, config)
        if config.static_worker:
            _verify_worker_header_contract(path.parent, files, config)
        if config.profile == 'health' or config.compiled_categories & 16:
            _verify_health_header_contract(path.parent, files, config)
            _verify_generated_header_v2(path.parent, config)
        for name, expected in files.items():
            member = _safe_member(path.parent, name)
            if not member.is_file() or digest_file(member) != expected:
                raise ManifestError(f'Package member digest mismatch: {name}')
        if data['sdk_artifact_id'] != digest_object({'identity': identity, 'files': files}):
            raise ManifestError('SDK artifact identity digest mismatch')
        for name in files:
            if name.endswith('.a'):
                _verify_archive(path.parent / name, config)
        worker_archive = path.parent / 'install/lib/librtostwin_freertos.a'
        has_worker = ('install/lib/librtostwin_freertos.a' in files and worker_archive.is_file() and
                      _archive_defines_function(worker_archive, 'rtostwin_freertos_worker_start'))
        if bool(config.static_worker) != bool(has_worker):
            raise ManifestError('Worker implementation does not match configuration')
        has_flight = _archive_defines_function(path.parent / 'install/lib/librtostwin.a', 'rtostwin_flight_reset')
        if (config.profile == 'flight') != bool(has_flight):
            raise ManifestError('Flight implementation does not match configuration')
        if config.profile == 'flight':
            if config_header_digest not in (_HEALTH_HEADERS_V4['install/include/rtostwin/config.h'], _PANIC_CONFIG_V5):
                raise ManifestError('Unknown flight config header contract')
            for name, expected in [(_FLIGHT_HEADER_V1[0], _FLIGHT_HEADER_V1[1]),
                                   ('install/include/rtostwin/config.h', config_header_digest)]:
                if name not in files or hashlib.sha256((path.parent / name).read_text(encoding='utf-8').encode()).hexdigest() != expected:
                    raise ManifestError('Missing or changed flight contract header: ' + name)
            if not _archive_defines_function(path.parent / 'install/lib/librtostwin.a', 'rtostwin_recorder_trigger'):
                raise ManifestError('Missing flight trigger implementation')
            _verify_generated_header_v2(path.parent, config)
        panic_archive = path.parent / 'install/lib/librtostwin.a'
        if bool(_archive_defines_function(panic_archive, 'rtostwin_panic_slot_commit')) != bool(config.panic_capture):
            raise ManifestError('Panic implementation does not match configuration')
        if bool(_archive_defines_function(panic_archive, 'rtostwin_history_publish')) != bool(config.retain_history):
            raise ManifestError('Retained history implementation does not match configuration')
        if config.panic_capture:
            required_panic_functions = (
                'rtostwin_panic_configure', 'rtostwin_panic_capture',
                'rtostwin_panic_read', 'rtostwin_panic_clear',
                'rtostwin_panic_crc32', 'rtostwin_panic_validate',
                'rtostwin_panic_slot_invalidate', 'rtostwin_panic_slot_begin',
                'rtostwin_panic_slot_write', 'rtostwin_panic_slot_commit',
            )
            for function in required_panic_functions:
                if not _archive_defines_function(panic_archive, function):
                    raise ManifestError('Missing panic implementation function: ' + function)
        if config.retain_history:
            required_history_functions = (
                'rtostwin_panic_history_rearm', 'rtostwin_panic_history_read',
                'rtostwin_history_bind', 'rtostwin_history_rearm',
                'rtostwin_history_publish', 'rtostwin_history_read',
                'rtostwin_history_inline',
            )
            for function in required_history_functions:
                if not _archive_defines_function(panic_archive, function):
                    raise ManifestError('Missing retained history implementation function: ' + function)
        if config.panic_capture:
            name = 'install/include/rtostwin/panic.h'
            if name not in files or hashlib.sha256((path.parent / name).read_text(encoding='utf-8').encode()).hexdigest() != _PANIC_HEADER_V1:
                raise ManifestError('Missing or changed panic API contract')
        has_health = _archive_defines_function(path.parent / 'install/lib/librtostwin.a', 'rtostwin_health_service')
        if bool(config.compiled_categories & 16) != bool(has_health):
            raise ManifestError('Health implementation does not match configuration')
        if config.compiled_categories & 16 and config.rtos_kind == 'freertos':
            if not worker_archive.is_file() or not _archive_defines_function(worker_archive, 'rtostwin_freertos_health_init'):
                raise ManifestError('Missing FreeRTOS health implementation')
        inputs = json.loads((path.parent / 'inputs.json').read_text(encoding='utf-8'))
        if (inputs['configuration'] != identity['configuration'] or
                digest_object(inputs['configuration']) != identity['config_digest'] or
                digest_object(inputs['source_files']) != identity['source_digest']):
            raise ManifestError('Normalized input/configuration/source digest mismatch')
        if digest_object(inputs['dependency_files']) != identity['dependency_digest']:
            raise ManifestError('Normalized dependency input digest mismatch')
        abi_header = (path.parent / 'install/include/rtostwin/config.h').read_text(encoding='utf-8')
        if not re.search(r'^#define RTOSTWIN_ABI_VERSION\s+1u?\s*$', abi_header, re.MULTILINE):
            raise ManifestError('Installed header ABI identity mismatch')
        if json.loads((path.parent / 'resource-report.json').read_text(encoding='utf-8'))['status'] != 'unmeasured':
            raise ManifestError('Resource report must remain explicitly unmeasured')
        if config.rtos_kind == 'none' and (identity['dependencies'] or inputs['dependency_files']):
            raise ManifestError('Unexpected dependency inputs for rtos none')
        if config.rtos_kind == 'freertos':
            dependencies = identity['dependencies']
            if (len(dependencies) != 1 or dependencies[0]['name'] != 'FreeRTOS-Kernel' or
                    dependencies[0]['version'] != '11.1.0' or
                    dependencies[0]['commit'] != 'dbf70559b27d39c1fdb68dfb9a32140b6a6777a0' or
                    not inputs['dependency_files']):
                raise ManifestError('Unsupported FreeRTOS dependency provenance')
        header = (path.parent / 'install/include/rtostwin/build_config.h').read_text(encoding='utf-8')
        # Only old schema-1 minimal packages lack both guards and the optional field.
        # A partial or malformed modern header is not a legacy header.
        guard_declarations = re.findall(r'^\s*#\s*define\s+RTOSTWIN_(?:OBJECT_CAPACITY|PROFILE)\b', header, re.MULTILINE)
        legacy_minimal = (config.profile == 'minimal' and
                          'object_capacity' not in identity['configuration']['sdk'] and
                          not guard_declarations)
        for key in ('record_capacity', 'frame_bytes', 'compiled_categories', 'object_capacity', 'profile'):
            found = re.search(r'^#define RTOSTWIN_' + key.upper() + r'\s+(\d+)u?\s*$', header, re.MULTILINE)
            expected = {'minimal': 0, 'disabled': 1, 'trace': 2, 'health': 3, 'flight': 4}[config.profile] if key == 'profile' else getattr(config, key)
            if found is None and key in ('object_capacity', 'profile') and legacy_minimal:
                continue
            if found is None or int(found[1]) != expected:
                raise ManifestError(f'Generated header does not match configuration: {key}')
        worker_guard = re.search(r'^#define RTOSTWIN_STATIC_WORKER\s+(\d+)u?\s*$', header, re.MULTILINE)
        worker_declarations = re.findall(r'^\s*#\s*define\s+RTOSTWIN_STATIC_WORKER\b', header, re.MULTILINE)
        if (worker_guard is None and (config.static_worker or worker_declarations)) or (worker_guard is not None and int(worker_guard[1]) != config.static_worker):
            raise ManifestError('Generated header does not match configuration: static_worker')
        return BuildManifest(data)
    except ManifestError:
        raise
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        raise ManifestError(f'Cannot inspect SDK package: {exc}') from exc
