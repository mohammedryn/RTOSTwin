"""SDK package commands, bounded capture and offline analysis."""
import argparse
import json
from pathlib import Path
import sys

from .build import BuildError, build_sdk
from .capture import CaptureError, CaptureLimits, FileSource, capture_stream
from .config import ConfigError, load_config, validate_config
from .doctor import doctor
from .decode import CaptureDecodeError, CaptureDecodeLimits, decode_capture
from .manifest import ManifestError, inspect_artifact
from .generate import GenerationError, generate_bindings
from .configure import (ConfigureError, ConfigureAnswers, collect_interactive_answers,
                        configure_project, read_answers_json, write_configuration)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv and sys.stdin.isatty() and sys.stdout.isatty():
        from .terminal import run_workspace
        return run_workspace()
    parser = argparse.ArgumentParser(prog='rtostwin', description='Configure, build, capture and analyze RTOSTwin projects.')
    commands = parser.add_subparsers(dest='command', required=True)
    workspace = commands.add_parser('shell', help='Open the interactive terminal workspace')
    workspace.add_argument('--project', type=Path, help='Application directory for this session')
    from .project_commands import add_project_commands
    add_project_commands(commands)
    for name in ('validate', 'doctor', 'build', 'generate'):
        command = commands.add_parser(name)
        command.add_argument('--config', type=Path, required=True)
        if name in ('build', 'generate'):
            command.add_argument('--output', type=Path, required=True)
            if name == 'generate':
                command.add_argument('--build-root', type=Path, action='append', default=[],
                                     help='Build output directory to keep separate; may be repeated')
        else:
            command.add_argument('--json', action='store_true')
    configure = commands.add_parser('configure', help='Create a new project configuration')
    configure_mode = configure.add_mutually_exclusive_group(required=True)
    configure_mode.add_argument('--interactive', action='store_true', help='ask the configuration questions')
    configure_mode.add_argument('--manual', action='store_true', help='advanced explicit hardware configuration')
    configure_mode.add_argument('--answers', type=Path, help='read bounded JSON answers without prompting')
    configure.add_argument('--output', type=Path, required=True, help='new TOML file')
    configure.add_argument('--replace', action='store_true', help='atomically replace an existing regular TOML file')
    commands.add_parser('inspect').add_argument('--artifact', type=Path, required=True)
    capture = commands.add_parser('capture', help='Retain raw bytes and diagnostics in a new directory')
    source = capture.add_mutually_exclusive_group(required=True)
    source.add_argument('--file', type=Path, help='Read an existing regular binary file')
    source.add_argument('--stdin', action='store_true', help='Read a redirected binary file or pipe')
    source.add_argument('--port', help='Serial device (or local loop:// diagnostic source)')
    capture.add_argument('--output', type=Path, required=True, help='New capture directory; never overwritten')
    capture.add_argument('--baud', type=int, help='Serial baud rate (default: 921600)')
    capture.add_argument('--duration', type=float, default=10.0, help='Read duration limit in seconds (default: 10)')
    capture.add_argument('--max-bytes', type=int, default=64*1024*1024)
    capture.add_argument('--chunk-bytes', type=int, default=4096)
    capture.add_argument('--max-frame-bytes', type=int, default=512, help='v2 decoder frame bound (default: 512)')
    capture.add_argument('--validation', choices=('raw', 'v2'), default='v2')
    for name in ('decode', 'report', 'perfetto'):
        analysis = commands.add_parser(name, help='Analyze an existing v2 raw file or capture directory offline')
        analysis.add_argument('--input', type=Path, required=True)
        analysis.add_argument('--elf', type=Path, help='Optional application ELF; firmware identity must match')
        analysis.add_argument('--toolchain-bin', type=Path, help='Directory containing GNU Arm readelf')
        analysis.add_argument('--output', type=Path, help='New output file; otherwise write to stdout')
        analysis.add_argument('--max-bytes', type=int, default=64*1024*1024)
        analysis.add_argument('--max-events', type=int, default=100000)
        analysis.add_argument('--max-sessions', type=int, default=32)
        analysis.add_argument('--max-panics', type=int, default=64)
        analysis.add_argument('--max-frame-bytes', type=int, default=512)
    if not argv:
        parser.print_help()
        return 0
    args = parser.parse_args(argv)
    if args.command == 'shell':
        from .terminal import run_workspace
        return run_workspace(args.project)
    if args.command in ('scan','integrate'):
        from .project_commands import run_project_command
        return run_project_command(args)
    try:
        if args.command == 'configure':
            answers = (collect_interactive_answers(args.output) if args.interactive or args.manual else
                       ConfigureAnswers(args.output, read_answers_json(args.answers)))
            config = configure_project(answers)
            write_configuration(config, args.output, replace=args.replace)
            print(json.dumps({'configured': str(args.output.absolute()),
                              'config_digest': config.config_digest}, sort_keys=True))
            return 0
        if args.command in ('decode', 'report', 'perfetto'):
            from .report import render_report, write_new_output
            limits = CaptureDecodeLimits(args.max_bytes, args.max_events, args.max_sessions,
                                         args.max_panics, args.max_frame_bytes)
            decoded = decode_capture(args.input, args.elf, limits=limits, toolchain_bin=args.toolchain_bin)
            if args.command == 'report':
                content = render_report(decoded)
            else:
                from .perfetto import export_perfetto
                value = export_perfetto(decoded) if args.command == 'perfetto' else decoded.to_dict()
                content = json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + '\n'
            if args.output is not None:
                write_new_output(args.output, content)
            else:
                print(content, end='')
            return 0
        if args.command == 'capture':
            limits = CaptureLimits(max_bytes=args.max_bytes, duration_seconds=args.duration,
                                   chunk_bytes=args.chunk_bytes, max_frame_bytes=args.max_frame_bytes,
                                   validation=args.validation)
            if args.baud is not None and args.port is None:
                raise CaptureError('--baud applies only to serial capture')
            from .capture_sources import SerialSource, StdinSource
            selected = (FileSource(args.file) if args.file is not None else
                        StdinSource() if args.stdin else
                        SerialSource(args.port, args.baud if args.baud is not None else 921600))
            report = capture_stream(selected, args.output, limits)
            summary = {key: report[key] for key in ('bytes_captured', 'decoded_frames', 'stop_reason',
                                                    'completed', 'validation_complete')}
            summary['report'] = str(args.output.absolute() / 'capture.json')
            print(json.dumps(summary, sort_keys=True))
            if report['stop_reason'] == 'interrupted':
                return 130
            if not report['completed']:
                message = report['source_errors'][0]['message'] if report['source_errors'] else report['stop_reason']
                print(f'rtostwin: incomplete capture: {message}; see {summary["report"]}', file=sys.stderr)
                return 1
            return 0
        if args.command == 'inspect':
            print(json.dumps(inspect_artifact(args.artifact).data, indent=2, sort_keys=True))
            return 0
        config = load_config(args.config)
        if args.command == 'generate':
            manifest = generate_bindings(config, args.output, build_roots=args.build_root)
            print(json.dumps(manifest.data, sort_keys=True))
            return 0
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
    except (ConfigError, ConfigureError, BuildError, ManifestError, GenerationError, CaptureError, CaptureDecodeError, OSError, ValueError) as exc:
        print(f'rtostwin: {exc}', file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print('rtostwin: interrupted', file=sys.stderr)
        return 130


if __name__ == '__main__':
    raise SystemExit(main())
