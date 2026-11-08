"""Account bare-metal linked ELF sections and their baseline differences.

Only allocated sections enter totals. PT_LOAD physical addresses establish LMAs,
so an initialized SRAM section consumes both runtime RAM and load-image flash.
This tool does not infer runtime stack high-water marks or board measurements.
"""
from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
import hashlib
import json
from pathlib import Path
import struct
import sys


@dataclass(frozen=True)
class Section:
    name: str
    kind: int
    flags: int
    address: int
    offset: int
    size: int
    link: int
    entry_size: int
    load_address: int | None = None


@dataclass(frozen=True)
class ElfImage:
    path: str
    sha256: str
    bits: int
    endian: str
    machine: int
    sections: tuple[Section, ...]
    data: bytes


def _slice(data, offset, size):
    if offset < 0 or size < 0 or offset + size > len(data):
        raise ValueError("ELF structure extends beyond the file")
    return data[offset:offset + size]


def _cstring(data, offset):
    if offset >= len(data):
        raise ValueError("Invalid ELF string offset")
    end = data.find(b"\0", offset)
    if end < 0:
        raise ValueError("Unterminated ELF string")
    return data[offset:end].decode("utf-8", errors="strict")


def read_elf(path) -> ElfImage:
    """Read a linked ELF32/ELF64 executable, without an external tool dependency."""
    path = Path(path)
    data = path.read_bytes()
    if len(data) < 16 or data[:4] != b"\x7fELF" or data[4] not in (1, 2) or data[5] not in (1, 2):
        raise ValueError(f"Not a supported ELF file: {path}")
    if data[6] != 1:
        raise ValueError("Unsupported ELF identification version")
    bits = 32 if data[4] == 1 else 64
    order = "<" if data[5] == 1 else ">"
    header_fmt = order + ("HHIIIIIHHHHHH" if bits == 32 else "HHIQQQIHHHHHH")
    header = struct.unpack(header_fmt, _slice(data, 16, struct.calcsize(header_fmt)))
    kind, machine, version, _, phoff, shoff, _, ehsize, phsize, phnum, shsize, shnum, names_index = header
    if kind != 2 or version != 1:
        raise ValueError("Resource evidence must be a linked ELF executable (ET_EXEC)")
    if ehsize != 16 + struct.calcsize(header_fmt):
        raise ValueError("Invalid ELF header size")
    section_fmt = order + ("IIIIIIIIII" if bits == 32 else "IIQQQQIIQQ")
    segment_fmt = order + ("IIIIIIII" if bits == 32 else "IIQQQQQQ")
    if not shnum or not phnum or names_index >= shnum or names_index == 0:
        raise ValueError("ELF needs sections and load segments; extended indices are unsupported")
    if shsize != struct.calcsize(section_fmt) or phsize != struct.calcsize(segment_fmt):
        raise ValueError("Invalid ELF section/program header size")
    _slice(data, shoff, shnum * shsize)
    _slice(data, phoff, phnum * phsize)
    rows = [struct.unpack(section_fmt, _slice(data, shoff + i * shsize, shsize)) for i in range(shnum)]
    names_row = rows[names_index]
    if names_row[1] != 3:
        raise ValueError("ELF section-name table is not a string table")
    names = _slice(data, names_row[4], names_row[5])
    segments = []
    for i in range(phnum):
        row = struct.unpack(segment_fmt, _slice(data, phoff + i * phsize, phsize))
        if bits == 32:
            segkind, offset, vma, lma, filesz, memsz, _, _ = row
        else:
            segkind, _, offset, vma, lma, filesz, memsz, _ = row
        if segkind == 1:
            if filesz > memsz:
                raise ValueError("ELF load segment file size exceeds memory size")
            _slice(data, offset, filesz)
            segments.append((offset, vma, lma, filesz, memsz))
    if not segments:
        raise ValueError("No ELF PT_LOAD segments")
    sections = []
    for row in rows:
        name, sectype, flags, address, offset, size, link, _, _, entrysize = row
        label = _cstring(names, name)
        if sectype != 8:
            _slice(data, offset, size)
        load_address = None
        if flags & 2 and size:
            candidates = []
            for poffset, vma, lma, filesz, memsz in segments:
                if vma <= address and address + size <= vma + memsz:
                    if sectype != 8 and not (poffset <= offset and offset + size <= poffset + filesz
                                             and offset - poffset == address - vma):
                        continue
                    candidates.append(lma + address - vma)
            if len(set(candidates)) != 1:
                raise ValueError(f"Missing or ambiguous PT_LOAD mapping for {label}")
            if sectype != 8:
                load_address = candidates[0]
        sections.append(Section(label, sectype, flags, address, offset, size, link, entrysize, load_address))
    if not any(s.flags & 2 and s.size for s in sections):
        raise ValueError("ELF has no allocated section evidence")
    return ElfImage(str(path.resolve()), hashlib.sha256(data).hexdigest(), bits,
                    "little" if order == "<" else "big", machine, tuple(sections), data)


