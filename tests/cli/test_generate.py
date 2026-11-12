"""Application binding generation and ownership."""
from pathlib import Path
import sys
from dataclasses import replace
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'host/cli/src'))
from rtostwin_cli.config import ProjectConfig
from test_hardware_schema import reference_sections

ROOT = Path(__file__).resolve().parents[2]

def config(tmp_path):
    sections = reference_sections()
    sections['target'].update(profile='custom', device='custom', package='custom')
    sections['hardware']['clock'] = {'kind':'application', 'backend_version':1, 'application':{'time_callback':'app_time'}}
    sections['hardware']['transport'] = {'kind':'application', 'backend_version':1, 'application':{'tx_callback':'app_tx'}}
    return ProjectConfig(path=tmp_path/'input.toml', name='fixture', source=ROOT, cpu='cortex-m4', **sections)

def test_generation_is_deterministic_and_regenerates_without_touching_user_files(tmp_path):
    from rtostwin_cli.generate import generate_bindings
    cfg = config(tmp_path)
    first = tmp_path/'output with spaces'
    second = tmp_path/'second'
    a = generate_bindings(cfg, first)
    b = generate_bindings(cfg, second)
    assert a.data == b.data
    assert {p.name:p.read_bytes() for p in first.iterdir()} == {p.name:p.read_bytes() for p in second.iterdir()}
    (first/'user.c').write_text('keep')
    generate_bindings(cfg, first)
    assert (first/'user.c').read_text() == 'keep'

def test_modified_owned_file_and_collisions_are_rejected_without_mutation(tmp_path):
    from rtostwin_cli.generate import generate_bindings, GenerationError
    cfg = config(tmp_path); out = tmp_path/'out'
    generate_bindings(cfg, out)
    (out/'rtostwin_hardware.c').write_text('user edit')
    before = {p.name:p.read_bytes() for p in out.iterdir()}
    with pytest.raises(GenerationError, match='modified'):
        generate_bindings(cfg, out)
    assert {p.name:p.read_bytes() for p in out.iterdir()} == before


def test_changed_selection_removes_old_owned_sources_and_preserves_unrelated(tmp_path):
    from rtostwin_cli.generate import generate_bindings
    cfg = config(tmp_path); out = tmp_path/'out'
    h = cfg.hardware.copy()
    h['transport'] = {'kind':'application_uplink','backend_version':1,'application_uplink':{'submit_callback':'send_bytes','context':'uplink_context','completion_mode':'deferred'}}
    generate_bindings(replace(cfg, hardware=h), out)
    assert (out/'uplink.c').exists()
    (out/'user.txt').write_text('preserved')
    generate_bindings(cfg, out)
    assert not (out/'uplink.c').exists()
    assert (out/'user.txt').read_text() == 'preserved'


def test_incomplete_manifest_refused(tmp_path):
    import json
    from rtostwin_cli.generate import generate_bindings, GenerationError
    out=tmp_path/'out'; cfg=config(tmp_path)
    generate_bindings(cfg,out)
    path=out/'generation-manifest.json'; data=json.loads(path.read_text())
    del data['outputs']['rtostwin_hardware.c']
    path.write_text(json.dumps(data))
    with pytest.raises(GenerationError, match='manifest'):
        generate_bindings(cfg,out)

def test_interrupted_replacement_restores_prior_generation(tmp_path, monkeypatch):
    import rtostwin_cli.generate as generation
    cfg=config(tmp_path); out=tmp_path/'out'
    generation.generate_bindings(cfg,out)
    before={p.name:p.read_bytes() for p in out.iterdir()}
    real=generation.os.replace; calls=0
    def fail_once(a,b):
        nonlocal calls
        calls+=1
        if calls==2: raise OSError('injected interruption')
        return real(a,b)
    monkeypatch.setattr(generation.os,'replace',fail_once)
    with pytest.raises(OSError, match='injected'):
        generation.generate_bindings(cfg,out)
    assert {p.name:p.read_bytes() for p in out.iterdir()} == before

