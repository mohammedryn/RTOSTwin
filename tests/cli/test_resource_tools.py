"""Resource reports must measure linked bytes, not infer costs from object names."""
from pathlib import Path
import importlib.util
import json
import struct
import shutil
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[2]


def load_tool(name):
    path = ROOT / "tools" / (name + ".py")
    assert path.is_file(), f"Missing resource tool: {path}"
    spec = importlib.util.spec_from_file_location("tools." + name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules["tools." + name] = module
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


def test_map_attribution_covers_renamed_lifecycle_and_distinct_addresses(tmp_path):
    tool = load_tool("measure_resources")
    enabled = elf32(tmp_path / "enabled.elf")
    baseline = elf32(tmp_path / "baseline.elf", text=8, data=2, bss=3, retained=1)
    enabled_map = tmp_path / "enabled.map"
    enabled_map.write_text("""Discarded input sections
 .bss.discard 0x20000004 0x8 rtostwin.o
Linker script and memory map
 .data.control 0x20000000 0x2 sdk/lifecycle.c.obj
 .data.control 0x20000000 0x2 sdk/lifecycle.c.obj
 .data.config 0x20000002 0x2 sdk/config.o
 .bss.runtime 0x20000004 0x8 sdk/rtostwin.o
 .noinit.state
                0x2000000c 0x6 libsdk.a(transfer.c.obj)
 .noinit.state 0x20000012 0x6 libsdk.a(transfer.c.obj)
 .text.driver 0x08000000 0x10 drivers/shared_uart.o
""")
    baseline_map = tmp_path / "baseline.map"
    baseline_map.write_text("""Linker script and memory map
 .data.control 0x20000000 0x2 sdk/lifecycle.c.obj
 .bss.runtime 0x20000002 0x3 sdk/rtostwin.o
 .noinit.state 0x20000005 0x1 libsdk.a(transfer.c.obj)
 .text.driver 0x08000000 0x8 drivers/shared_uart.o
""")
    report = tool.measure_resources(enabled, baseline, map_path=enabled_map,
                                     baseline_map_path=baseline_map,
                                     selected_objects=["lifecycle", "config", "transfer", "rtostwin", "shared_uart"])
    assert report.attribution["enabled"]["usage"]["static_and_retained_ram_bytes"] == 24
    assert report.attribution["enabled"]["usage"]["flash_bytes"] == 20
    assert report.attribution["incremental"]["flash_bytes"] == 10
    assert report.attribution["enabled"]["input_rows"] == 6
    assert "sdk/lifecycle.c.obj" in report.attribution["enabled"]["matched_objects"]
    assert report.attribution["baseline"]["unmatched_selectors"] == ["config"]
    assert report.incremental.flash_bytes == 10  # image delta stays independent


def test_optional_map_attribution_cannot_silently_claim_coverage(tmp_path):
    tool = load_tool("measure_resources")
    elf = elf32(tmp_path / "image.elf")
    assert tool.measure_resources(elf, elf).attribution is None
    with pytest.raises(ValueError):
        tool.measure_resources(elf, elf, map_path=tmp_path / "missing.map")
    invalid = tmp_path / "invalid.map"
    invalid.write_text("unrecognized map content")
    with pytest.raises(ValueError):
        tool.measure_resources(elf, elf, map_path=invalid, baseline_map_path=invalid)


def elf32_symbols(path):
    """Add an actual undefined malloc symbol table to the exact linked fixture."""
    elf32(path)
    payload = bytearray(path.read_bytes())
    names = b"\0.text\0.data\0.bss\0.noinit\0.shstrtab\0.symtab\0.strtab\0"
    strings = b"\0malloc\0application_callback\0"
    payload[0x180:0x180 + len(names)] = names
    # Existing section rows stay in place, with two new headers and data after them.
    payload[48:50] = struct.pack("<H", 8)
    payload[0x200 + 5 * 40 + 20:0x200 + 5 * 40 + 24] = struct.pack("<I", len(names))
    payload.extend(struct.pack("<IIIIIIIIII", 36, 2, 0, 0, 0x380, 48, 7, 1, 4, 16))
    payload.extend(struct.pack("<IIIIIIIIII", 44, 3, 0, 0, 0x3c0, len(strings), 0, 0, 1, 0))
    payload.extend(b"\0" * (0x380 - len(payload)))
    payload.extend(b"\0" * 16)
    payload.extend(struct.pack("<IIIBBH", 1, 0, 0, 0x12, 0, 0))
    payload.extend(struct.pack("<IIIBBH", 8, 0, 0, 0x12, 0, 0))
    payload.extend(b"\0" * (0x3c0 - len(payload)))
    payload.extend(strings)
    path.write_bytes(payload)
    return path


def test_source_audit_ignores_comments_strings_and_preserves_explicit_coverage(tmp_path):
    tool = load_tool("audit_allocations")
    source = tmp_path / "lifecycle.c"
    source.write_text('/* malloc(8); */\nconst char *s = "free(ptr)";\n// calloc(1, 2)\nvoid start(void) {\n  pvPortMalloc(8);\n}\n')
    result = tool.audit_allocations([source], None, source_only=True)
    assert result.scope == "source-only"
    assert result.source_evidence["files"] == [str(source.resolve())]
    assert result.source_evidence["findings"] == [
        {"path": str(source.resolve()), "line": 5, "name": "pvPortMalloc"}]
    assert result.undefined_symbol_evidence["status"] == "not-run"
    assert result.runtime_interposition_evidence["status"] == "not-run"
    with pytest.raises(ValueError):
        tool.audit_allocations([], None, source_only=True)
    with pytest.raises(FileNotFoundError):
        tool.audit_allocations([tmp_path / "missing.c"], None, source_only=True)


def test_full_audit_separates_source_undefined_and_runtime_evidence(tmp_path):
    tool = load_tool("audit_allocations")
    source = tmp_path / "transfer.c"
    source.write_text("void transfer(void) {}\n")
    result = tool.audit_allocations([source], elf32_symbols(tmp_path / "image.elf"))
    assert result.source_evidence["findings"] == []
    assert result.undefined_symbol_evidence["allocation_symbols"] == ["malloc"]
    assert result.undefined_symbol_evidence["undefined_symbols"] == ["application_callback", "malloc"]
    assert result.runtime_interposition_evidence["status"] == "not-run"
    with pytest.raises((ValueError, FileNotFoundError)):
        tool.audit_allocations([source], tmp_path / "missing.elf")
    with pytest.raises(ValueError):
        tool.audit_allocations([source], None)
    with pytest.raises(ValueError):
        tool.audit_allocations([source], elf32(tmp_path / "stripped.elf"))


def test_map_common_storage_is_not_omitted(tmp_path):
    tool = load_tool("measure_resources")
    elf = elf32(tmp_path / "image.elf")
    map_file = tmp_path / "image.map"
    map_file.write_text("""Linker script and memory map
 .text.start 0x08000000 0x10 app.o
 COMMON 0x20000004 0x8 sdk/lifecycle.o
""")
    report = tool.measure_resources(elf, elf, map_path=map_file, baseline_map_path=map_file)
    assert report.attribution["enabled"]["usage"]["zeroed_ram_bytes"] == 8


def test_stm32_wrappers_delegate_measurement_and_keep_source_scope_explicit(tmp_path):
    powershell = shutil.which("powershell") or shutil.which("pwsh")
    if not powershell:
        pytest.skip("PowerShell is required for Windows compatibility wrapper validation")
    enabled = elf32(tmp_path / "enabled.elf")
    baseline = elf32(tmp_path / "baseline.elf", text=8, data=2, bss=3, retained=1)
    result = subprocess.run([powershell, "-NoProfile", "-File",
                             str(ROOT / "tools/stm32/measure_agent_size.ps1"),
                             "-ElfFile", str(enabled), "-BaselineElfFile", str(baseline)],
                            capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["incremental"]["flash_bytes"] == 10
    result = subprocess.run([powershell, "-NoProfile", "-File",
                             str(ROOT / "tools/stm32/no_malloc_audit.ps1")], capture_output=True, text=True)
    assert result.returncode == 1  # compatibility startup has an allocating xTaskCreate
    assert json.loads(result.stdout)["scope"] == "source-only"
    assert "xTaskCreate" in result.stdout


def test_flash_counts_linked_load_segment_padding(tmp_path):
    tool = load_tool("measure_resources")
    path = elf32(tmp_path / "padded.elf")
    blob = bytearray(path.read_bytes())
    blob[68:76] = struct.pack("<II", 24, 24)  # 16 text bytes + 8 loaded padding
    blob[96:100] = struct.pack("<I", 0x08000020)  # data in a separate flash load range
    path.write_bytes(blob)
    report = tool.measure_resources(path, path)
    assert report.linked.flash_bytes == 28
    assert report.linked.allocated_section_load_bytes == 20
    assert report.linked.load_segment_padding_bytes == 8


def test_default_source_coverage_uses_only_supported_modern_roots(tmp_path):
    tool = load_tool("audit_allocations")
    core = tmp_path / "sdk/src/core"
    recording = tmp_path / "sdk/src/recording"
    protocol = tmp_path / "sdk/src/protocol"
    health = tmp_path / "sdk/src/health"
    cortex = tmp_path / "sdk/ports/cortex_m"
    rtt = tmp_path / "sdk/ports/rtt"
    spi = tmp_path / "sdk/ports/spi"
    flight = tmp_path / "sdk/src/flight"
    freertos = tmp_path / "sdk/adapters/freertos/src"
    core.mkdir(parents=True)
    recording.mkdir(parents=True)
    protocol.mkdir(parents=True)
    health.mkdir(parents=True)
    cortex.mkdir(parents=True)
    rtt.mkdir(parents=True)
    spi.mkdir(parents=True)
    flight.mkdir(parents=True)
    freertos.mkdir(parents=True)
    (core / "lifecycle.c").write_text("void lifecycle(void) {}\n")
    (core / "clock.c").write_text("void clock(void) {}\n")
    (core / "clock32.c").write_text("void clock32(void) {}\n")
    (core / "disabled.c").write_text("void disabled(void) {}\n")
    (recording / "recorder.c").write_text("void record(void) {}\n")
    (protocol / "v2_encoder.c").write_text("void encode(void) {}\n")
    (health / "health.c").write_text("void health(void) {}\n")
    (cortex / "clock_timer.c").write_text("void timer(void) {}\n")
    (rtt / "rtt.c").write_text("void send(void) { malloc(1); }\n")
    (spi / "wire.c").write_text("void wire(void) { malloc(1); }\n")
    (flight / "flight.c").write_text("void capture(void) { malloc(1); }\n")
    (freertos / "trace_hooks.c").write_text("void hook(void) { malloc(1); }\n")
    (core / "third_party").mkdir()
    (core / "third_party/malloc.c").write_text("malloc(1);\n")
    coverage = tool.default_source_coverage(tmp_path)
    assert [Path(path).name for path in coverage["files"]] == ["clock.c", "clock32.c", "disabled.c", "lifecycle.c", "recorder.c", "v2_encoder.c", "health.c", "flight.c", "clock_timer.c", "rtt.c", "wire.c", "trace_hooks.c"]
    assert coverage["missing_roots"] == [str((tmp_path / "sdk/ports/application").resolve()), str((tmp_path / "sdk/ports/stm32f4").resolve())]
    assert coverage["scope"] == "supported modern SDK source roots; excludes compatibility, tests, examples, archives and third-party subtrees"
    result = tool.audit_allocations(coverage["files"], None, source_only=True)
    assert [(Path(item["path"]).name, item["name"]) for item in result.source_evidence["findings"]] == [("flight.c", "malloc"), ("rtt.c", "malloc"), ("wire.c", "malloc"), ("trace_hooks.c", "malloc")]


def test_ram_counts_linker_reserved_padding_between_sections(tmp_path):
    tool = load_tool("measure_resources")
    path = elf32(tmp_path / "padded-ram.elf")
    blob = bytearray(path.read_bytes())
    blob[104:108] = struct.pack("<I", 28)
    blob[0x200 + 3 * 40 + 12:0x200 + 3 * 40 + 16] = struct.pack("<I", 0x20000008)
    blob[0x200 + 4 * 40 + 12:0x200 + 4 * 40 + 16] = struct.pack("<I", 0x20000010)
    path.write_bytes(blob)
    report = tool.measure_resources(path, path)
    assert report.linked.static_and_retained_ram_bytes == 28
    assert report.linked.static_ram_bytes == 16
    assert report.linked.retained_ram_bytes == 12
    assert report.linked.ram_segment_padding_bytes == 4


def test_real_arm_linked_images_match_exact_ram_and_binutils_sections(tmp_path):
    import os
    import re

    compiler = os.environ.get("ARM_NONE_EABI_GCC") or shutil.which("arm-none-eabi-gcc")
    if not compiler:
        pytest.skip("Set ARM_NONE_EABI_GCC for the real cross-linked fixture; synthetic ELF tests always run")
    tool = load_tool("measure_resources")
    audit = load_tool("audit_allocations")
    source = tmp_path / "lifecycle.c"
    source.write_text('''volatile unsigned initialized = 7;
volatile unsigned zeroed[WORDS];
volatile unsigned retained[RETAINED_WORDS] __attribute__((section(".noinit")));
void _start(void) { zeroed[0] = initialized; retained[0] = zeroed[WORDS - 1]; for (;;) {} }
''')
    script = tmp_path / "layout.ld"
    script.write_text('''ENTRY(_start)
MEMORY { FLASH (rx) : ORIGIN = 0x08000000, LENGTH = 64K
         RAM (rwx) : ORIGIN = 0x20000000, LENGTH = 16K }
SECTIONS {
 .text : { *(.text*) *(.rodata*) } > FLASH
 .data : { *(.data*) } > RAM AT> FLASH
 .bss (NOLOAD) : { *(.bss*) *(COMMON) } > RAM
 .noinit (NOLOAD) : { *(.noinit*) } > RAM
}
''')
    for name, words, retained in [("enabled", 2, 3), ("baseline", 1, 1)]:
        obj = tmp_path / (name + "-lifecycle.c.o")
        built = subprocess.run([compiler, "-mcpu=cortex-m4", "-mthumb", "-Os", "-fcommon",
                                "-ffreestanding", "-fno-unwind-tables", "-fno-asynchronous-unwind-tables",
                                f"-DWORDS={words}", f"-DRETAINED_WORDS={retained}",
                                "-c", str(source), "-o", str(obj)], capture_output=True, text=True)
        assert built.returncode == 0, built.stderr
        linked = subprocess.run([compiler, "-mcpu=cortex-m4", "-mthumb", "-nostdlib", str(obj),
                                 "-Wl,--build-id=none", "-Wl,-T," + str(script),
                                 "-Wl,-Map," + str(tmp_path / (name + ".map")),
                                 "-o", str(tmp_path / (name + ".elf"))], capture_output=True, text=True)
        assert linked.returncode == 0, linked.stderr
    report = tool.measure_resources(tmp_path / "enabled.elf", tmp_path / "baseline.elf",
                                     map_path=tmp_path / "enabled.map", baseline_map_path=tmp_path / "baseline.map",
                                     selected_objects=["enabled-lifecycle", "baseline-lifecycle"])
    assert report.linked.initialized_ram_bytes == 4
    assert report.linked.zeroed_ram_bytes == 8
    assert report.linked.retained_ram_bytes == 12
    assert report.incremental.static_and_retained_ram_bytes == 12
    assert report.attribution["enabled"]["usage"]["static_and_retained_ram_bytes"] == 24
    objdump = str(Path(compiler).with_name("arm-none-eabi-objdump" + Path(compiler).suffix))
    dumped = subprocess.run([objdump, "-h", str(tmp_path / "enabled.elf")], capture_output=True, text=True)
    assert dumped.returncode == 0, dumped.stderr
    sections = {match[0]: (int(match[1], 16), int(match[2], 16), int(match[3], 16))
                for match in re.findall(r"\s+\d+\s+(\.[\w.]+)\s+([\da-fA-F]+)\s+([\da-fA-F]+)\s+([\da-fA-F]+)", dumped.stdout)}
    assert sections[".data"] == (4, 0x20000000, 0x08000000 + sections[".text"][0])
    assert report.linked.allocated_section_load_bytes == sections[".text"][0] + 4
    evidence = audit.audit_allocations([source], tmp_path / "enabled.elf")
    assert evidence.undefined_symbol_evidence["allocation_symbols"] == []
    assert evidence.runtime_interposition_evidence["status"] == "not-run"


def elf32_at_zero_with_comment(path):
    """Valid flash-zero image; nonallocated comment bytes share .text's address."""
    elf32(path)
    blob = bytearray(path.read_bytes())
    names = b"\0.text\0.data\0.bss\0.noinit\0.shstrtab\0.comment\0"
    blob[0x180:0x180 + len(names)] = names
    blob[48:50] = struct.pack("<H", 7)
    blob[24:28] = struct.pack("<I", 0)
    blob[60:68] = struct.pack("<II", 0, 0)
    blob[96:100] = struct.pack("<I", 16)
    blob[0x200 + 40 + 12:0x200 + 40 + 16] = struct.pack("<I", 0)
    blob[0x200 + 5 * 40 + 20:0x200 + 5 * 40 + 24] = struct.pack("<I", len(names))
    blob.extend(struct.pack("<IIIIIIIIII", 36, 1, 0, 0, 0x170, 4, 0, 0, 1, 0))
    path.write_bytes(blob)
    return path


@pytest.mark.parametrize("with_output_context", [False, True])
def test_flash_zero_map_never_attributes_nonallocated_comment_bytes(tmp_path, with_output_context):
    tool = load_tool("measure_resources")
    image = elf32_at_zero_with_comment(tmp_path / "zero.elf")
    map_path = tmp_path / "zero.map"
    map_path.write_text("Linker script and memory map\n" +
                        (".text 0x0 0x10\n" if with_output_context else "") +
                        " .text.start 0x0 0x10 application.o\n" +
                        (".comment 0x0 0x4\n" if with_output_context else "") +
                        " .comment 0x0 0x4 sdk/lifecycle.o\n")
    report = tool.measure_resources(image, image, map_path=map_path, baseline_map_path=map_path)
    assert report.linked.flash_bytes == 20
    assert report.attribution["enabled"]["usage"]["flash_bytes"] == 0
    assert report.attribution["enabled"]["matched_objects"] == []


def test_map_output_context_controls_nonallocated_input_rows(tmp_path):
    tool = load_tool("measure_resources")
    image = elf32_at_zero_with_comment(tmp_path / "zero.elf")
    map_path = tmp_path / "zero.map"
    map_path.write_text("""Linker script and memory map
.text 0x0 0x10
 .text.start 0x0 0x10 application.o
.comment 0x0 0x4
 .metadata.custom 0x0 0x4 sdk/lifecycle.o
""")
    report = tool.measure_resources(image, image, map_path=map_path, baseline_map_path=map_path)
    assert report.attribution["enabled"]["usage"]["flash_bytes"] == 0


@pytest.mark.parametrize("field", ["segment_virtual", "segment_physical", "section_virtual"])
def test_elf32_address_overflow_is_rejected_before_accounting(tmp_path, field):
    tool = load_tool("measure_resources")
    path = (elf32_at_zero_with_comment if field == "section_virtual" else elf32)(tmp_path / "overflow.elf")
    blob = bytearray(path.read_bytes())
    if field == "segment_virtual":
        blob[104:108] = struct.pack("<I", 0xffffffff)
    elif field == "segment_physical":
        blob[96:100] = struct.pack("<I", 0xffffffe9)
    else:
        # Nonallocated sections also need valid address ranges, even without PT_LOAD mapping.
        blob[0x200 + 6 * 40 + 12:0x200 + 6 * 40 + 16] = struct.pack("<I", 0xfffffffd)
    path.write_bytes(blob)
    with pytest.raises(ValueError, match="address range"):
        tool.measure_resources(path, path)


def test_elf32_last_addressable_byte_is_valid(tmp_path):
    tool = load_tool("measure_resources")
    path = elf32(tmp_path / "boundary.elf")
    blob = bytearray(path.read_bytes())
    blob[96:100] = struct.pack("<I", 0xffffffe8)  # 24-byte memory span ends exactly at 2**32
    path.write_bytes(blob)
    report = tool.measure_resources(path, path)
    assert report.linked.flash_bytes == 20
    assert report.linked.static_and_retained_ram_bytes == 24


def elf64(path):
    """Equivalent explicit section/segment fixture using ELF64 field widths."""
    elf32(path)
    original = path.read_bytes()
    blob = bytearray(original[:0x200])
    ident = b"\x7fELF\x02\x01\x01" + b"\0" * 9
    blob[:64] = struct.pack("<16sHHIQQQIHHHHHH", ident, 2, 62, 1, 0x08000000,
                            64, 0x200, 0, 64, 56, 2, 64, 6, 5)
    for index in range(2):
        kind, offset, vma, lma, filesz, memsz, flags, align = struct.unpack_from("<IIIIIIII", original, 52 + 32 * index)
        blob[64 + 56 * index:64 + 56 * (index + 1)] = struct.pack("<IIQQQQQQ", kind, flags, offset, vma, lma, filesz, memsz, align)
    for index in range(6):
        row = struct.unpack_from("<IIIIIIIIII", original, 0x200 + 40 * index)
        blob.extend(struct.pack("<IIQQQQIIQQ", *row))
    path.write_bytes(blob)
    return path


@pytest.mark.parametrize("field", ["segment_virtual", "segment_physical", "section_virtual"])
def test_elf64_address_overflow_is_rejected_before_accounting(tmp_path, field):
    tool = load_tool("measure_resources")
    path = elf64(tmp_path / "overflow64.elf")
    blob = bytearray(path.read_bytes())
    if field == "segment_virtual":
        blob[160:168] = struct.pack("<Q", 0xffffffffffffffff)
    elif field == "segment_physical":
        blob[144:152] = struct.pack("<Q", 0xffffffffffffffe9)
    else:
        blob[0x200 + 5 * 64 + 16:0x200 + 5 * 64 + 24] = struct.pack("<Q", 0xffffffffffffffdd)
    path.write_bytes(blob)
    with pytest.raises(ValueError, match="address range"):
        tool.measure_resources(path, path)


def test_elf64_last_addressable_byte_is_valid(tmp_path):
    tool = load_tool("measure_resources")
    path = elf64(tmp_path / "boundary64.elf")
    blob = bytearray(path.read_bytes())
    blob[144:152] = struct.pack("<Q", 0xffffffffffffffe8)
    path.write_bytes(blob)
    report = tool.measure_resources(path, path)
    assert report.linked.flash_bytes == 20
    assert report.linked.static_and_retained_ram_bytes == 24


@pytest.mark.parametrize("wrapped_header", [False, True])
def test_dotless_map_output_section_updates_allocated_context(tmp_path, wrapped_header):
    tool = load_tool("measure_resources")
    image = elf32(tmp_path / "dotless.elf")
    blob = bytearray(image.read_bytes())
    blob[0x180 + 7:0x180 + 13] = b"data\0\0"  # Preserve all later string offsets.
    image.write_bytes(blob)
    map_path = tmp_path / "dotless.map"
    data_header = "data\n  0x20000000 0x4 load address 0x08000010" if wrapped_header else "data 0x20000000 0x4 load address 0x08000010"
    map_path.write_text("Linker script and memory map\n"
                        ".text 0x08000000 0x10\n"
                        " .text.start 0x08000000 0x10 application.o\n" +
                        data_header + "\n .data.control 0x20000000 0x4 sdk/lifecycle.o\n")
    report = tool.measure_resources(image, image, map_path=map_path, baseline_map_path=map_path)
    assert report.attribution["enabled"]["usage"]["initialized_ram_bytes"] == 4
    assert report.attribution["enabled"]["usage"]["flash_bytes"] == 4
    assert report.attribution["enabled"]["matched_objects"] == ["sdk/lifecycle.o"]


def test_all_health_producer_sources_are_in_allocation_audit():
    tool=load_tool('audit_allocations')
    root=Path(__file__).resolve().parents[2]
    coverage=tool.default_source_coverage(root)
    covered={Path(name).resolve() for name in coverage['files']}
    assert {root/'sdk/src/health/health.c',root/'sdk/src/health/runtime.c',root/'sdk/src/health/stack.c',
            root/'sdk/adapters/freertos/src/health.c'} <= covered
