"""Build safety and argument-level orchestration contract."""
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'host/cli/src'))


def test_build_rejects_missing_compiler_before_creating_output(tmp_path):
    from rtostwin_cli.config import load_config
    from rtostwin_cli.build import BuildError, build_sdk
    from test_config import write_config
    output = tmp_path / 'out'
    with pytest.raises(BuildError, match='compiler'):
        build_sdk(load_config(write_config(tmp_path)), output)
    assert not output.exists()


def test_cmake_arguments_preserve_spaces_and_never_use_project_name(tmp_path):
    from rtostwin_cli.config import load_config
    from rtostwin_cli.build import configure_arguments
    from test_config import write_config
    config = load_config(write_config(tmp_path, name='hello; touch BAD'))
    args = configure_arguments(config, tmp_path / 'output space', Path('cmake.exe'), Path('ninja space.exe'))
    assert isinstance(args, list)
    assert args[args.index('-S') + 1] == str(tmp_path)
    assert args[args.index('-B') + 1] == str(tmp_path / 'output space/build')
    assert f'-DRTOSTWIN_TOOLCHAIN_BIN={tmp_path / "compiler with spaces"}' in args
    assert not any('touch BAD' in arg for arg in args)
    assert '-DBUILD_TESTING=OFF' in args


def test_runner_uses_argument_array_and_surfaces_subprocess_failure(tmp_path):
    from rtostwin_cli.build import BuildError, run_command
    marker = tmp_path / 'safe spaced.txt'
    run_command([sys.executable, '-c', 'import pathlib,sys;pathlib.Path(sys.argv[1]).write_text(sys.argv[2])', str(marker), '$(echo bad); quoted text'])
    assert marker.read_text() == '$(echo bad); quoted text'
    with pytest.raises(BuildError, match='exit 7'):
        run_command([sys.executable, '-c', 'raise SystemExit(7)'])


def test_equivalent_quoted_output_paths_have_same_functional_flags(tmp_path):
    import json
    from rtostwin_cli.config import load_config
    from rtostwin_cli.build import _compiled_flags
    from test_config import write_config
    config = load_config(write_config(tmp_path))
    outputs = [tmp_path / 'plain', tmp_path / 'with spaces']
    results = []
    for output in outputs:
        (output / 'build').mkdir(parents=True)
        include = str(output / 'build/generated')
        if 'with spaces' in str(output):
            include = f'"{include}"'
        (output / 'build/compile_commands.json').write_text(json.dumps([{'command': f'gcc -I{include} -Os'}]))
        results.append(_compiled_flags(config, output))
    expected = 'gcc -I<output>\\build\\generated -Os' if sys.platform == 'win32' else 'gcc -I<output>/build/generated -Os'
    assert results == [[expected], [expected]]


def test_source_directory_symlinks_cannot_hide_build_inputs(tmp_path):
    from rtostwin_cli.build import BuildError, _tree_files
    root = tmp_path / 'sdk'
    outside = tmp_path / 'outside'
    root.mkdir(); outside.mkdir()
    (outside / 'recorder.c').write_text('int value;')
    try:
        (root / 'core').symlink_to(outside, target_is_directory=True)
    except OSError as error:
        pytest.skip(f'Host does not permit directory symlinks: {error}')
    with pytest.raises(BuildError, match='Symlink'):
        list(_tree_files(root))


def test_symlink_metadata_is_checked_before_file_filter(tmp_path, monkeypatch):
    from rtostwin_cli.build import BuildError, _tree_files
    root = tmp_path / 'sdk'
    directory = root / 'core'
    directory.mkdir(parents=True)
    (directory / 'recorder.c').write_text('int value;')
    original = Path.is_symlink
    # Simulate the filesystem metadata boundary on hosts without symlink privilege.
    monkeypatch.setattr(Path, 'is_symlink', lambda path: path == directory or original(path))
    with pytest.raises(BuildError, match='Symlink'):
        list(_tree_files(root))

@pytest.mark.parametrize('root_name', ['kernel_path', 'port_dir', 'config_dir'])
@pytest.mark.parametrize('overlap', ['same', 'child', 'parent'])
def test_dependency_output_overlap_rejected_before_any_command_or_write(tmp_path, monkeypatch, root_name, overlap):
    from dataclasses import replace
    from rtostwin_cli.config import load_config
    from rtostwin_cli.build import BuildError, build_sdk
    from test_config import write_config
    import rtostwin_cli.build as build
    config = load_config(write_config(tmp_path))
    root = tmp_path / 'dependencies' / root_name / 'input'
    root.mkdir(parents=True)
    config = replace(config, rtos_kind='freertos', **{root_name: root})
    output = {'same': root, 'child': root / 'new', 'parent': root.parent}[overlap]
    monkeypatch.setattr(build, 'doctor', lambda *_: pytest.fail('preflight executed'))
    monkeypatch.setattr(build, 'run_command', lambda *_: pytest.fail('command executed'))
    before = set(tmp_path.rglob('*'))
    with pytest.raises(BuildError, match='overlap'):
        build_sdk(config, output)
    assert set(tmp_path.rglob('*')) == before

@pytest.mark.parametrize('profile,capacity', [('disabled',32),('trace',32),('trace',2),('health',2),('flight',2)])
def test_actual_profile_build_and_inspect(tmp_path,profile,capacity):
    import os
    from rtostwin_cli.config import ProjectConfig
    from rtostwin_cli.build import build_sdk
    from rtostwin_cli.manifest import inspect_artifact
    compiler=Path(os.environ.get('ARM_NONE_EABI_GCC',''))
    if not compiler.is_file(): pytest.skip('Pinned Arm compiler unavailable')
    root=Path(__file__).resolve().parents[2]
    config=ProjectConfig(path=tmp_path/'p.toml',name='fixture',source=root,cpu='cortex-m4',toolchain_bin=compiler.parent,
                         profile=profile,compiled_categories={'disabled':0,'trace':15,'health':16,'flight':1}[profile],object_capacity=capacity)
    result=build_sdk(config,tmp_path/'output')
    inspected=inspect_artifact(tmp_path/'output')
    assert result.data['identity']['configuration']==config.normalized()
    assert result.data['identity']['configuration']['sdk']['object_capacity']==capacity
    assert inspected.data['identity']['config_fingerprint']==config.config_fingerprint


def test_actual_trace_with_health_category_builds_and_inspects(tmp_path):
    import os
    from rtostwin_cli.config import ProjectConfig
    from rtostwin_cli.build import build_sdk
    from rtostwin_cli.manifest import inspect_artifact
    compiler=Path(os.environ.get('ARM_NONE_EABI_GCC',''))
    if not compiler.is_file(): pytest.skip('Pinned Arm compiler unavailable')
    root=Path(__file__).resolve().parents[2]
    config=ProjectConfig(path=tmp_path/'p.toml',name='trace-health',source=root,cpu='cortex-m4',toolchain_bin=compiler.parent,
                         profile='trace',compiled_categories=31,object_capacity=2)
    build_sdk(config,tmp_path/'output')
    assert inspect_artifact(tmp_path/'output').data['identity']['config_fingerprint']==config.config_fingerprint
