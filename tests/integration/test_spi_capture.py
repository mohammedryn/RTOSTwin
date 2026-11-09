"""Real SDK core -> SPI controller -> peer FIFO -> host capture, no hardware."""
from pathlib import Path
import os
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'host/cli/src'))
from rtostwin_cli.capture import CaptureLimits, FileSource, capture_stream


def test_spi_core_peer_host_capture(tmp_path):
    build = tmp_path / 'build'
    subprocess.run(['cmake', '-S', str(ROOT), '-B', str(build), '-G', 'Ninja',
                    '-DCMAKE_C_COMPILER=gcc', '-DCMAKE_BUILD_TYPE=Debug'], check=True, capture_output=True)
    subprocess.run(['cmake', '--build', str(build), '--target', 'rtostwin_spi_capture'], check=True, capture_output=True)
    executable = build / 'tests/unit' / ('rtostwin_spi_capture.exe' if os.name == 'nt' else 'rtostwin_spi_capture')
    lines = subprocess.check_output([str(executable)], text=True).splitlines()
    raw = b''.join(bytes.fromhex(line) for line in lines)
    assert len(lines) == 1 and raw.startswith(b'\xaa\x56')
    source = tmp_path / 'wireless-peer-export.bin'
    source.write_bytes(raw)
    report = capture_stream(FileSource(source), tmp_path / 'captured', CaptureLimits())
    assert (tmp_path / 'captured/raw.bin').read_bytes() == raw
    assert report['decoded_frames'] == 1 and report['decode_errors'] == {}
