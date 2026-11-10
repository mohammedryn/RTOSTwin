"""Build native models and retain their SDK bytes and independent model results.

This is a software reproduction. It cannot satisfy physical scheduling, latency,
fault or warm-reset evidence gates. The application ID identifies the declared
source/config/compiler recipe, not an authenticated release or an MCU image.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'host/cli/src'))
from rtostwin_cli.decode import decode_capture
from rtostwin_cli.perfetto import export_perfetto
from rtostwin_cli.report import render_report

SOURCES = ['core/lifecycle.c', 'core/config.c', 'core/stats.c', 'core/clock.c', 'core/transfer.c',
           'core/poll.c', 'recording/ring.c', 'recording/recorder.c', 'protocol/v2_encoder.c',
           'protocol/v2_framer.c', 'protocol/metadata.c', 'flight/disabled.c', 'health/disabled.c']
DEFINES = ['RTOSTWIN_PROFILE=2', 'RTOSTWIN_RECORD_CAPACITY=64', 'RTOSTWIN_COMPILED_CATEGORIES=5']


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + '\n', encoding='utf-8')


def run(output, compiler):
    tool = shutil.which(compiler)
    if tool is None:
        raise ValueError('Native GCC compiler is unavailable')
    output = output.resolve()
    # Prevent generating build files inside any source or dependency directory.
    protected = [ROOT/name for name in ('sdk', 'host', 'protocol', 'examples', 'tools', 'docs', 'tests', 'evidence', 'archive')]
    if any(output == p or output.is_relative_to(p) or p.is_relative_to(output) for p in protected):
        raise ValueError('Output overlaps protected repository inputs')
    version = subprocess.check_output([tool, '--version'], text=True, timeout=10).splitlines()[0]
    inputs = [ROOT/'sdk/src'/s for s in SOURCES]
    inputs += sorted((ROOT/'sdk/include/rtostwin').glob('*.h'))
    inputs += sorted((ROOT/'sdk/src/core').glob('*.h'))
    inputs += sorted((ROOT/'sdk/src/recording').glob('*.h'))
    inputs += sorted((ROOT/'sdk/src/protocol').glob('*.h'))
    inputs += sorted((ROOT/'sdk/src/flight').glob('*.h'))
    inputs += sorted((ROOT/'sdk/src/health').glob('*.h'))
    inputs += [Path(__file__).resolve(), Path(__file__).with_name('model.c').resolve()]
    recipe = {'inputs': {p.relative_to(ROOT).as_posix(): sha(p) for p in inputs},
              'defines': DEFINES, 'compiler_sha256': sha(Path(tool)), 'compiler_version': version,
              'compiler_flags': ['-std=c99', '-Wall', '-Wextra', '-Werror', '-UNDEBUG']}
    identity = hashlib.sha256(json.dumps(recipe, sort_keys=True, separators=(',', ':')).encode()).digest()[:20]
    output.mkdir(parents=True, exist_ok=False)
    (output/'case_identity.h').write_text('#define CASE_FIRMWARE_ID {' + ','.join(str(b) for b in identity) + '}\n')
    binary = output/('models.exe' if sys.platform == 'win32' else 'models')
    command = [tool] + recipe['compiler_flags'] + ['-D'+d for d in DEFINES]
    command += ['-I'+str(ROOT/'sdk/include'), '-I'+str(ROOT/'sdk/src'), '-I'+str(output)]
    command += [str(ROOT/'sdk/src'/s) for s in SOURCES] + [str(Path(__file__).with_name('model.c')), '-o', str(binary)]
    compiled = subprocess.run(command, capture_output=True, text=True, timeout=30)
    if compiled.returncode:
        raise ValueError(compiled.stderr)
    write_json(output/'recipe.json', dict(recipe, command=command, application_firmware_id=identity.hex(),
                                          binary_sha256=sha(binary)))
    for scenario in ('contention', 'interrupt_storm'):
        for variant in ('before', 'after'):
            result = subprocess.run([str(binary), scenario, variant], capture_output=True, text=True, timeout=10)
            if result.returncode:
                raise ValueError(f'{scenario}/{variant} failed: {result.stderr}')
            case = output/f'{scenario}-{variant}'; case.mkdir()
            raw = b''.join(bytes.fromhex(line) for line in result.stdout.splitlines())
            (case/'raw.bin').write_bytes(raw)
            decoded = decode_capture(case/'raw.bin')
            model = json.loads(result.stderr)
            write_json(case/'evidence.json', {'scenario': scenario, 'variant': variant, 'model': model,
                       'physical_measurement': False, 'time_source': 'assigned logical microseconds',
                       'application_firmware_id': identity.hex(), 'raw_sha256': decoded.raw_sha256,
                       'release_gate': 'Hardware timing and independent physical evidence still required.'})
            (case/'report.txt').write_text(render_report(decoded), encoding='utf-8')
            write_json(case/'trace.json', export_perfetto(decoded))
    return output


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path, help='New directory only')
    parser.add_argument('--compiler', default='gcc', help='Native GCC executable')
    args = parser.parse_args(argv)
    try:
        print(run(args.output, args.compiler))
        return 0
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print(f'diagnostic models: {error}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
