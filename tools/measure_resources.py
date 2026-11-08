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
import re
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
    load_segments: tuple[tuple[int, int], ...] = ()
    ram_segments: tuple[tuple[int, int], ...] = ()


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



def _check_address_range(start, size, bits, label):
    # Half-open ranges may end exactly one past the last representable byte.
    if start + size > 1 << bits:
        raise ValueError(f"ELF{bits} {label} address range exceeds its address space")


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
            segkind, offset, vma, lma, filesz, memsz, segflags, _ = row
        else:
            segkind, segflags, offset, vma, lma, filesz, memsz, _ = row
        if segkind == 1:
            if filesz > memsz:
                raise ValueError("ELF load segment file size exceeds memory size")
            _check_address_range(vma, memsz, bits, "load segment virtual")
            _check_address_range(lma, memsz, bits, "load segment physical")
            _slice(data, offset, filesz)
            segments.append((offset, vma, lma, filesz, memsz, segflags))
    if not segments:
        raise ValueError("No ELF PT_LOAD segments")
    sections = []
    for row in rows:
        name, sectype, flags, address, offset, size, link, _, _, entrysize = row
        label = _cstring(names, name)
        _check_address_range(address, size, bits, f"section {label} virtual")
        if sectype != 8:
            _slice(data, offset, size)
        load_address = None
        if flags & 2 and size:
            candidates = []
            for poffset, vma, lma, filesz, memsz, _ in segments:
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
                    "little" if order == "<" else "big", machine, tuple(sections), data,
                    tuple((lma, lma + filesz) for _, _, lma, filesz, _, _ in segments if filesz),
                    tuple((vma, vma + memsz) for _, vma, lma, _, memsz, flags in segments
                          if memsz and (flags & 2 or vma != lma or any(
                              s.flags & 2 and s.kind == 8 and vma <= s.address < vma + memsz for s in sections))))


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
    allocated_section_load_bytes: int
    load_segment_padding_bytes: int
    initialized_ram_bytes: int
    zeroed_ram_bytes: int
    static_ram_bytes: int
    ram_segment_padding_bytes: int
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
    section_ram = sizes["initialized"] + sizes["zeroed"] + sizes["retained"]
    total_ram = _union_size(image.ram_segments) if image.ram_segments else section_ram
    static = total_ram - sizes["retained"]
    flash = _union_size(image.load_segments) if image.load_segments else sizes["flash"]
    return ResourceUsage(flash, sizes["flash"], flash - sizes["flash"], sizes["initialized"], sizes["zeroed"], static,
                         total_ram - section_ram, sizes["retained"], total_ram)


@dataclass(frozen=True)
class ResourceReport:
    linked: ResourceUsage
    baseline: ResourceUsage
    incremental: ResourceUsage
    incremental_caller_stack_bytes: int | None
    unlinked_rtos_ram_bytes: int | None
    provenance: dict
    attribution: dict | None = None
    scope: str = "bare-metal ELF allocated load-image and runtime sections; no runtime/hardware measurement"


# Explicit attribution coverage: portable lifecycle/config/transfer and legacy v1.
# Application entry points such as main.o are deliberately not SDK ownership.
DEFAULT_OBJECTS = ("lifecycle", "config", "transfer", "rtostwin", "measurement", "snapshot",
                   "encoder", "framer", "transport", "profiler", "hooks", "dwt", "uart_dma")


def _object_stem(reference):
    member = reference.rsplit("(", 1)[-1].rstrip(")")
    name = member.replace("\\", "/").rsplit("/", 1)[-1]
    return re.sub(r"(?:\.c)?\.(?:obj|o)$", "", name)


