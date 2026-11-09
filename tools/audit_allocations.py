"""Supplemental source and ELF undefined-allocation-symbol evidence.

This is not a proof of zero allocation: linked definitions, macros, indirect
calls, libraries, and unexecuted runtime paths need separate investigation.
Runtime interposition is explicitly not performed by this tool.
"""
from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
import hashlib
import json
from pathlib import Path
import re
import struct
import sys

try:
    from .measure_resources import read_elf, _cstring, _slice
except ImportError:
    from measure_resources import read_elf, _cstring, _slice


DEFAULT_ALLOCATION_NAMES = (
    "malloc", "calloc", "realloc", "reallocarray", "free", "aligned_alloc", "memalign", "valloc",
    "pvPortMalloc", "pvPortCalloc", "vPortFree", "pvPortFree",
    "xTaskCreate", "xQueueGenericCreate", "xQueueCreateMutex", "xTimerCreate",
    "xEventGroupCreate", "xStreamBufferGenericCreate",
)

# Explicit source coverage, never recursive globbing into examples or archives.
REPO_ROOT = Path(__file__).resolve().parents[1]
COMPATIBILITY_V1_SOURCES = tuple(REPO_ROOT / "sdk/compat/v1" / name for name in (
    "rtostwin.c", "core/measurement.c", "core/snapshot.c", "core/encoder.c", "core/framer.c",
    "core/transport.c", "core/profiler.c", "freertos/hooks.c", "hal/stm32/dwt.c", "hal/stm32/uart_dma.c",
))


DEFAULT_SOURCE_ROOTS = (
    "sdk/src/core", "sdk/src/recording", "sdk/src/protocol", "sdk/src/health", "sdk/src/flight",
    "sdk/ports/cortex_m", "sdk/ports/application", "sdk/ports/rtt", "sdk/ports/stm32f4", "sdk/ports/spi", "sdk/adapters/freertos/src",
)


def default_source_coverage(repo_root=REPO_ROOT):
    """Enumerate only .c files directly within the explicitly supported module roots."""
    roots = [Path(repo_root).resolve() / name for name in DEFAULT_SOURCE_ROOTS]
    files, missing, empty = [], [], []
    for root in roots:
        if not root.is_dir():
            missing.append(str(root))
            continue
        selected = sorted(root.glob("*.c"))
        if not selected:
            empty.append(str(root))
        files.extend(str(path) for path in selected if path.is_file())
    return {"roots": [str(path) for path in roots], "files": files,
            "missing_roots": missing, "empty_roots": empty,
            "scope": "supported modern SDK source roots; excludes compatibility, tests, examples, archives and third-party subtrees"}


@dataclass(frozen=True)
class AuditResult:
    scope: str
    source_evidence: dict
    undefined_symbol_evidence: dict
    runtime_interposition_evidence: dict


def _source_tokens(text):
    # C translation phase 2 removes escaped newlines before comment recognition.
    # Keep a position map so finding line numbers refer to the original file.
    characters, lines = [], []
    line = 1
    index = 0
    while index < len(text):
        if text[index:index + 2] == "\\\n":
            index += 2
            line += 1
            continue
        characters.append(text[index])
        lines.append(line)
        line += text[index] == "\n"
        index += 1
    joined = "".join(characters)
    pattern = r'/\*.*?\*/|//[^\n]*|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\''
    stripped = re.sub(pattern, lambda match: " " * len(match.group()), joined, flags=re.DOTALL)
    return stripped, lines


def _undefined_symbols(image):
    symbol_tables = [s for s in image.sections if s.kind in (2, 11)]
    if not any(s.kind == 2 for s in symbol_tables):
        raise ValueError("Full audit requires an unstripped ELF .symtab; dynamic symbols alone are incomplete")
    names = set()
    order = "<" if image.endian == "little" else ">"
    fmt = order + ("IIIBBH" if image.bits == 32 else "IBBHQQ")
    size = struct.calcsize(fmt)
    tables = []
    for table in symbol_tables:
        if table.entry_size != size or table.size % size or table.link >= len(image.sections):
            raise ValueError("Invalid ELF symbol table layout")
        strings = image.sections[table.link]
        if strings.kind != 3:
            raise ValueError("ELF symbol table does not link to a string table")
        string_data = _slice(image.data, strings.offset, strings.size)
        for offset in range(table.offset, table.offset + table.size, size):
            row = struct.unpack(fmt, _slice(image.data, offset, size))
            name, index = (row[0], row[5]) if image.bits == 32 else (row[0], row[3])
            if index == 0 and name:
                names.add(_cstring(string_data, name))
        tables.append(table.name)
    return sorted(names), tables


