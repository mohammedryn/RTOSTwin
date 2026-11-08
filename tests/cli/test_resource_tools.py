"""Resource reports must measure linked bytes, not infer costs from object names."""
from pathlib import Path
import importlib.util
import json
import struct
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[2]


def load_tool(name):
    path = ROOT / "tools" / (name + ".py")
    assert path.is_file(), f"Missing resource tool: {path}"
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def elf32(path, *, text=16, data=4, bss=8, retained=12):
    """Hand-defined bare-metal layout: text at flash, data loads after text."""
    names = b"\0.text\0.data\0.bss\0.noinit\0.shstrtab\0"
    payload = bytearray(0x200)
    ident = b"\x7fELF\x01\x01\x01" + b"\0" * 9
    payload[:52] = struct.pack("<16sHHIIIIIHHHHHH", ident, 2, 40, 1, 0x08000000,
                               52, 0x200, 0, 52, 32, 2, 40, 6, 5)
    payload[52:84] = struct.pack("<IIIIIIII", 1, 0x100, 0x08000000, 0x08000000,
                                 text, text, 5, 1)
    payload[84:116] = struct.pack("<IIIIIIII", 1, 0x140, 0x20000000, 0x08000000 + text,
                                  data, data + bss + retained, 6, 1)
    payload[0x180:0x180 + len(names)] = names
    sections = [(0,) * 10,
                (1, 1, 6, 0x08000000, 0x100, text, 0, 0, 1, 0),
                (7, 1, 3, 0x20000000, 0x140, data, 0, 0, 1, 0),
                (13, 8, 3, 0x20000000 + data, 0x140 + data, bss, 0, 0, 1, 0),
                (18, 8, 3, 0x20000000 + data + bss, 0x140 + data, retained, 0, 0, 1, 0),
                (26, 3, 0, 0, 0x180, len(names), 0, 0, 1, 0)]
    for row in sections:
        payload.extend(struct.pack("<IIIIIIIIII", *row))
    path.write_bytes(payload)
    return path


def test_linked_totals_include_initialized_load_and_retained_ram(tmp_path):
    tool = load_tool("measure_resources")
    enabled = elf32(tmp_path / "enabled.elf")
    baseline = elf32(tmp_path / "baseline.elf", text=8, data=2, bss=3, retained=1)
    result = tool.measure_resources(enabled, baseline)
    assert result.linked.flash_bytes == 20
    assert result.linked.initialized_ram_bytes == 4
    assert result.linked.static_ram_bytes == 12
    assert result.linked.retained_ram_bytes == 12
    assert result.incremental.flash_bytes == 10
    assert result.incremental.static_ram_bytes == 7
    assert result.incremental.retained_ram_bytes == 11
    assert result.incremental.static_and_retained_ram_bytes == 18
    assert result.incremental_caller_stack_bytes is None
    assert result.unlinked_rtos_ram_bytes is None


def test_missing_and_invalid_linked_inputs_are_errors(tmp_path):
    tool = load_tool("measure_resources")
    good = elf32(tmp_path / "good.elf")
    for enabled, baseline in [(tmp_path / "missing", good), (good, tmp_path / "missing")]:
        with pytest.raises((ValueError, FileNotFoundError)):
            tool.measure_resources(enabled, baseline)
    bad = tmp_path / "bad.elf"
    bad.write_bytes(b"not an ELF")
    with pytest.raises(ValueError):
        tool.measure_resources(bad, good)
    blob = bytearray(good.read_bytes())
    blob[16:18] = struct.pack("<H", 1)  # relocatable objects are not linked firmware
    bad.write_bytes(blob)
    with pytest.raises(ValueError):
        tool.measure_resources(bad, good)


def test_cli_missing_baseline_fails_instead_of_reporting_zero(tmp_path):
    tool = ROOT / "tools/measure_resources.py"
    assert tool.is_file(), "Missing measurement CLI"
    result = subprocess.run([sys.executable, str(tool), str(elf32(tmp_path / "enabled.elf")),
                             "--baseline", str(tmp_path / "missing.elf")],
                            capture_output=True, text=True)
    assert result.returncode != 0
    assert "error" in result.stderr.lower()
    assert not result.stdout