def test_refuses_owned_mode_and_callback_collisions_before_writes(tmp_path):
    from rtostwin_cli.generate import generate_bindings, GenerationError
    cfg=config(tmp_path); h=cfg.hardware.copy(); h['mode']='owned'
    # DWT with an application transport has no reviewed owned-init template.
    sections=reference_sections(); sections['hardware']['mode']='owned'
    sections['hardware']['transport']={'kind':'application','backend_version':1,'application':{'tx_callback':'app_tx'}}
    sections['hardware']['grants']=['clock:DWT']
    owned=replace(cfg, **sections)
    with pytest.raises(GenerationError, match='reviewed F401'):
        generate_bindings(owned,tmp_path/'owned')
    h=cfg.hardware.copy(); h['callbacks']={'lock':'rtostwin_port_lock','unlock':'app_unlock'}
    with pytest.raises(GenerationError, match='collide'):
        generate_bindings(replace(cfg,hardware=h),tmp_path/'collision')
    assert not (tmp_path/'owned').exists() and not (tmp_path/'collision').exists()


def test_populated_unowned_output_is_refused(tmp_path):
    from rtostwin_cli.generate import generate_bindings, GenerationError
    out=tmp_path/'out'; out.mkdir(); (out/'personal.c').write_text('mine')
    with pytest.raises(GenerationError,match='populated'):
        generate_bindings(config(tmp_path),out)
    assert (out/'personal.c').read_text()=='mine'

def test_generate_cli_with_spaced_paths(tmp_path, capsys):
    from test_config import write_config
    from test_hardware_config import extension_toml
    from rtostwin_cli.cli import main
    sections=reference_sections()
    path=write_config(tmp_path,extension_toml(sections))
    path.write_text(path.read_text().replace("source = '.'", "source = '"+ROOT.as_posix()+"'"))
    out=tmp_path/'output with spaces'
    assert main(['generate','--config',str(path),'--output',str(out)]) == 0
    assert (out/'generation-manifest.json').is_file()
    assert 'config_digest' in capsys.readouterr().out

def test_selected_sources_are_lf_and_both_input_and_output_hashes_recorded(tmp_path):
    import hashlib
    from rtostwin_cli.generate import generate_bindings
    sections=reference_sections(); cfg=replace(config(tmp_path), **sections)
    out=tmp_path/'out'; manifest=generate_bindings(cfg,out).data
    path='sdk/ports/cortex_m/clock_dwt.c'
    assert manifest['source_hashes'][path] == hashlib.sha256((ROOT/path).read_bytes()).hexdigest()
    for p in out.iterdir():
        assert b'\r\n' not in p.read_bytes()
    assert manifest['outputs']['clock_dwt.c'] == hashlib.sha256((out/'clock_dwt.c').read_bytes()).hexdigest()

def test_missing_template_refused_before_any_output(tmp_path, monkeypatch):
    import rtostwin_cli.render as rendering
    from rtostwin_cli.generate import generate_bindings, GenerationError
    monkeypatch.setattr(rendering,'catalog_root',lambda:tmp_path/'missing-catalog')
    with pytest.raises(GenerationError,match='hardware.h.tmpl'):
        generate_bindings(config(tmp_path),tmp_path/'out')
    assert not (tmp_path/'out').exists()


def test_output_symlink_is_refused_before_writes(tmp_path, monkeypatch):
    from rtostwin_cli.generate import generate_bindings, GenerationError
    out=tmp_path/'out'; original=Path.is_symlink
    monkeypatch.setattr(Path,'is_symlink',lambda p: p == out or original(p))
    with pytest.raises(GenerationError,match='symlink'):
        generate_bindings(config(tmp_path),out)
    assert not out.exists()

def _junction(link, target):
    import os, subprocess
    if os.name != 'nt': pytest.skip('Windows junction regression')
    result=subprocess.run(['cmd','/c','mklink','/J',str(link),str(target)],capture_output=True,text=True)
    assert result.returncode == 0, result.stderr


def test_windows_junction_output_is_rejected_without_writes(tmp_path):
    from rtostwin_cli.generate import generate_bindings, GenerationError
    target=tmp_path/'target'; target.mkdir(); junction=tmp_path/'junction'
    _junction(junction,target)
    assert not junction.is_symlink()
    with pytest.raises(GenerationError, match='reparse|junction|symlink'):
        generate_bindings(config(tmp_path),junction/'out')
    assert list(target.iterdir()) == []


