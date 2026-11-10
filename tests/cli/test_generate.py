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
    # Reviewed profiles may select owned mode but generation is deliberately unavailable.
    sections=reference_sections(); sections['hardware']['mode']='owned'
    sections['hardware']['grants']=['clock:DWT','pin:PA2','uart:USART2','dma:DMA1:stream6','irq:USART2','irq:DMA1_Stream6']
    owned=replace(cfg, **sections)
    with pytest.raises(GenerationError, match='not yet available'):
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
