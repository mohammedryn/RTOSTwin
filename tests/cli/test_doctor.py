"""Tool discovery and CLI failures exercise real subprocess boundaries."""
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'host/cli/src'))


def test_missing_compiler_is_nonzero_and_not_hardware_success(tmp_path):
    from rtostwin_cli.config import load_config
    from rtostwin_cli.doctor import doctor
    from test_config import write_config
    report = doctor(load_config(write_config(tmp_path)))
    assert not report.ok
    assert 'compiler' in ' '.join(report.errors).lower()
    assert report.unavailable_hardware_checks


def test_discovery_resolves_absolute_path_with_spaces(tmp_path):
    from rtostwin_cli.doctor import resolve_tool
    folder = tmp_path / 'tools with spaces'; folder.mkdir()
    tool = folder / ('probe.exe' if sys.platform == 'win32' else 'probe')
    tool.write_bytes(b'placeholder')
    tool.chmod(0o755)
    assert resolve_tool('probe', str(folder)) == tool.resolve()






def test_unpinned_tool_version_is_an_error(tmp_path, monkeypatch):
    from rtostwin_cli.config import load_config
    import rtostwin_cli.doctor as module
    from test_config import write_config
    probe = tmp_path / 'compiler.exe'; probe.write_bytes(b'fixture')
    monkeypatch.setattr(module, 'resolve_tool', lambda *args: probe)
    monkeypatch.setattr(module, '_query', lambda args: '12.0.0')
    report = module.doctor(load_config(write_config(tmp_path)))
    assert any('compiler version mismatch' in error for error in report.errors)


def test_freertos_wrong_checkout_commit_is_rejected(tmp_path, monkeypatch):
    from rtostwin_cli.config import load_config
    import rtostwin_cli.doctor as module
    from test_config import write_config
    kernel = tmp_path / 'kernel'; kernel.mkdir(); (kernel / '.git').mkdir()
    config = load_config(write_config(tmp_path, '[rtos]\nkind="freertos"\nversion="11.1.0"\nkernel_path="kernel"\nport_dir="port"\nconfig_dir="config"'))
    monkeypatch.setattr(module, 'resolve_tool', lambda *args: Path(sys.executable))
    monkeypatch.setattr(module, '_query', lambda args: '0'*40)
    with pytest.raises(ValueError, match='commit mismatch'):
        module.dependency_status(config)
