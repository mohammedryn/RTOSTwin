"""Inspection validates packaged inputs and independently checks identities."""
import json
import hashlib
import struct
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'host/cli/src'))


def test_inspect_rejects_arbitrary_json(tmp_path):
    from rtostwin_cli.manifest import ManifestError, inspect_artifact
    path = tmp_path / 'manifest.json'; path.write_text('{}')
    with pytest.raises(ManifestError):
        inspect_artifact(path)


def elf_object(arch=13, vfp=None, flags=0, truncate=False):
    # Independent ELF32 fixture: section header table and an AEABI file subsection.
    attrs = bytes([6, arch, 7, ord('M')]) + (bytes([28, vfp]) if vfp is not None else b'')
    subsection = bytes([1]) + struct.pack('<I', 5 + len(attrs)) + attrs
    vendor = b'aeabi\0' + subsection
    section = b'A' + struct.pack('<I', 4 + len(vendor)) + vendor
    if truncate:
        section = section[:-1]
    shoff = 52
    section_offset = shoff + 80
    elf = bytearray(section_offset)
    elf[:7] = b'\x7fELF\x01\x01\x01'
    struct.pack_into('<HHI', elf, 16, 1, 40, 1)
    struct.pack_into('<I', elf, 32, shoff)
    struct.pack_into('<I', elf, 36, flags)
    struct.pack_into('<HHH', elf, 46, 40, 2, 0)
    struct.pack_into('<IIIIIIIIII', elf, shoff + 40, 0, 0x70000003, 0, 0, section_offset, len(section), 0, 0, 1, 0)
    return elf + section


def write_archive(path, elf):
    archive_header = f'{"config.c.obj/":<16}{0:<12}{0:<6}{0:<6}{"100644":<8}{len(elf):<10}`\n'.encode()
    path.write_bytes(b'!<arch>\n' + archive_header + elf + (b'\n' if len(elf) % 2 else b''))


def rehash_archive(tmp_path):
    from rtostwin_cli.config import canonical_bytes
    path = tmp_path / 'manifest.json'
    data = json.loads(path.read_text())
    data['files']['install/lib/librtostwin.a'] = hashlib.sha256((tmp_path / 'install/lib/librtostwin.a').read_bytes()).hexdigest()
    data['sdk_artifact_id'] = hashlib.sha256(canonical_bytes({'identity': data['identity'], 'files': data['files']})).hexdigest()
    path.write_text(json.dumps(data))


@pytest.mark.parametrize('elf', [elf_object(arch=10), elf_object(vfp=1), elf_object(flags=0x400), elf_object(truncate=True)])
def test_inspection_rejects_rehashed_object_with_wrong_or_truncated_attributes(tmp_path, elf):
    from rtostwin_cli.manifest import ManifestError, inspect_artifact
    package(tmp_path)
    write_archive(tmp_path / 'install/lib/librtostwin.a', elf)
    rehash_archive(tmp_path)
    with pytest.raises(ManifestError):
        inspect_artifact(tmp_path)


def package(tmp_path):
    from rtostwin_cli.manifest import create_manifest
    archive = tmp_path / 'install/lib/librtostwin.a'
    archive.parent.mkdir(parents=True)
    write_archive(archive, elf_object())
    header = tmp_path / 'install/include/rtostwin/build_config.h'
    header.parent.mkdir(parents=True)
    header.write_text('#define RTOSTWIN_RECORD_CAPACITY 16u\n#define RTOSTWIN_FRAME_BYTES 128u\n#define RTOSTWIN_COMPILED_CATEGORIES 1u\n')
    (header.parent / 'config.h').write_text('#define RTOSTWIN_ABI_VERSION 1u\n')
    (tmp_path / 'NOTICE.txt').write_text('RTOSTwin project license unspecified.')
    (tmp_path / 'resource-report.json').write_text('{"status":"unmeasured"}')
    from rtostwin_cli.config import canonical_bytes
    configuration = {'schema_version': 1, 'build': {'cpu': 'cortex-m4', 'float_abi': 'soft', 'fpu': '', 'profile': 'minimal'},
                     'sdk': {'abi_version': 1, 'record_capacity': 16, 'frame_bytes': 128, 'compiled_categories': 1},
                     'rtos': {'kind': 'none', 'version': ''}}
    source_files = {'sdk/src/core/config.c': 'a'*64}
    inputs = tmp_path / 'inputs.json'; inputs.write_bytes(canonical_bytes({'configuration': configuration, 'source_files': source_files, 'dependency_files': {}}))
    identity = {'sdk_version': '0.2.0', 'abi_version': 1,
                'config_digest': hashlib.sha256(canonical_bytes(configuration)).hexdigest(),
                'source_digest': hashlib.sha256(canonical_bytes(source_files)).hexdigest(),
                'dependency_digest': hashlib.sha256(b'{}').hexdigest(),
                'config_fingerprint': 1153871760,
                'compiler': {'version': '13.3.1', 'sha256': 'c'*64}, 'configuration': configuration, 'dependencies': [],
                'build_tools': {'compiler': {'version': '13.3.1', 'sha256': 'c'*64},
                                'cmake': {'version': '3.31.6', 'sha256': 'd'*64},
                                'ninja': {'version': '1.11.1.git.kitware.jobserver-1', 'sha256': 'e'*64}},
                'compile_flags': ['<toolchain_bin>/arm-none-eabi-gcc -mcpu=cortex-m4 -mfloat-abi=soft -Os']}
    return create_manifest(tmp_path, identity)