def _attribute_map(image, path, selectors):
    path = Path(path)
    raw = path.read_bytes()
    text = raw.decode("utf-8-sig")
    marker = "Linker script and memory map"
    if marker not in text:
        raise ValueError(f"GNU ld map lacks linked-section heading: {path}")
    text = text.split(marker, 1)[1]
    row_pattern = re.compile(r"^\s+((?:\.[^\s]+)|COMMON)\s+(0x[0-9a-fA-F]+)\s+(0x[0-9a-fA-F]+)\s+(.+?)\s*$")
    continued = re.compile(r"^\s+(0x[0-9a-fA-F]+)\s+(0x[0-9a-fA-F]+)\s+(.+?)\s*$")
    sections = []
    matched, seen, pending = set(), {}, None
    parsed = 0
    output_section = None
    for line in text.splitlines():
        # GNU ld output sections begin at column zero; names need no leading dot.
        # Resolve their identities against ELF sections before classifying inputs.
        output_match = re.match(r"^([^\s]+)(?:\s+0x[0-9a-fA-F]+\s+0x[0-9a-fA-F]+(?:\s.*)?)?\s*$", line)
        if output_match:
            candidates = [s for s in image.sections if s.name == output_match.group(1)]
            if len(candidates) > 1:
                raise ValueError("Ambiguous ELF output-section identity in map")
            output_section = candidates[0] if candidates else None
            pending = None
            continue
        match = row_pattern.match(line)
        if match:
            section_name, addr, size, obj = match.groups()
        elif pending and continued.match(line):
            section_name = pending
            addr, size, obj = continued.match(line).groups()
        else:
            pending_match = re.match(r"^\s+((?:\.[^\s]+)|COMMON)\s*$", line)
            pending = pending_match.group(1) if pending_match else None
            continue
        pending = None
        if not re.search(r"\.(?:o|obj)(?:\))?$", obj):
            continue
        address, size = int(addr, 16), int(size, 16)
        if not size:
            continue
        if output_section is not None:
            if not output_section.flags & 2:
                continue  # A nonallocated output can overlap flash-at-zero VMAs.
            container_candidates = [output_section]
        else:
            # Headerless fixture/maps cannot use address overlap to override an
            # explicitly identified nonallocated section. Such rows have no cost.
            if any(not s.flags & 2 and (section_name == s.name or section_name.startswith(s.name + "."))
                   and s.address <= address and address + size <= s.address + s.size for s in image.sections):
                continue
            container_candidates = image.sections
        containers = [s for s in container_candidates if s.flags & 2 and s.address <= address
                      and address + size <= s.address + s.size]
        if not containers:
            raise ValueError(f"Map allocation outside ELF allocated output section: {section_name} {obj}")
        if len(containers) != 1:
            raise ValueError("Ambiguous map allocation in overlapping ELF sections")
        parsed += 1
        if _object_stem(obj) not in selectors:
            continue
        key = section_name, address, obj
        if key in seen:
            if seen[key] != size:
                raise ValueError("Conflicting duplicate map allocation sizes")
            continue
        seen[key] = size
        matched.add(obj)
        container = containers[0]
        lma = None if container.load_address is None else container.load_address + address - container.address
        # Classification follows the linked output section, not input-section names.
        sections.append(Section(container.name, container.kind, container.flags, address, 0, size, 0, 0, lma))
    if not parsed:
        raise ValueError(f"No linked input-object section rows recognized: {path}")
    usage = _usage(ElfImage(str(path), "", image.bits, image.endian, image.machine, tuple(sections), b""))
    return {"map": str(path.resolve()), "sha256": hashlib.sha256(raw).hexdigest(),
            "selected_object_stems": list(selectors), "matched_objects": sorted(matched),
            "unmatched_selectors": [name for name in selectors if name not in {_object_stem(obj) for obj in matched}],
            "input_rows": len(seen), "usage": asdict(usage)}


def measure_resources(elf_path, baseline_elf_path, *, incremental_caller_stack_bytes=None,
                      unlinked_rtos_ram_bytes=None, map_path=None, baseline_map_path=None,
                      selected_objects=None) -> ResourceReport:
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
    attribution = None
    if (map_path is None) != (baseline_map_path is None):
        raise ValueError("Map attribution requires both enabled and baseline map inputs")
    if map_path is not None:
        selectors = tuple(DEFAULT_OBJECTS if selected_objects is None else selected_objects)
        if not selectors or any(not isinstance(item, str) or not item for item in selectors):
            raise ValueError("Map attribution requires explicit nonempty object coverage")
        enabled_objects = _attribute_map(enabled, map_path, selectors)
        baseline_objects = _attribute_map(baseline, baseline_map_path, selectors)
        attribution = {"enabled": enabled_objects, "baseline": baseline_objects,
                       "incremental": {key: value - baseline_objects["usage"][key]
                                       for key, value in enabled_objects["usage"].items()},
                       "scope": "selected input-object sections only; complete image delta includes all shared-driver/library changes"}
    return ResourceReport(linked_usage, baseline_usage, incremental, incremental_caller_stack_bytes,
                          unlinked_rtos_ram_bytes,
                          {"parser": "stdlib ELF32/ELF64 PT_LOAD + section headers",
                           "enabled_elf": enabled.path, "enabled_sha256": enabled.sha256,
                           "baseline_elf": baseline.path, "baseline_sha256": baseline.sha256}, attribution)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("elf", type=Path)
    parser.add_argument("--baseline", required=True, type=Path)
    parser.add_argument("--map", dest="map_path", type=Path)
    parser.add_argument("--baseline-map", type=Path)
    parser.add_argument("--object", dest="selected_objects", action="append",
                        help="exact object stem (e.g. lifecycle), repeat for every selected/shared driver")
    parser.add_argument("--caller-stack-bytes", type=int)
    parser.add_argument("--unlinked-rtos-ram-bytes", type=int)
    args = parser.parse_args(argv)
    try:
        report = measure_resources(args.elf, args.baseline,
                                   incremental_caller_stack_bytes=args.caller_stack_bytes,
                                   unlinked_rtos_ram_bytes=args.unlinked_rtos_ram_bytes,
                                   map_path=args.map_path, baseline_map_path=args.baseline_map,
                                   selected_objects=args.selected_objects)
    except (OSError, ValueError, struct.error) as exc:
        parser.error(str(exc))
    print(json.dumps(asdict(report), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
