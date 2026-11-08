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


def package(tmp_path):
    from rtostwin_cli.manifest import create_manifest
    archive = tmp_path / 'install/lib/librtostwin.a'
    archive.parent.mkdir(parents=True)
    elf = bytearray(52)
    elf[:7] = b'\x7fELF\x01\x01\x01'
    struct.pack_into('<HHI', elf, 16, 1, 40, 1)
    archive_header = f'{"config.c.obj/":<16}{0:<12}{0:<6}{0:<6}{"100644":<8}{len(elf):<10}`\n'.encode()
    archive.write_bytes(b'!<arch>\n' + archive_header + elf)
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