def test_windows_junction_selected_source_is_rejected(tmp_path):
    import shutil
    from rtostwin_cli.generate import generate_bindings, GenerationError
    source=tmp_path/'source'; (source/'sdk/ports/cortex_m').mkdir(parents=True)
    shutil.copy2(ROOT/'sdk/ports/cortex_m/clock_dwt.c',source/'sdk/ports/cortex_m/clock_dwt.c')
    (source/'sdk/ports/stm32f4').mkdir()
    shutil.copy2(ROOT/'sdk/ports/stm32f4/uart_dma.c',source/'sdk/ports/stm32f4/uart_dma.c')
    junction=tmp_path/'source-junction'; _junction(junction,source)
    cfg=replace(config(tmp_path),source=junction,**reference_sections())
    with pytest.raises(GenerationError, match='reparse|junction|symlink'):
        generate_bindings(cfg,tmp_path/'out')
    assert not (tmp_path/'out').exists()


def test_windows_junction_template_is_rejected(tmp_path, monkeypatch):
    import shutil
    import rtostwin_cli.render as rendering
    from rtostwin_cli.generate import generate_bindings, GenerationError
    catalog=tmp_path/'catalog'; (catalog/'templates').mkdir(parents=True)
    target=tmp_path/'templates'; shutil.copytree(ROOT/'hardware/templates/application',target)
    _junction(catalog/'templates/application',target)
    monkeypatch.setattr(rendering,'catalog_root',lambda:catalog)
    with pytest.raises(GenerationError, match='reparse|junction|symlink'):
        generate_bindings(config(tmp_path),tmp_path/'out')
    assert not (tmp_path/'out').exists()


def test_existing_cmake_build_tree_is_rejected_before_writes(tmp_path):
    from rtostwin_cli.generate import generate_bindings, GenerationError
    build=tmp_path/'build'; build.mkdir(); (build/'CMakeCache.txt').write_text('build marker')
    with pytest.raises(GenerationError,match='build'):
        generate_bindings(config(tmp_path),build/'generated')
    assert sorted(p.name for p in build.iterdir()) == ['CMakeCache.txt']


def test_config_source_junction_is_rejected_before_resolution(tmp_path):
    from test_config import write_config
    from rtostwin_cli.config import load_config, ConfigError
    target=tmp_path/'source'; target.mkdir(); junction=tmp_path/'source-junction'; _junction(junction,target)
    p=write_config(tmp_path); p.write_text(p.read_text().replace("source = '.'", "source = 'source-junction'"))
    with pytest.raises(ConfigError,match='reparse|junction|symlink'):
        load_config(p)

def test_existing_nested_build_tree_is_rejected_on_regeneration(tmp_path):
    from rtostwin_cli.generate import generate_bindings, GenerationError
    out=tmp_path/'out'; cfg=config(tmp_path); generate_bindings(cfg,out)
    build=out/'other'/'build'; build.mkdir(parents=True)
    marker=build/'build.ninja'; marker.write_text('personal build')
    before={p.relative_to(out):p.read_bytes() for p in out.rglob('*') if p.is_file()}
    with pytest.raises(GenerationError,match='build'):
        generate_bindings(cfg,out)
    assert {p.relative_to(out):p.read_bytes() for p in out.rglob('*') if p.is_file()} == before

def test_windows_junction_inside_selected_source_is_rejected(tmp_path):
    import shutil
    from rtostwin_cli.generate import generate_bindings, GenerationError
    source=tmp_path/'source'; (source/'sdk/ports').mkdir(parents=True)
    target=tmp_path/'clock'; target.mkdir()
    shutil.copy2(ROOT/'sdk/ports/cortex_m/clock_dwt.c',target/'clock_dwt.c')
    _junction(source/'sdk/ports/cortex_m',target)
    (source/'sdk/ports/stm32f4').mkdir()
    shutil.copy2(ROOT/'sdk/ports/stm32f4/uart_dma.c',source/'sdk/ports/stm32f4/uart_dma.c')
    cfg=replace(config(tmp_path),source=source,**reference_sections())
    before={p.name:p.read_bytes() for p in target.iterdir()}
    with pytest.raises(GenerationError,match='reparse|junction|symlink'):
        generate_bindings(cfg,tmp_path/'out')
    assert not (tmp_path/'out').exists()
    assert {p.name:p.read_bytes() for p in target.iterdir()} == before

