"""Implemented A3 commands only; pending task commands have no success stubs."""
import argparse
import json
from pathlib import Path
import sys

from .build import BuildError, build_sdk
from .config import ConfigError, load_config, validate_config
from .doctor import doctor
from .manifest import ManifestError, inspect_artifact


def main(argv=None):
    parser = argparse.ArgumentParser(prog='rtostwin', description='Build and inspect RTOSTwin SDK packages.',
        epilog='Hardware configuration/generation and capture/report commands are not available in this version.')
    commands = parser.add_subparsers(dest='command', required=True)
    for name in ('validate', 'doctor', 'build'):
        command = commands.add_parser(name)
        command.add_argument('--config', type=Path, required=True)
        if name == 'build':
            command.add_argument('--output', type=Path, required=True)
        else:
            command.add_argument('--json', action='store_true')
    commands.add_parser('inspect').add_argument('--artifact', type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == 'inspect':
            print(json.dumps(inspect_artifact(args.artifact).data, indent=2, sort_keys=True))
            return 0
        config = load_config(args.config)
        if args.command == 'build':
            manifest = build_sdk(config, args.output)
            print(json.dumps({'sdk_artifact_id': manifest.sdk_artifact_id,
                              'manifest': str(args.output.resolve() / 'manifest.json')}, sort_keys=True))
            return 0
        report = doctor(config) if args.command == 'doctor' else validate_config(config)
        if args.json:
            print(json.dumps(report.to_dict(), indent=2, sort_keys=True))
        else:
            print('PASS' if report.ok else 'FAIL')
            for label in ('errors', 'warnings', 'unavailable_hardware_checks'):
                for message in getattr(report, label):
                    print(f'{label}: {message}')
            for name, info in report.tools.items():
                print(f'{name}: {info["path"]} ({info["version"]})')
        return 0 if report.ok else 1
    except (ConfigError, BuildError, ManifestError, OSError) as exc:
        print(f'rtostwin: {exc}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
