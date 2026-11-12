"""Deterministic offline reports and exclusive publication of new output files."""
import os
import json
from pathlib import Path
import tempfile


def render_report(capture):
    lines = ['RTOSTwin offline capture report', f'Raw file: {capture.path}',
             f'SHA-256: {capture.raw_sha256}', f'Bytes: {capture.bytes_read}',
             f'Validated frames: {capture.frame_count}',
             f'Sessions: {len(capture.sessions)}; events: {len(capture.events)}; retained panics: {len(capture.panics)}',
             f'Frame sequence discontinuities: {capture.sequence_gaps}',
             f'Record sequence discontinuities: {capture.record_gaps}',
             f'Incomplete metadata transactions: {capture.incomplete_transactions}',
             f'Device LOSS reports: {len(capture.losses)} (cumulative counters; do not sum)',
             'Diagnostics:']
    lines.extend(f'  {name}: {count}' for name, count in sorted(capture.diagnostics.items()))
    if not capture.diagnostics:
        lines.append('  none observed')
    if capture.capture_provenance:
        lines.append('Capture metadata claims (unverified):')
        for name, value in sorted(capture.capture_provenance.items()):
            lines.append(f'  {name}: {json.dumps(value, ensure_ascii=True, sort_keys=True)}')
    for session in capture.sessions:
        context = session['session'] or {}
        frequency = context.get('frequency_hz', 'unknown')
        lines.append(f"Session 0x{session['session_id']:08x}: {session['event_count']} events; "
                     f"epoch {context.get('epoch', 'unknown')}; advertised clock {frequency} Hz; "
                     f"metadata current: {session['metadata_current']}")
    for index, loss in enumerate(capture.losses, 1):
        lines.append(f"LOSS {index}, session 0x{loss['session_id']:08x}: {loss['values']}")
    for index, panic in enumerate(capture.panics, 1):
        lines.extend([f'Panic {index}: reason {panic.reason}; captured session 0x{panic.captured_session_id:08x}; epoch {panic.epoch}',
                      f'  Application firmware ID: {panic.firmware_id}',
                      f'  Configuration fingerprint: 0x{panic.configuration_fingerprint:08x}',
                      f'  Symbols: {panic.symbol_status}; {panic.symbol_notice}'])
        for name in ('PC', 'LR', 'MSP', 'PSP', 'EXC_RETURN', 'xPSR', 'CFSR', 'HFSR'):
            value = panic.registers.get(name)
            detail = panic.symbols.get(name)
            suffix = f" ({detail['function']}+0x{detail['offset']:x})" if detail else ''
            lines.append(f'  {name}: ' + (f'0x{value:08x}{suffix}' if value is not None else 'unknown'))
    lines.append('Limits of this evidence:')
    lines.extend(f'  {limitation}' for limitation in capture.limitations)
    return '\n'.join(lines) + '\n'


def write_new_output(path, content):
    """Publish a complete UTF-8 file with atomic no-replace semantics.

    A same-directory temporary file plus hard link prevents replacement even if
    another writer creates the destination after this call starts. Filesystems
    without hard links fail explicitly rather than fall back to overwriting.
    """
    target = Path(path).absolute()
    descriptor, temporary = tempfile.mkstemp(prefix='.rtostwin-', suffix='.tmp', dir=target.parent)
    try:
        with os.fdopen(descriptor, 'w', encoding='utf-8', newline='\n') as output:
            output.write(content)
            output.flush()
            os.fsync(output.fileno())
        os.link(temporary, target)
    finally:
        os.unlink(temporary)