@pytest.mark.parametrize('relation', ['same', 'output_child', 'root_child'])
@pytest.mark.parametrize('state', ['absent', 'empty', 'populated'])
def test_declared_build_root_overlap_is_refused_before_writes(tmp_path, relation, state):
    from rtostwin_cli.generate import generate_bindings, GenerationError
    base=tmp_path/'boundary'; root=base/'root'
    if state != 'absent': root.mkdir(parents=True)
    if state == 'populated': (root/'personal.txt').write_text('preserve')
    output={'same':root, 'output_child':root/'generated', 'root_child':base}[relation]
    paths_before=set(tmp_path.rglob('*'))
    before={p.relative_to(tmp_path):p.read_bytes() for p in tmp_path.rglob('*') if p.is_file()}
    with pytest.raises(GenerationError, match='build'):
        generate_bindings(config(tmp_path),output,build_roots=[root])
    assert {p.relative_to(tmp_path):p.read_bytes() for p in tmp_path.rglob('*') if p.is_file()} == before
    assert set(tmp_path.rglob('*')) == paths_before
    assert not (output/'generation-manifest.json').exists()


def test_declared_build_root_checks_all_and_preserves_existing_generation(tmp_path):
    from rtostwin_cli.generate import generate_bindings, GenerationError
    out=tmp_path/'generated'; cfg=config(tmp_path); generate_bindings(cfg,out)
    (out/'personal.txt').write_text('keep')
    before={p.name:p.read_bytes() for p in out.iterdir()}
    with pytest.raises(GenerationError,match='build'):
        generate_bindings(cfg,out,build_roots=[tmp_path/'unrelated',out/'unmarked-build'])
    assert {p.name:p.read_bytes() for p in out.iterdir()} == before


def test_nonoverlapping_declared_build_roots_do_not_change_generated_bytes(tmp_path):
    from rtostwin_cli.generate import generate_bindings
    cfg=config(tmp_path); a=tmp_path/'first'; b=tmp_path/'second'
    one=generate_bindings(cfg,a,build_roots=[tmp_path/'unmarked-build'])
    two=generate_bindings(cfg,b,build_roots=[tmp_path/'different-build',tmp_path/'another'])
    assert one.data == two.data
    assert {p.name:p.read_bytes() for p in a.iterdir()} == {p.name:p.read_bytes() for p in b.iterdir()}


def test_windows_junction_declared_build_root_is_rejected(tmp_path):
    from rtostwin_cli.generate import generate_bindings, GenerationError
    target=tmp_path/'build'; target.mkdir(); junction=tmp_path/'junction'; _junction(junction,target)
    with pytest.raises(GenerationError,match='reparse|junction|symlink'):
        generate_bindings(config(tmp_path),tmp_path/'output',build_roots=[junction/'unmarked'])
    assert list(target.iterdir()) == [] and not (tmp_path/'output').exists()


def test_cli_repeatable_build_roots_reject_overlap(tmp_path,capsys):
    from test_config import write_config
    from test_hardware_config import extension_toml
    from rtostwin_cli.cli import main
    path=write_config(tmp_path,extension_toml(reference_sections()))
    path.write_text(path.read_text().replace("source = '.'", "source = '"+ROOT.as_posix()+"'"))
    out=tmp_path/'build with spaces'/'generated'
    assert main(['generate','--config',str(path),'--output',str(out),
                 '--build-root',str(tmp_path/'other'),'--build-root',str(out.parent)]) == 1
    assert 'build' in capsys.readouterr().err
    assert not out.exists()

def test_cli_nonoverlapping_build_roots_do_not_change_generated_bytes(tmp_path,capsys):
    from test_config import write_config
    from test_hardware_config import extension_toml
    from rtostwin_cli.cli import main
    path=write_config(tmp_path,extension_toml(reference_sections()))
    path.write_text(path.read_text().replace("source = '.'", "source = '"+ROOT.as_posix()+"'"))
    a=tmp_path/'one'; b=tmp_path/'two'
    assert main(['generate','--config',str(path),'--output',str(a)]) == 0
    assert main(['generate','--config',str(path),'--output',str(b),'--build-root',str(tmp_path/'future-build'),
                 '--build-root',str(tmp_path/'other build')]) == 0
    assert {p.name:p.read_bytes() for p in a.iterdir()} == {p.name:p.read_bytes() for p in b.iterdir()}
