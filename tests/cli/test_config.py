"""Strict schema and semantic configuration contract."""
import hashlib
import json
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'host/cli/src'))


def write_config(tmp_path, extra='', *, name='demo', build='', sdk=''):
    path = tmp_path / 'project with spaces.toml'
    path.write_text(f'''schema_version = 1
[project]
name = '{name}'
source = '.'
[build]
cpu = 'cortex-m4'
toolchain_bin = 'compiler with spaces'
{build}
[sdk]
{sdk}
{extra}
''', encoding='utf-8')
    return path


def test_relative_paths_and_project_text_are_data(tmp_path):
    from rtostwin_cli.config import load_config
    config = load_config(write_config(tmp_path, name='hello; $(touch nope)'))
    assert config.source == tmp_path
    assert config.toolchain_bin == tmp_path / 'compiler with spaces'
    assert config.name == 'hello; $(touch nope)'
    assert config.profile == 'minimal'


@pytest.mark.parametrize('extra,build,sdk', [
    ('unknown = 1', '', ''), ('[surprise]\nx=1', '', ''),
    ('', 'unknown=1', ''), ('', '', 'unknown=1'),
    ('[rtos]\nkind="none"\nunknown=1', '', ''),
])
def test_unknown_fields_fail(tmp_path, extra, build, sdk):
    from rtostwin_cli.config import ConfigError, load_config
    with pytest.raises(ConfigError, match='unknown'):
        load_config(write_config(tmp_path, extra, build=build, sdk=sdk))


@pytest.mark.parametrize('sdk', ['record_capacity=true', 'abi_version=false', 'compiled_categories="1"'])
def test_integer_fields_reject_boolean_and_strings(tmp_path, sdk):
    from rtostwin_cli.config import ConfigError, load_config
    with pytest.raises(ConfigError, match='integer'):
        load_config(write_config(tmp_path, sdk=sdk))


@pytest.mark.parametrize('build,sdk,fragment', [
    ('profile="full"', '', 'minimal'), ('float_abi="hard"', '', 'FPU'),
    ('float_abi="soft"\nfpu="fpv4-sp-d16"', '', 'FPU'),
    ('cpu="bad"', '', 'CPU'), ('', 'abi_version=2', 'ABI'),
    ('', 'record_capacity=0', 'record_capacity'), ('', 'frame_bytes=53', 'frame_bytes'),
    ('', 'compiled_categories=4294967296', 'compiled_categories'),
    ('', 'compiled_categories=2', 'application'),
])
def test_semantic_errors_are_reported(tmp_path, build, sdk, fragment):
    from rtostwin_cli.config import load_config, validate_config
    path = write_config(tmp_path, sdk=sdk)
    if build.startswith('cpu='):
        path.write_text(path.read_text().replace("cpu = 'cortex-m4'", build))
    else:
        path = write_config(tmp_path, build=build, sdk=sdk)
    report = validate_config(load_config(path))
    assert not report.ok
    assert fragment in ' '.join(report.errors)
    assert report.unavailable_hardware_checks


def test_normalized_digest_ignores_location_format_and_project_name(tmp_path):
    from rtostwin_cli.config import load_config
    a = tmp_path / 'a'; b = tmp_path / 'b'
    a.mkdir(); b.mkdir()
    first = load_config(write_config(a, name='one'))
    second = load_config(write_config(b, name='two', sdk='record_capacity=16'))
    assert first.config_digest == second.config_digest
    encoded = json.dumps(first.normalized(), sort_keys=True, separators=(',', ':')).encode()
    assert first.config_digest == hashlib.sha256(encoded).hexdigest()
    changed = load_config(write_config(b, sdk='record_capacity=17'))
    assert changed.config_digest != first.config_digest


def test_freertos_declared_version_must_be_pinned(tmp_path):
    from rtostwin_cli.config import load_config, validate_config
    config = load_config(write_config(tmp_path, '[rtos]\nkind="freertos"\nversion="10.0.0"'))
    assert '11.1.0' in ' '.join(validate_config(config).errors)


def test_malformed_or_incomplete_config_is_actionable(tmp_path):
    from rtostwin_cli.config import ConfigError, load_config
    path = tmp_path / 'bad.toml'
    for content in ['[project', 'schema_version=1', 'schema_version=true\n[project]\nname="x"\n[build]\ncpu="cortex-m4"']:
        path.write_text(content)
        with pytest.raises(ConfigError):
            load_config(path)


def test_empty_project_source_is_an_actionable_config_error(tmp_path):
    from rtostwin_cli.config import ConfigError, load_config
    path = write_config(tmp_path)
    path.write_text(path.read_text().replace("source = '.'", "source = ''"))
    with pytest.raises(ConfigError, match='source'):
        load_config(path)

@pytest.mark.parametrize('profile,categories', [('minimal',1),('disabled',0),('trace',15)])
def test_profile_defaults_and_object_capacity(tmp_path, profile, categories):
    from rtostwin_cli.config import load_config, validate_config
    config=load_config(write_config(tmp_path, build=f'profile="{profile}"', sdk='object_capacity=2'))
    assert config.compiled_categories==categories and config.object_capacity==2
    assert validate_config(config).ok
    assert config.normalized()['sdk']['object_capacity']==2

@pytest.mark.parametrize('profile,sdk', [('minimal','record_capacity=17'),('trace','compiled_categories=32'),('health','compiled_categories=32'),('unknown',''),('disabled','compiled_categories=1')])
def test_profile_invalid_combinations(tmp_path, profile, sdk):
    from rtostwin_cli.config import load_config, validate_config
    assert not validate_config(load_config(write_config(tmp_path,build=f'profile="{profile}"',sdk=sdk))).ok


@pytest.mark.parametrize('profile', ['trace', 'disabled'])
def test_nonminimal_default_object_capacity_is_normalized(tmp_path, profile):
    from rtostwin_cli.config import load_config
    config=load_config(write_config(tmp_path,build=f'profile="{profile}"'))
    assert config.object_capacity==32
    assert config.normalized()['sdk']['object_capacity']==32

def test_health_profile_defaults_and_trace_opt_in(tmp_path):
    from rtostwin_cli.config import load_config, validate_config
    health=load_config(write_config(tmp_path, build='profile="health"'))
    assert health.compiled_categories==16 and validate_config(health).ok
    trace=load_config(write_config(tmp_path, build='profile="trace"', sdk='compiled_categories=31'))
    assert validate_config(trace).ok

def test_flight_profile_defaults_and_distinct_identity(tmp_path):
    from dataclasses import replace
    from rtostwin_cli.config import load_config, validate_config
    flight = load_config(write_config(tmp_path, build='profile="flight"'))
    assert flight.compiled_categories == 1 and validate_config(flight).ok
    assert flight.config_fingerprint != replace(flight, profile='minimal').config_fingerprint
    assert validate_config(replace(flight, compiled_categories=31)).ok
    assert not validate_config(replace(flight, compiled_categories=32)).ok
