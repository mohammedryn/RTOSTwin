"""Validated, manifest-owned application binding generation."""
from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
from .config import canonical_bytes, validate_config
from .hardware import catalog_root, resolve_hardware
from .render import render, sha


class GenerationError(ValueError):
    pass


@dataclass(frozen=True)
class GenerationManifest:
    data: dict


def _overlap(a, b):
    return a == b or a in b.parents or b in a.parents


def _no_links(path):
    for p in (path, *path.parents):
        if p.is_symlink(): raise GenerationError(f'symlink path unsupported: {p}')


def _previous(output):
    manifest = output/'generation-manifest.json'
    if not manifest.exists():
        if any(output.iterdir()): raise GenerationError('populated output lacks a generation manifest')
        return {}
    if manifest.is_symlink(): raise GenerationError('symlink manifest unsupported')
    try:
        data = json.loads(manifest.read_text(encoding='utf-8'))
        if set(data) != {'schema_version','config_digest','profile_digest','template_hashes','source_hashes','source_notice','outputs'} or type(data['schema_version']) is not int or data['schema_version'] != 1:
            raise ValueError('unknown manifest shape')
        owned = data['outputs']
        if type(owned) is not dict: raise ValueError('invalid output inventory')
        required = {'rtostwin_hardware.c', 'rtostwin_hardware.h', 'rtostwin_project_config.h', 'INTEGRATION.md'}
        optional = {'clock_dwt.c', 'clock_timer.c', 'uplink.c', 'uart_dma.c'}
        if not required <= set(owned) or set(owned) - required - optional or {'clock_dwt.c', 'clock_timer.c'} <= set(owned):
            raise ValueError('incomplete or unknown output inventory')
        for name, digest in owned.items():
            if (type(name) is not str or not re.fullmatch(r'[A-Za-z0-9_.-]+', name) or name == 'generation-manifest.json' or
                type(digest) is not str or not re.fullmatch(r'[0-9a-f]{64}', digest)):
                raise ValueError('invalid owned path or hash')
            p = output/name
            if p.is_symlink() or not p.is_file() or sha(p.read_bytes()) != digest:
                raise ValueError(f'missing or modified generated file: {name}')
        for key in ('config_digest','profile_digest'):
            if type(data[key]) is not str or not re.fullmatch(r'[0-9a-f]{64}',data[key]): raise ValueError('invalid digest')
        for key in ('template_hashes','source_hashes'):
            if type(data[key]) is not dict or not all(type(k) is str and type(v) is str and re.fullmatch(r'[0-9a-f]{64}',v) for k,v in data[key].items()): raise ValueError('invalid input hashes')
        if set(data['template_hashes']) != {'hardware.h.tmpl', 'hardware.c.tmpl'}:
            raise ValueError('unknown template inventory')
        source_names = {'sdk/ports/cortex_m/clock_dwt.c': 'clock_dwt.c',
                        'sdk/ports/cortex_m/clock_timer.c': 'clock_timer.c',
                        'sdk/ports/application/uplink.c': 'uplink.c',
                        'sdk/ports/stm32f4/uart_dma.c': 'uart_dma.c'}
        if set(data['source_hashes']) - set(source_names) or {source_names[k] for k in data['source_hashes']} != set(owned) - required:
            raise ValueError('source and output inventories disagree')
        if data['source_notice'] != 'Selected project sources copied with LF line endings; retain applicable project notices.':
            raise ValueError('unknown source notice')
        return owned
    except (OSError, ValueError, TypeError, json.JSONDecodeError) as exc:
        raise GenerationError(f'invalid generation manifest: {exc}') from exc


def generate_bindings(config, output: Path) -> GenerationManifest:
    report = validate_config(config)
    if not report.ok: raise GenerationError('; '.join(report.errors))
    model = resolve_hardware(config)
    if model.definition.hardware['mode'] != 'application': raise GenerationError('owned generation is not yet available')
    output = Path(output).absolute()
    _no_links(output)
    resolved = output.resolve()
    roots = [config.source, config.kernel_path, config.port_dir, config.config_dir, config.toolchain_bin]
    for root in roots:
        if root is not None and _overlap(resolved, Path(root).resolve()): raise GenerationError('output overlaps source or dependency tree')
    if _overlap(resolved, config.path.resolve()): raise GenerationError('output overlaps configuration')
    if output.exists() and not output.is_dir(): raise GenerationError('output must be a directory')
    try:
        files, templates, sources = render(config, model)
    except (OSError, ValueError) as exc:
        raise GenerationError(str(exc)) from exc
    profile = (catalog_root()/'profiles'/model.definition.target['profile']/'profile.json') if model.profile else None
    data = {'schema_version':1, 'config_digest':config.config_digest,
            'profile_digest':sha(profile.read_bytes() if profile else canonical_bytes(None)), 'template_hashes':templates,
            'source_hashes':sources, 'source_notice':'Selected project sources copied with LF line endings; retain applicable project notices.',
            'outputs':{name:sha(value) for name,value in sorted(files.items())}}
    files['generation-manifest.json'] = (json.dumps(data, indent=2, sort_keys=True) + '\n').encode()
    previous = _previous(output) if output.exists() else {}
    for name in files:
        target = output/name
        if target.is_symlink() or (target.exists() and name not in previous and name != 'generation-manifest.json'):
            raise GenerationError(f'output collision: {name}')
    # Stage all bytes before touching the existing output. Roll back all replaced
    # files on an ordinary write/rename exception; no unrelated paths are touched.
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.rtostwin-stage-', dir=output.parent) as temp:
        stage = Path(temp)
        for name, content in files.items(): (stage/name).write_bytes(content)
        existed = output.exists()
        if not existed: output.mkdir()
        old = {name:(output/name).read_bytes() for name in set(previous) | ({'generation-manifest.json'} if previous else set())}
        touched = []
        try:
            for name in sorted(set(previous)-set(files)):
                (output/name).unlink(); touched.append(name)
            for name in sorted(files, key=lambda x: x == 'generation-manifest.json'):
                os.replace(stage/name, output/name); touched.append(name)
        except BaseException:
            for name in reversed(touched):
                p = output/name
                if name in old: p.write_bytes(old[name])
                elif p.exists(): p.unlink()
            if not existed and not any(output.iterdir()): output.rmdir()
            raise
    return GenerationManifest(data)
