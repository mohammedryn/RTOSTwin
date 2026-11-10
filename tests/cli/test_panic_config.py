from dataclasses import replace
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'host/cli/src'))
from rtostwin_cli.config import ProjectConfig, validate_config

def test_panic_configuration_is_opt_in_and_fingerprinted():
    base = ProjectConfig(path=Path('.'), name='x', source=ROOT, cpu='cortex-m4', profile='trace', compiled_categories=1)
    original = base.normalized()
    assert 'panic_capture' not in original['sdk']
    panic = replace(base, panic_capture=1)
    history = replace(panic, retain_history=1, retain_history_capacity=8)
    assert validate_config(panic).ok and validate_config(history).ok
    assert len({base.config_fingerprint, panic.config_fingerprint, history.config_fingerprint}) == 3
    assert history.normalized()['sdk']['retain_history_capacity'] == 8
    assert not validate_config(replace(base, retain_history=1)).ok
    assert not validate_config(replace(panic, profile='minimal')).ok
    assert not validate_config(replace(history, retain_history_capacity=0)).ok

def test_enabled_package_contract(tmp_path):
    import os
    import pytest
    from rtostwin_cli.build import build_sdk
    import hashlib
    import json
    from rtostwin_cli.config import canonical_bytes
    from rtostwin_cli.manifest import ManifestError, inspect_artifact
    cc = os.environ.get('ARM_NONE_EABI_GCC')
    if not cc:
        pytest.skip('pinned Arm compiler unavailable')
    cfg = ProjectConfig(path=tmp_path/'p.toml', name='x', source=ROOT, cpu='cortex-m4',
                        toolchain_bin=Path(cc).parent, profile='trace', compiled_categories=1,
                        panic_capture=1, retain_history=1, retain_history_capacity=8)
    build_sdk(cfg, tmp_path/'package')
    package = tmp_path/'package'
    assert inspect_artifact(package).data['identity']['configuration'] == cfg.normalized()
    manifest_path = package/'manifest.json'
    pristine = json.loads(manifest_path.read_text())
    name = 'install/include/rtostwin/build_config.h'
    header = package/name
    original = header.read_text()
    marker = '#if defined(RTOSTWIN_PANIC_CAPTURE)'
    assert marker in original
    header.write_text(original.replace(marker, '#if 0 && defined(RTOSTWIN_PANIC_CAPTURE)', 1))
    data = pristine.copy(); data['files'] = pristine['files'].copy()
    data['files'][name] = hashlib.sha256(header.read_bytes()).hexdigest()
    data['sdk_artifact_id'] = hashlib.sha256(canonical_bytes({'identity': data['identity'], 'files': data['files']})).hexdigest()
    manifest_path.write_text(json.dumps(data))
    with pytest.raises(ManifestError):
        inspect_artifact(package)

def test_enabled_fingerprint_matches_c_header(tmp_path):
    import subprocess
    cfg = ProjectConfig(path=Path('.'), name='x', source=ROOT, cpu='cortex-m4', profile='trace',
                        compiled_categories=1, panic_capture=1, retain_history=1, retain_history_capacity=8)
    source = tmp_path/'fingerprint.c'
    source.write_text('#include <stdio.h>\n#include <rtostwin/config.h>\nint main(void){printf("%lu",(unsigned long)RTOSTWIN_CONFIG_FINGERPRINT);return 0;}\n')
    exe = tmp_path/'fingerprint.exe'
    subprocess.run(['gcc','-I'+str(ROOT/'sdk/include'), '-DRTOSTWIN_PROFILE=2', '-DRTOSTWIN_COMPILED_CATEGORIES=1',
                    '-DRTOSTWIN_PANIC_CAPTURE=1', '-DRTOSTWIN_RETAIN_HISTORY=1', '-DRTOSTWIN_RETAIN_HISTORY_CAPACITY=8',
                    str(source), '-o', str(exe)], check=True)
    assert int(subprocess.check_output([str(exe)],text=True)) == cfg.config_fingerprint

import hashlib
import json
import os
import shutil
import subprocess
import pytest
from rtostwin_cli.build import build_sdk
from rtostwin_cli.config import canonical_bytes
from rtostwin_cli.manifest import ManifestError, inspect_artifact

@pytest.fixture(scope='module')
def enabled_package(tmp_path_factory):
    cc = os.environ.get('ARM_NONE_EABI_GCC')
    if not cc:
        pytest.skip('pinned Arm compiler unavailable')
    area = tmp_path_factory.mktemp('panic-review-package')
    cfg = ProjectConfig(path=area/'p.toml', name='x', source=ROOT, cpu='cortex-m4',
                        toolchain_bin=Path(cc).parent, profile='trace', compiled_categories=1,
                        panic_capture=1, retain_history=1, retain_history_capacity=8)
    package = area/'package'
    build_sdk(cfg, package)
    return package, Path(cc).with_name('arm-none-eabi-ar.exe')

@pytest.mark.parametrize('member', ['panic.c.obj', 'panic_crc.c.obj', 'panic_slot.c.obj',
                                    'panic_validate.c.obj', 'panic_history.c.obj'])
def test_rehashed_package_rejects_missing_panic_implementation(enabled_package, tmp_path, member):
    source, ar = enabled_package
    package = tmp_path/'package'
    shutil.copytree(source, package)
    archive = package/'install/lib/librtostwin.a'
    names = subprocess.check_output([str(ar), 't', str(archive)], text=True).splitlines()
    assert member in names
    subprocess.run([str(ar), 'd', str(archive), member], check=True)
    manifest = package/'manifest.json'
    data = json.loads(manifest.read_text())
    data['files']['install/lib/librtostwin.a'] = hashlib.sha256(archive.read_bytes()).hexdigest()
    data['sdk_artifact_id'] = hashlib.sha256(canonical_bytes({'identity': data['identity'], 'files': data['files']})).hexdigest()
    manifest.write_text(json.dumps(data))
    with pytest.raises(ManifestError):
        inspect_artifact(package)

def test_panic_only_package_remains_inspectable(tmp_path):
    cc = os.environ.get('ARM_NONE_EABI_GCC')
    if not cc:
        pytest.skip('pinned Arm compiler unavailable')
    cfg = ProjectConfig(path=tmp_path/'p.toml', name='x', source=ROOT, cpu='cortex-m4',
                        toolchain_bin=Path(cc).parent, profile='trace', compiled_categories=1,
                        panic_capture=1)
    package = tmp_path/'package'
    build_sdk(cfg, package)
    assert inspect_artifact(package).data['identity']['configuration'] == cfg.normalized()
