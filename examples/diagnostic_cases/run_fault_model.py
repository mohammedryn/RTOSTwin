"""Retain actual C capture/read/chunk output from a native fault-context model."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

from run_models import ROOT, SOURCES, sha, write_json
from rtostwin_cli.decode import decode_capture
from rtostwin_cli.report import render_report

PANIC_SOURCES = ['panic/panic.c', 'panic/panic_crc.c', 'panic/panic_slot.c',
                 'panic/panic_validate.c', 'panic/panic_history.c']
DEFINES = ['RTOSTWIN_PROFILE=2', 'RTOSTWIN_COMPILED_CATEGORIES=1', 'RTOSTWIN_PANIC_CAPTURE=1',
           'RTOSTWIN_RETAIN_HISTORY=1', 'RTOSTWIN_RETAIN_HISTORY_CAPACITY=4']


def run(output, compiler):
    tool = shutil.which(compiler)
    if not tool: raise ValueError('Native GCC compiler is unavailable')
    output = output.resolve()
    protected = [ROOT/name for name in ('sdk', 'host', 'protocol', 'examples', 'tools', 'docs', 'tests', 'evidence', 'archive')]
    if any(output == p or output.is_relative_to(p) or p.is_relative_to(output) for p in protected):
        raise ValueError('Output overlaps protected repository inputs')
    sources = [ROOT/'sdk/src'/name for name in SOURCES + PANIC_SOURCES]
    inputs = sources + sorted((ROOT/'sdk/include/rtostwin').glob('*.h'))
    for folder in ('core', 'recording', 'protocol', 'flight', 'health', 'panic'):
        inputs += sorted((ROOT/'sdk/src'/folder).glob('*.h'))
    inputs += [Path(__file__).resolve(), Path(__file__).with_name('fault_model.c').resolve(),
               Path(__file__).with_name('run_models.py').resolve()]
    recipe = {'inputs': {p.relative_to(ROOT).as_posix(): sha(p) for p in inputs}, 'defines': DEFINES,
              'compiler_driver_sha256': sha(Path(tool)),
              'compiler_driver_version': subprocess.check_output([tool, '--version'], text=True, timeout=10).splitlines()[0]}
    identity = hashlib.sha256(json.dumps(recipe, sort_keys=True, separators=(',', ':')).encode()).digest()[:20]
    output.mkdir(parents=True, exist_ok=False)
    (output/'case_identity.h').write_text('#define CASE_FIRMWARE_ID {' + ','.join(str(b) for b in identity) + '}\n')
    binary = output/('fault-model.exe' if sys.platform == 'win32' else 'fault-model')
    command = [tool, '-std=c99', '-Wall', '-Wextra', '-Werror', '-UNDEBUG'] + ['-D'+d for d in DEFINES]
    command += ['-I'+str(ROOT/'sdk/include'), '-I'+str(ROOT/'sdk/src'), '-I'+str(output)]
    command += [str(p) for p in sources] + [str(Path(__file__).with_name('fault_model.c')), '-o', str(binary)]
    compiled = subprocess.run(command, capture_output=True, text=True, timeout=30)
    if compiled.returncode: raise ValueError(compiled.stderr)
    result = subprocess.run([str(binary)], capture_output=True, text=True, timeout=10)
    if result.returncode: raise ValueError(result.stderr)
    (output/'raw.bin').write_bytes(b''.join(bytes.fromhex(line) for line in result.stdout.splitlines()))
    capture = decode_capture(output/'raw.bin')
    if capture.diagnostics or len(capture.panics) != 1:
        raise ValueError('C-produced panic export did not validate atomically')
    recipe.update(application_firmware_id=identity.hex(), command=command, binary_sha256=sha(binary))
    write_json(output/'recipe.json', recipe)
    write_json(output/'evidence.json', {'schema_version': 1, 'physical_reset': False,
               'model': json.loads(result.stderr), 'application_firmware_id': identity.hex(),
               'raw_sha256': capture.raw_sha256, 'time_source': 'unknown fault timestamp; assigned pre-fault event tick',
               'limitations': ['No exception, watchdog, process restart or physical reset occurred.',
                   'Normal rebinding preserves a native process slot; this does not prove startup/cache/reset retention.',
                   'PC/LR are modeled Arm values, not addresses of executed native instructions.',
                   'Compiler subprocesses, system headers and environment are not fully identified.',
                   'Export uses repository-private C wire helpers in normal context, not an installed automatic transport API.']})
    (output/'report.txt').write_text(render_report(capture), encoding='utf-8')
    return output


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path, help='New directory only')
    parser.add_argument('--compiler', default='gcc')
    args = parser.parse_args(argv)
    try:
        print(run(args.output, args.compiler)); return 0
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print(f'fault model: {error}', file=sys.stderr); return 1


if __name__ == '__main__':
    raise SystemExit(main())