def audit_allocations(source_paths, elf_path, *, source_only=False,
                      allocation_names=DEFAULT_ALLOCATION_NAMES) -> AuditResult:
    """Inspect exactly the named source files, plus ELF undefined symbols unless source-only."""
    paths = list(dict.fromkeys(Path(path).resolve() for path in source_paths))
    names = tuple(dict.fromkeys(allocation_names))
    if not paths or not names or any(not re.fullmatch(r"[A-Za-z_]\w*", name) for name in names):
        raise ValueError("Audit requires a nonempty explicit source list and allocation identifiers")
    if source_only and elf_path is not None:
        raise ValueError("Source-only mode cannot accept an ELF input")
    if not source_only and elf_path is None:
        raise ValueError("Full audit requires an ELF; use --source-only explicitly for source evidence")
    pattern = re.compile(r"\b(" + "|".join(re.escape(name) for name in names) + r")\s*\(")
    findings, hashes = [], {}
    for path in paths:
        raw = path.read_bytes()
        text = raw.decode("utf-8-sig").replace("\r\n", "\n")
        stripped, lines = _source_tokens(text)
        hashes[str(path)] = hashlib.sha256(raw).hexdigest()
        for match in pattern.finditer(stripped):
            findings.append({"path": str(path), "line": lines[match.start()], "name": match.group(1)})
    source = {"status": "scanned", "files": [str(path) for path in paths], "sha256": hashes,
              "allocation_names": list(names), "findings": findings,
              "scope": "call-like identifier references after removing C comments/strings; no preprocessing or call-graph proof"}
    linked = {"status": "not-run", "reason": "explicit source-only scope"}
    if not source_only:
        image = read_elf(elf_path)
        undefined, tables = _undefined_symbols(image)
        linked = {"status": "scanned", "elf": image.path, "sha256": image.sha256,
                  "symbol_tables": tables, "undefined_symbols": undefined,
                  "allocation_symbols": [name for name in undefined if name.split("@", 1)[0] in names],
                  "scope": "undefined symbols only; resolved/static/indirect allocation calls can be absent from this list"}
    return AuditResult("source-only" if source_only else "source-and-elf-undefined-symbols", source, linked,
                       {"status": "not-run", "reason": "runtime allocation interposition requires an instrumented executable workload and separate evidence"})


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--source", type=Path, action="append", help="exact source path; repeat; default discovers direct .c files in supported modern roots")
    selection.add_argument("--compatibility-v1", action="store_true", help="use the explicit compatibility lifecycle/core/STM32 source list")
    parser.add_argument("--elf", type=Path)
    parser.add_argument("--source-only", action="store_true")
    parser.add_argument("--allocation-name", action="append", help="override allocation identifier list; repeat for every name")
    args = parser.parse_args(argv)
    try:
        coverage = None
        if args.source is not None:
            sources = args.source
        elif args.compatibility_v1:
            sources = COMPATIBILITY_V1_SOURCES
        else:
            coverage = default_source_coverage()
            sources = coverage["files"]
        result = audit_allocations(sources, args.elf,
                                   source_only=args.source_only,
                                   allocation_names=DEFAULT_ALLOCATION_NAMES if args.allocation_name is None else args.allocation_name)
    except (OSError, ValueError, struct.error) as exc:
        parser.error(str(exc))
    if coverage is not None:
        result.source_evidence["selection_coverage"] = coverage
    print(json.dumps(asdict(result), indent=2))
    if coverage and (coverage["missing_roots"] or coverage["empty_roots"]):
        return 2
    return 1 if result.source_evidence["findings"] or result.undefined_symbol_evidence.get("allocation_symbols") else 0


if __name__ == "__main__":
    sys.exit(main())
