"""Actual flight archives and rehashed feature/header rejection."""
from dataclasses import replace
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys

import pytest
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'host/cli/src'))
from rtostwin_cli.build import build_sdk
from rtostwin_cli.config import ProjectConfig, canonical_bytes
from rtostwin_cli.manifest import ManifestError, inspect_artifact



@pytest.fixture(scope='module')
def packages(tmp_path_factory):
    supplied = os.environ.get('ARM_NONE_EABI_GCC')
    if not supplied:
        pytest.skip('Actual Arm compiler required for flight archive inspection')
    area = tmp_path_factory.mktemp('flight-packages')
    config = ProjectConfig(path=area/'p.toml', name='flight', source=ROOT,
                           cpu='cortex-m4', toolchain_bin=Path(supplied).parent,
                           profile='flight', compiled_categories=1)
    build_sdk(config, area/'flight')
    build_sdk(replace(config, profile='minimal'), area/'minimal')
    return area


def test_actual_flight_archive_and_feature_off_identity(packages):
    assert inspect_artifact(packages/'flight').data['identity']['configuration']['build']['profile'] == 'flight'
    assert inspect_artifact(packages/'minimal').data['identity']['configuration']['build']['profile'] == 'minimal'


@pytest.mark.parametrize('mutation', ['missing_header', 'changed_header', 'inactive_guard', 'feature_off_archive'])
def test_rehashed_flight_package_rejects_missing_contract(packages, tmp_path, mutation):
    package = tmp_path/'package'
    shutil.copytree(packages/'flight', package)
    manifest = package/'manifest.json'
    data = json.loads(manifest.read_text())
    name = 'install/include/rtostwin/flight.h'
    if mutation == 'missing_header':
        (package/name).unlink()
        del data['files'][name]
    else:
        if mutation == 'changed_header':
            (package/name).write_text('/* No callable flight contract. */\n')
        elif mutation == 'inactive_guard':
            name = 'install/include/rtostwin/build_config.h'
            text = (package/name).read_text()
            marker = '#if defined(RTOSTWIN_PROFILE) && RTOSTWIN_PROFILE != 4'
            assert marker in text
            (package/name).write_text(text.replace(marker, '#if 0', 1))
        else:
            name = 'install/lib/librtostwin.a'
            shutil.copyfile(packages/'minimal'/name, package/name)
        data['files'][name] = hashlib.sha256((package/name).read_bytes()).hexdigest()
    data['sdk_artifact_id'] = hashlib.sha256(canonical_bytes({'identity': data['identity'], 'files': data['files']})).hexdigest()
    manifest.write_text(json.dumps(data))
    with pytest.raises(ManifestError):
        inspect_artifact(package)