def test_package_identity_is_distinct_from_firmware_and_detects_mutation(tmp_path):
    from rtostwin_cli.manifest import ManifestError, inspect_artifact
    created = package(tmp_path)
    inspected = inspect_artifact(tmp_path / 'manifest.json')
    assert created.sdk_artifact_id == inspected.sdk_artifact_id
    assert inspected.data['firmware_elf_id'] is None
    assert inspected.data['resources']['status'] == 'unmeasured'
    (tmp_path / 'install/lib/librtostwin.a').write_bytes(b'changed')
    with pytest.raises(ManifestError, match='digest'):
        inspect_artifact(tmp_path)


def test_inspection_rejects_changed_input_or_abi_identity(tmp_path):
    from rtostwin_cli.manifest import ManifestError, inspect_artifact
    package(tmp_path)
    path = tmp_path / 'manifest.json'
    data = json.loads(path.read_text()); data['identity']['abi_version'] = 2
    path.write_text(json.dumps(data))
    with pytest.raises(ManifestError, match='identity|ABI'):
        inspect_artifact(path)


@pytest.mark.parametrize('bad_path', ['../outside.a', '/absolute.a', 'C:/private.a'])
def test_inspection_rejects_paths_escaping_package(tmp_path, bad_path):
    from rtostwin_cli.manifest import ManifestError, inspect_artifact
    package(tmp_path)
    path = tmp_path / 'manifest.json'; data = json.loads(path.read_text())
    data['files'][bad_path] = '0'*64
    path.write_text(json.dumps(data))
    with pytest.raises(ManifestError):
        inspect_artifact(path)


def test_inspection_rejects_rehashed_invalid_normalized_configuration(tmp_path):
    from rtostwin_cli.manifest import ManifestError, inspect_artifact
    from rtostwin_cli.config import canonical_bytes
    package(tmp_path)
    path = tmp_path / 'manifest.json'; data = json.loads(path.read_text())
    data['identity']['configuration']['sdk']['abi_version'] = 2
    data['sdk_artifact_id'] = hashlib.sha256(canonical_bytes({'identity': data['identity'], 'files': data['files']})).hexdigest()
    path.write_text(json.dumps(data))
    with pytest.raises(ManifestError):
        inspect_artifact(path)


def test_inspection_rejects_dependency_input_digest_mismatch(tmp_path):
    from rtostwin_cli.manifest import ManifestError, inspect_artifact
    from rtostwin_cli.config import canonical_bytes
    package(tmp_path)
    path = tmp_path / 'manifest.json'; data = json.loads(path.read_text())
    data['identity']['dependency_digest'] = '0'*64
    data['sdk_artifact_id'] = hashlib.sha256(canonical_bytes({'identity': data['identity'], 'files': data['files']})).hexdigest()
    path.write_text(json.dumps(data))
    with pytest.raises(ManifestError, match='dependency'):
        inspect_artifact(path)


def test_inspection_rejects_rehashed_mismatched_generated_header(tmp_path):
    from rtostwin_cli.manifest import ManifestError, inspect_artifact
    from rtostwin_cli.config import canonical_bytes
    package(tmp_path)
    header = tmp_path / 'install/include/rtostwin/build_config.h'
    header.write_text('#define RTOSTWIN_RECORD_CAPACITY 17u\n#define RTOSTWIN_FRAME_BYTES 128u\n#define RTOSTWIN_COMPILED_CATEGORIES 1u\n')
    path = tmp_path / 'manifest.json'; data = json.loads(path.read_text())
    data['files']['install/include/rtostwin/build_config.h'] = hashlib.sha256(header.read_bytes()).hexdigest()
    data['sdk_artifact_id'] = hashlib.sha256(canonical_bytes({'identity': data['identity'], 'files': data['files']})).hexdigest()
    path.write_text(json.dumps(data))
    with pytest.raises(ManifestError, match='header'):
        inspect_artifact(path)


