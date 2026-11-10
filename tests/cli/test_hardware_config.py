"""Hardware extension normalization and package inspection share one typed contract."""
from copy import deepcopy
from dataclasses import replace
import json
import os
from pathlib import Path
import sys
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'host/cli/src'))
from rtostwin_cli.config import ConfigError, load_config, validate_config
from rtostwin_cli.manifest import ManifestError, _configuration
from test_config import write_config
from test_hardware_schema import reference_sections, ti_reference_sections


def extension_toml(sections):
    def value(item):
        if type(item) is dict: return '{' + ', '.join(k+' = '+value(v) for k, v in item.items()) + '}'
        if type(item) is list: return '[' + ', '.join(value(v) for v in item) + ']'
        return json.dumps(item)
    output = []
    def table(path, data):
        output.append('['+'.'.join(path)+']')
        output.extend(key+' = '+value(v) for key, v in data.items() if type(v) is not dict)
        for key, nested in data.items():
            if type(nested) is dict: table(path+[key], nested)
    for key, data in sections.items(): table([key], data)
    return '\n'.join(output)


def test_extension_changes_full_identity_without_changing_portable_archive_abi(tmp_path):
    path = write_config(tmp_path)
    legacy = load_config(path)
    old_shape = legacy.normalized()
    path.write_text(path.read_text() + extension_toml(reference_sections()))
    configured = load_config(path)
    assert configured.config_fingerprint == legacy.config_fingerprint
    assert configured.config_digest != legacy.config_digest
    assert configured.normalized()['target']['device'] == 'STM32F401RE'
    assert legacy.normalized() == old_shape and 'target' not in old_shape
    report = validate_config(configured)
    assert report.ok and report.coverage


def test_load_reports_extension_field_errors_and_validate_reports_resource_conflicts(tmp_path):
    data = reference_sections(); data['hardware']['clock']['backend_version'] = True
    with pytest.raises(ConfigError, match='backend_version'):
        load_config(write_config(tmp_path, extension_toml(data)))
    data = reference_sections()
    data['hardware']['reservations'] = [{'id': 'pin:PA2', 'owner': 'console', 'access': 'exclusive'}]
    config = load_config(write_config(tmp_path, extension_toml(data)))
    assert any('pin:PA2' in error for error in validate_config(config).errors)


def test_inspector_reconstructs_strict_extended_shape(tmp_path):
    config = load_config(write_config(tmp_path, extension_toml(reference_sections())))
    identity = {'configuration': config.normalized(), 'config_fingerprint': config.config_fingerprint,
                'abi_version': config.abi_version}
    assert _configuration(identity).normalized() == config.normalized()
    corrupted = deepcopy(identity)
    corrupted['configuration']['hardware']['clock']['unexpected'] = 'kept'
    with pytest.raises(ManifestError, match='configuration|hardware'):
        _configuration(corrupted)
    corrupted = deepcopy(identity)
    corrupted['configuration']['hardware'].pop('grants')
    with pytest.raises(ManifestError, match='canonical|configuration'):
        _configuration(corrupted)


def test_profile_cannot_be_selected_with_a_different_cpu(tmp_path):
    path = write_config(tmp_path, extension_toml(reference_sections()))
    path.write_text(path.read_text().replace("cpu = 'cortex-m4'", "cpu = 'cortex-m0plus'"))
    assert any('build.cpu' in error for error in validate_config(load_config(path)).errors)


@pytest.mark.parametrize('sections,cpu', [(reference_sections, 'cortex-m4'), (ti_reference_sections, 'cortex-m0plus')])
def test_actual_extended_package_keeps_archive_bytes_and_changes_full_identity(tmp_path, sections, cpu):
    from rtostwin_cli.build import build_sdk
    from rtostwin_cli.manifest import inspect_artifact
    compiler = os.environ.get('ARM_NONE_EABI_GCC')
    if not compiler or not Path(compiler).is_file():
        pytest.skip('Actual Arm compiler required for extended package identity')
    root = Path(__file__).resolve().parents[2]
    config = replace(load_config(write_config(tmp_path, extension_toml(sections()))),
                     source=root, cpu=cpu, toolchain_bin=Path(compiler).parent)
    extended = build_sdk(config, tmp_path/'extended package')
    legacy = build_sdk(replace(config, target=None, recorder=None, hardware=None), tmp_path/'legacy package')
    assert extended.data['files']['install/lib/librtostwin.a'] == legacy.data['files']['install/lib/librtostwin.a']
    assert extended.sdk_artifact_id != legacy.sdk_artifact_id
    assert extended.data['identity']['config_fingerprint'] == legacy.data['identity']['config_fingerprint']
    assert inspect_artifact(tmp_path/'extended package').data['identity']['configuration'] == config.normalized()
    assert inspect_artifact(tmp_path/'legacy package').data['identity']['configuration'].get('hardware') is None

@pytest.mark.parametrize('section', ['build', 'sdk', 'rtos'])
@pytest.mark.parametrize('invalid', [None, [], 'invalid', 3])
def test_manifest_rejects_non_mapping_legacy_sections(tmp_path, section, invalid):
    config = load_config(write_config(tmp_path, extension_toml(reference_sections())))
    identity = {'configuration': config.normalized(), 'config_fingerprint': config.config_fingerprint,
                'abi_version': config.abi_version}
    identity['configuration'][section] = invalid
    with pytest.raises(ManifestError):
        _configuration(identity)


def test_schema_panic_fields_match_runtime_with_hardware(tmp_path):
    schema = json.loads((Path(__file__).resolve().parents[2]/'hardware/schema/rtostwin.schema.json').read_text())
    fields = schema['properties']['sdk']['properties']
    assert {'panic_capture', 'retain_history', 'retain_history_capacity'} <= fields.keys()
    path = write_config(tmp_path, extension_toml(reference_sections()))
    text = path.read_text().replace('[build]', '[build]\nprofile = "trace"')
    text = text.replace('[sdk]', '[sdk]\npanic_capture = 1\nretain_history = 1\nretain_history_capacity = 8')
    path.write_text(text)
    config = load_config(path)
    assert validate_config(config).ok
    assert _configuration({'configuration': config.normalized(), 'config_fingerprint': config.config_fingerprint,
                           'abi_version': config.abi_version}).normalized() == config.normalized()