def _union_size(intervals):
    total = 0
    end = -1
    for start, stop in sorted(intervals):
        total += max(0, stop - max(start, end))
        end = max(end, stop)
    return total


@dataclass(frozen=True)
class ResourceUsage:
    flash_bytes: int
    initialized_ram_bytes: int
    zeroed_ram_bytes: int
    static_ram_bytes: int
    retained_ram_bytes: int
    static_and_retained_ram_bytes: int


def _ram_kind(section):
    if section.name == ".noinit" or section.name.startswith(".noinit."):
        return "retained"
    if section.flags & 1 or section.kind == 8 or (section.load_address is not None
                                                 and section.load_address != section.address):
        return "zeroed" if section.kind == 8 else "initialized"
    return None


def _usage(image):
    regions = {key: [] for key in ("flash", "initialized", "zeroed", "retained")}
    for section in image.sections:
        if not section.flags & 2 or not section.size:
            continue
        if section.load_address is not None:
            regions["flash"].append((section.load_address, section.load_address + section.size))
        kind = _ram_kind(section)
        if kind:
            regions[kind].append((section.address, section.address + section.size))
    sizes = {key: _union_size(value) for key, value in regions.items()}
    static = sizes["initialized"] + sizes["zeroed"]
    return ResourceUsage(sizes["flash"], sizes["initialized"], sizes["zeroed"], static,
                         sizes["retained"], static + sizes["retained"])


@dataclass(frozen=True)
class ResourceReport:
    linked: ResourceUsage
    baseline: ResourceUsage
    incremental: ResourceUsage
    incremental_caller_stack_bytes: int | None
    unlinked_rtos_ram_bytes: int | None
    provenance: dict
    scope: str = "bare-metal ELF allocated load-image and runtime sections; no runtime/hardware measurement"


def measure_resources(elf_path, baseline_elf_path, *, incremental_caller_stack_bytes=None,
                      unlinked_rtos_ram_bytes=None) -> ResourceReport:
    """Compare complete linked images; unknown runtime costs stay None, never zero."""
    for value in (incremental_caller_stack_bytes, unlinked_rtos_ram_bytes):
        if value is not None and (not isinstance(value, int) or isinstance(value, bool) or value < 0):
            raise ValueError("Separately supplied RAM costs must be nonnegative integer bytes")
    enabled = read_elf(elf_path)
    baseline = read_elf(baseline_elf_path)
    if (enabled.machine, enabled.bits, enabled.endian) != (baseline.machine, baseline.bits, baseline.endian):
        raise ValueError("Enabled/baseline ELF target formats differ")
    linked_usage, baseline_usage = _usage(enabled), _usage(baseline)
    incremental = ResourceUsage(**{key: value - asdict(baseline_usage)[key]
                                  for key, value in asdict(linked_usage).items()})
    return ResourceReport(linked_usage, baseline_usage, incremental, incremental_caller_stack_bytes,
                          unlinked_rtos_ram_bytes,
                          {"parser": "stdlib ELF32/ELF64 PT_LOAD + section headers",
                           "enabled_elf": enabled.path, "enabled_sha256": enabled.sha256,
                           "baseline_elf": baseline.path, "baseline_sha256": baseline.sha256})


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("elf", type=Path)
    parser.add_argument("--baseline", required=True, type=Path)
    parser.add_argument("--caller-stack-bytes", type=int)
    parser.add_argument("--unlinked-rtos-ram-bytes", type=int)
    args = parser.parse_args(argv)
    try:
        report = measure_resources(args.elf, args.baseline,
                                   incremental_caller_stack_bytes=args.caller_stack_bytes,
                                   unlinked_rtos_ram_bytes=args.unlinked_rtos_ram_bytes)
    except (OSError, ValueError, struct.error) as exc:
        parser.error(str(exc))
    print(json.dumps(asdict(report), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