def test_inspection_rejects_rehashed_truncated_archive(tmp_path):
    from rtostwin_cli.manifest import ManifestError, inspect_artifact
    from rtostwin_cli.config import canonical_bytes
    package(tmp_path)
    archive = tmp_path / 'install/lib/librtostwin.a'; archive.write_bytes(b'!<arch>\ninvalid')
    path = tmp_path / 'manifest.json'; data = json.loads(path.read_text())
    data['files']['install/lib/librtostwin.a'] = hashlib.sha256(archive.read_bytes()).hexdigest()
    data['sdk_artifact_id'] = hashlib.sha256(canonical_bytes({'identity': data['identity'], 'files': data['files']})).hexdigest()
    path.write_text(json.dumps(data))
    with pytest.raises(ManifestError, match='archive'):
        inspect_artifact(path)


def test_inspection_rejects_manifest_missing_compiler_flags(tmp_path):
    from rtostwin_cli.manifest import ManifestError, inspect_artifact
    from rtostwin_cli.config import canonical_bytes
    package(tmp_path)
    path = tmp_path / 'manifest.json'; data = json.loads(path.read_text())
    del data['identity']['compile_flags']
    data['sdk_artifact_id'] = hashlib.sha256(canonical_bytes({'identity': data['identity'], 'files': data['files']})).hexdigest()
    path.write_text(json.dumps(data))
    with pytest.raises(ManifestError, match='identity'):
        inspect_artifact(path)

@pytest.mark.parametrize('abi,vfp,flags,valid', [
    ('hard', 1, 0, True), ('hard', None, 0, False),
    ('hard', 1, 0x200, False), ('softfp', None, 0, True),
    ('soft', None, 0x600, False), ('soft', 3, 0, True),
])
def test_arm_calling_convention_attributes(abi, vfp, flags, valid):
    from types import SimpleNamespace
    from rtostwin_cli.manifest import ManifestError, _verify_arm_attributes
    config = SimpleNamespace(cpu='cortex-m4', float_abi=abi)
    if valid:
        _verify_arm_attributes(elf_object(vfp=vfp, flags=flags), config)
    else:
        with pytest.raises(ManifestError):
            _verify_arm_attributes(elf_object(vfp=vfp, flags=flags), config)


def test_pinned_compiler_objects_have_checked_attributes(tmp_path):
    import shutil
    import subprocess
    from types import SimpleNamespace
    from rtostwin_cli.manifest import ManifestError, _verify_arm_attributes
    pinned = Path('D:/rtostwin-tools/arm-13.3/extracted/arm-gnu-toolchain-13.3.rel1-mingw-w64-i686-arm-none-eabi/bin/arm-none-eabi-gcc.exe')
    compiler = str(pinned) if pinned.is_file() else shutil.which('arm-none-eabi-gcc')
    if not compiler:
        pytest.skip('Arm compiler not provisioned')
    source = tmp_path / 'input.c'; source.write_text('int f(void) { return 1; }')
    for abi in ('soft', 'softfp', 'hard'):
        output = tmp_path / (abi + '.o')
        args = [compiler, '-c', str(source), '-mcpu=cortex-m4', '-mthumb', '-mfloat-abi=' + abi, '-o', str(output)]
        if abi != 'soft':
            args.append('-mfpu=fpv4-sp-d16')
        subprocess.run(args, check=True, capture_output=True)
        elf = output.read_bytes()
        _verify_arm_attributes(elf, SimpleNamespace(cpu='cortex-m4', float_abi=abi))
        with pytest.raises(ManifestError):
            _verify_arm_attributes(elf, SimpleNamespace(cpu='cortex-m3', float_abi=abi))
        with pytest.raises(ManifestError):
            _verify_arm_attributes(elf, SimpleNamespace(cpu='cortex-m4', float_abi='soft' if abi == 'hard' else 'hard'))

@pytest.mark.parametrize('change', [{'object_capacity': True}, {'object_capacity': 33}, {'unrecognized': 1}])
def test_normalized_optional_object_capacity_remains_strict(change):
    from rtostwin_cli.manifest import _configuration, ManifestError
    config={'schema_version':1,'build':{'cpu':'cortex-m4','float_abi':'soft','fpu':'','profile':'minimal'},
            'sdk':{'abi_version':1,'record_capacity':16,'frame_bytes':128,'compiled_categories':1},
            'rtos':{'kind':'none','version':''}}
    config['sdk'].update(change)
    with pytest.raises(ManifestError):
        _configuration({'configuration':config,'abi_version':1,'config_fingerprint':1153871760})
