"""Optional GNU ELF symbols, gated by the application firmware identity."""
from dataclasses import dataclass
import hashlib
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import tempfile
import time


@dataclass(frozen=True)
class FunctionSymbol:
    name: str
    start: int
    size: int


@dataclass(frozen=True)
class SymbolTable:
    status: str
    notice: str = ''
    build_id: str | None = None
    elf_sha256: str | None = None
    functions: tuple[FunctionSymbol, ...] = ()

    def resolve(self, address):
        if self.status != 'matched' or type(address) is not int or not 0 <= address <= 0xffffffff:
            return None
        code = address & ~1  # Arm ELF function values and LR/PC can carry Thumb bit0.
        matches = [f for f in self.functions if f.start <= code < f.start + f.size]
        if not matches or len({(f.start, f.size) for f in matches}) != 1:
            return None  # Ambiguous overlapping ranges cannot authorize a name.
        aliases = sorted({f.name for f in matches})
        return {'address': address, 'function': aliases[0], 'offset': code - matches[0].start,
                'aliases': aliases}


def _digest(path):
    result = hashlib.sha256()
    count = 0
    with path.open('rb') as source:
        for block in iter(lambda: source.read(65536), b''):
            count += len(block)
            if count > 64 * 1024 * 1024:
                raise ValueError('ELF exceeds 64 MiB')
            result.update(block)
    return result.hexdigest()


def _tool(toolchain_bin):
    if toolchain_bin is None and os.environ.get('ARM_NONE_EABI_GCC'):
        toolchain_bin = Path(os.environ['ARM_NONE_EABI_GCC']).parent
    if toolchain_bin is not None:
        name = 'arm-none-eabi-readelf.exe' if os.name == 'nt' else 'arm-none-eabi-readelf'
        selected = Path(toolchain_bin) / name
        return str(selected.resolve()) if selected.is_file() else None
    return shutil.which('arm-none-eabi-readelf') or shutil.which('readelf')


def _readelf(tool, path):
    """Bound output memory and tool lifetime, without a shell or reader thread."""
    limit = 4 * 1024 * 1024
    environment = dict(os.environ, LC_ALL='C')
    with tempfile.TemporaryFile() as output:
        process = subprocess.Popen([tool, '--file-header', '--notes', '--symbols', '--wide', '--', str(path)],
                                   stdin=subprocess.DEVNULL, stdout=output, stderr=subprocess.STDOUT,
                                   env=environment)
        try:
            deadline = time.monotonic() + 10.0
            while process.poll() is None:
                if os.fstat(output.fileno()).st_size > limit or time.monotonic() >= deadline:
                    raise ValueError('ELF tool exceeded output/time limit')
                try:
                    process.wait(timeout=0.02)
                except subprocess.TimeoutExpired:
                    pass
            if os.fstat(output.fileno()).st_size > limit:
                raise ValueError('ELF tool exceeded output limit')
            output.seek(0)
            text = output.read(limit + 1).decode('utf-8', errors='replace')
            if process.returncode:
                raise ValueError('GNU readelf could not inspect the ELF')
            return text
        finally:
            if process.poll() is None:
                process.kill()
                process.wait()


def load_symbols(elf, expected_firmware_id, *, toolchain_bin=None):
    if not isinstance(expected_firmware_id, (bytes, bytearray)) or len(expected_firmware_id) != 20 or not any(expected_firmware_id):
        return SymbolTable('identity_unknown', 'A known application firmware ID is required; SDK IDs cannot substitute.')
    try:
        path = Path(elf).resolve()
        if not path.is_file() or path.stat().st_size > 64 * 1024 * 1024:
            raise ValueError('ELF is missing, not a regular file, or exceeds64MiB')
        with path.open('rb') as source:
            prefix = source.read(20)
        if (len(prefix) != 20 or prefix[:6] != b'\x7fELF\x01\x01' or
                struct.unpack_from('<HH', prefix, 16) != (2, 40)):
            raise ValueError('Symbols require a linked little-endian ELF32 Arm image')
        before = _digest(path)
        tool = _tool(toolchain_bin)
        if tool is None:
            raise ValueError('GNU Arm readelf is unavailable; provide its toolchain directory')
        text = _readelf(tool, path)
        if _digest(path) != before:
            raise ValueError('ELF changed during inspection')
        identifiers = {m.lower() for m in re.findall(r'Build ID:\s*([0-9a-fA-F]+)', text)}
        if len(identifiers) != 1:
            raise ValueError('ELF has no unique GNU build ID')
        identity = identifiers.pop()
        if identity != bytes(expected_firmware_id).hex():
            return SymbolTable('mismatch', 'ELF firmware ID differs; raw addresses remain authoritative.', identity, before)
        functions = []
        pattern = r'^\s*\d+:\s+([0-9a-fA-F]+)\s+(\S+)\s+FUNC\s+\S+\s+\S+\s+(\S+)\s+([^\s]+)\s*$'
        for match in re.finditer(pattern, text, re.MULTILINE):
            value, size, section, name = match.groups()
            if section in ('UND', 'ABS') or len(name) > 512 or not re.fullmatch(r'[A-Za-z_.$][A-Za-z0-9_.$@?]*', name):
                continue
            size = int(size, 16 if size.lower().startswith('0x') else 10)
            start = int(value, 16) & ~1
            if 0 < size <= 0x100000000 and start + size <= 0x100000000:
                functions.append(FunctionSymbol(name, start, size))
            if len(functions) > 100000:
                raise ValueError('ELF exceeds100000function symbols')
        return SymbolTable('matched', 'GNU build ID matched; this is not a file checksum or release signature.',
                           identity, before, tuple(sorted(set(functions), key=lambda f: (f.start, f.name))))
    except (OSError, ValueError, OverflowError) as error:
        return SymbolTable('unavailable', str(error))
