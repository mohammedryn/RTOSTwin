from pathlib import Path
import os
import subprocess
import sys
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'host/cli/src'))
from rtostwin_cli.symbols import FunctionSymbol, SymbolTable, load_symbols


def test_unknown_or_missing_firmware_identity_never_authorizes_symbols(tmp_path):
    elf = tmp_path/'fake.elf'; elf.write_bytes(b'not an ELF')
    table = load_symbols(elf, None)
    assert table.status == 'identity_unknown' and table.resolve(0x08001235) is None
    assert load_symbols(tmp_path/'missing.elf', bytes(range(20))).status == 'unavailable'


@pytest.fixture
def actual_arm_elf(tmp_path):
    compiler = os.environ.get('ARM_NONE_EABI_GCC')
    if not compiler or not Path(compiler).is_file():
        pytest.skip('Set ARM_NONE_EABI_GCC for actual Arm ELF identity checks')
    identity = bytes(range(1, 21))
    source = tmp_path/'fault case.c'
    source.write_text('__attribute__((noinline)) void fault_site(void) { __asm volatile("nop"); }\n'
                      'void _start(void) { fault_site(); for (;;) {} }\n')
    elf = tmp_path/'fault case.elf'
    result = subprocess.run([compiler, '-mcpu=cortex-m4', '-mthumb', '-nostdlib', '-g',
                             '-Wl,-Ttext=0x08001000', '-Wl,-e,_start',
                             '-Wl,--build-id=0x' + identity.hex(), str(source), '-o', str(elf)],
                            capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stderr
    return elf, identity, Path(compiler).parent


def test_actual_arm_identity_authorizes_only_matching_application(actual_arm_elf):
    elf, identity, tools = actual_arm_elf
    table = load_symbols(elf, identity, toolchain_bin=tools)
    assert table.status == 'matched', table.notice
    function = next(f for f in table.functions if f.name == 'fault_site')
    assert table.resolve(function.start | 1)['function'] == 'fault_site'
    assert load_symbols(elf, bytes(reversed(identity)), toolchain_bin=tools).status == 'mismatch'
    assert load_symbols(elf, b'x'*32, toolchain_bin=tools).status == 'identity_unknown'  # SDK identity is not firmware identity.


def test_ambiguous_function_ranges_do_not_guess_names():
    table = SymbolTable('matched', functions=(FunctionSymbol('outer', 0x1000, 16), FunctionSymbol('inner', 0x1004, 4)))
    assert table.resolve(0x1005) is None
    aliases = SymbolTable('matched', functions=(FunctionSymbol('b', 0x1000, 4), FunctionSymbol('a', 0x1000, 4)))
    assert aliases.resolve(0x1001)['aliases'] == ['a', 'b']


def test_invalid_identity_and_elf_do_not_enable_names(tmp_path):
    for identity in ('not bytes', 123, b'\0'*20):
        assert load_symbols(tmp_path/'any.elf', identity).status == 'identity_unknown'
    elf = tmp_path/'malformed.elf'; elf.write_bytes(b'\x7fELF' + b'\0'*64)
    assert load_symbols(elf, bytes(range(20))).status == 'unavailable'
