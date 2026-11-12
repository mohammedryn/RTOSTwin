"""Explicit CMake/Ninja orchestration for the minimal Arm SDK archive."""
import json
from dataclasses import replace
import re
from pathlib import Path
import subprocess

from .config import SDK_VERSION, ProjectConfig, canonical_bytes
from .doctor import dependency_status, doctor
from .manifest import BuildManifest, create_manifest, digest_file, digest_object, inspect_artifact


class BuildError(ValueError):
    """Preflight or build failure; never a successful partial package."""


def run_command(args: list[str]):
    try:
        result = subprocess.run([str(arg) for arg in args], capture_output=True, text=True,
                                check=False, shell=False)
    except OSError as exc:
        raise BuildError(f'Cannot execute {args[0]}: {exc}') from exc
    if result.returncode:
        raise BuildError(f'{args[0]} exit {result.returncode}\n{result.stdout}\n{result.stderr}')
    return result.stdout


def configure_arguments(config: ProjectConfig, output: Path, cmake: Path, ninja: Path):
    args = [str(cmake), '-S', str(config.source), '-B', str(output / 'build'), '-G', 'Ninja',
            '-DBUILD_TESTING=OFF', '-DCMAKE_BUILD_TYPE=MinSizeRel',
            f'-DCMAKE_MAKE_PROGRAM={ninja}', '-DCMAKE_EXPORT_COMPILE_COMMANDS=ON',
            f'-DCMAKE_TOOLCHAIN_FILE={config.source / "cmake/toolchains/arm-none-eabi.cmake"}',
            f'-DRTOSTWIN_TOOLCHAIN_BIN={config.toolchain_bin or ""}',
            f'-DRTOSTWIN_CPU={config.cpu}', f'-DRTOSTWIN_FLOAT_ABI={config.float_abi}',
            f'-DRTOSTWIN_FPU={config.fpu}', f'-DRTOSTWIN_RECORD_CAPACITY={config.record_capacity}',
            f'-DRTOSTWIN_FRAME_BYTES={config.frame_bytes}',
            f'-DRTOSTWIN_PROFILE={config.profile}', f'-DRTOSTWIN_OBJECT_CAPACITY={config.object_capacity}',
            f'-DRTOSTWIN_COMPILED_CATEGORIES={config.compiled_categories}',
            f'-DRTOSTWIN_STATIC_WORKER={config.static_worker}',
            f'-DRTOSTWIN_PANIC_CAPTURE={config.panic_capture}',
            f'-DRTOSTWIN_RETAIN_HISTORY={config.retain_history}',
            f'-DRTOSTWIN_RETAIN_HISTORY_CAPACITY={config.history_capacity}',
            f'-DRTOSTWIN_BUILD_FREERTOS_ADAPTER={"ON" if config.rtos_kind == "freertos" else "OFF"}']
    if config.rtos_kind == 'freertos':
        args.extend([f'-DFREERTOS_KERNEL_PATH={config.kernel_path}',
                     f'-DFREERTOS_PORT_DIR={config.port_dir}', f'-DFREERTOS_CONFIG_DIR={config.config_dir}'])
    return args


def _tree_files(root: Path):
    if root.is_symlink():
        raise BuildError(f'Symlinked build input is unsupported: {root}')
    for path in sorted(root.rglob('*')):
        if '.git' in path.relative_to(root).parts:
            continue
        if path.is_symlink():
            raise BuildError(f'Symlinked build input is unsupported: {path}')
        if not path.resolve().is_relative_to(root.resolve()):
            raise BuildError(f'Build input escapes its selected source root: {path}')
        if path.is_file():
            yield path


def _source_inputs(config):
    files = [config.source / name for name in ('CMakeLists.txt', 'dependencies.lock.json')]
    for folder in ('sdk', 'cmake'):
        files.extend(_tree_files(config.source / folder))
    return {path.relative_to(config.source).as_posix(): digest_file(path) for path in sorted(files)}


def _dependency_inputs(config):
    files = {}
    if config.rtos_kind == 'freertos':
        for label, root in (('kernel', config.kernel_path), ('port', config.port_dir),
                            ('config', config.config_dir)):
            files.update({f'{label}/{path.relative_to(root).as_posix()}': digest_file(path)
                          for path in _tree_files(root)})
    return files


def _compiled_flags(config, output):
    commands = json.loads((output / 'build/compile_commands.json').read_text(encoding='utf-8'))
    # Keep complete command flags, with stable labels for relocated execution inputs.
    replacements = [(str(config.source), '<source>'), (str(output), '<output>')]
    for name in ('toolchain_bin', 'kernel_path', 'port_dir', 'config_dir'):
        if getattr(config, name):
            replacements.append((str(getattr(config, name)), f'<{name}>'))
    normalized = []
    for entry in commands:
        command = entry.get('command') or canonical_bytes(entry['arguments']).decode()
        for old, new in sorted(replacements, key=lambda pair: len(pair[0]), reverse=True):
            command = command.replace(old, new).replace(old.replace('\\', '/'), new)
        command = re.sub(r'"(<(?:source|output|toolchain_bin|kernel_path|port_dir|config_dir)>[^"\n]*)"', r'\1', command)
        normalized.append(command)
    return sorted(normalized)


def build_sdk(config: ProjectConfig, output: Path) -> BuildManifest:
    output = Path(output).resolve()
    for protected in (config.source, config.source / 'sdk', config.source / 'cmake'):
        if (output == protected or output in protected.parents or
                (protected in output.parents and protected != config.source)):
            raise BuildError('Output must not overlap SDK/CMake source inputs')
    for root in (config.kernel_path, config.port_dir, config.config_dir):
        if root is not None:
            root = root.resolve()
            if output == root or output in root.parents or root in output.parents:
                raise BuildError('Output must not overlap dependency inputs')
    report = doctor(config)
    if not report.ok:
        raise BuildError('; '.join(report.errors))
    config = replace(config, toolchain_bin=Path(report.tools['compiler']['path']).parent)
    if output.exists() and any(output.iterdir()):
        raise BuildError('Output must be empty; use a fresh directory for reproducible CPU/ABI/config selection')
    output.mkdir(parents=True, exist_ok=True)
    try:
        source_files = _source_inputs(config)
        dependency_files = _dependency_inputs(config)
        inputs = {'configuration': config.normalized(), 'source_files': source_files,
                  'dependency_files': dependency_files}
        cmake = Path(report.tools['cmake']['path'])
        ninja = Path(report.tools['ninja']['path'])
        run_command(configure_arguments(config, output, cmake, ninja))
        run_command([str(cmake), '--build', str(output / 'build')])
        run_command([str(cmake), '--install', str(output / 'build'), '--prefix', str(output / 'install')])
        if source_files != _source_inputs(config) or dependency_files != _dependency_inputs(config):
            raise BuildError('Source/dependency inputs changed during build; retry in a fresh output directory')
        (output / 'inputs.json').write_bytes(canonical_bytes(inputs) + b'\n')
        notices = ['RTOSTwin project license: unspecified; release licensing decision pending.',
                   'Compiler/tool licenses belong to their upstream distributions; tools are not redistributed.']
        if config.rtos_kind == 'freertos':
            license_path = config.kernel_path / 'LICENSE.md'
            if not license_path.is_file():
                raise BuildError('Pinned FreeRTOS license notice LICENSE.md is missing')
            notices.append('FreeRTOS-Kernel 11.1.0: upstream MIT notice follows verbatim.\n' +
                           license_path.read_text(encoding='utf-8'))
        (output / 'NOTICE.txt').write_text('\n\n'.join(notices) + '\n', encoding='utf-8')
        resources = {'status': 'unmeasured', 'reason': 'No linked firmware/baseline ELF; archive size is not flash or RAM.'}
        if config.compiled_categories & 16:
            resources['health'] = {
                'sdk_storage': 'fixed task/runtime caches and immutable health body; size depends on object capacity',
                'adapter_storage': 'fixed known-task registry and scan state when FreeRTOS adapter is selected',
                'caller_storage': 'source context and registered static task stacks remain caller-owned',
                'retained_storage': 'none',
                'compiler_frames': 'unmeasured; not runtime stack high-water evidence',
            }
        if config.static_worker:
            resources['worker'] = {'control': 'compiled static singleton; linked size unmeasured',
                                   'caller_task_and_stack': 'caller-supplied; size depends on kernel configuration'}
        (output / 'resource-report.json').write_bytes(canonical_bytes(resources) + b'\n')
        tools = {name: {key: value for key, value in info.items() if key != 'path'}
                 for name, info in report.tools.items()}
        identity = {'sdk_version': SDK_VERSION, 'abi_version': config.abi_version,
                    'configuration': config.normalized(), 'config_digest': config.config_digest,
                    'config_fingerprint': config.config_fingerprint, 'source_digest': digest_object(source_files),
                    'dependency_digest': digest_object(dependency_files),
                    'dependencies': dependency_status(config), 'compiler': tools['compiler'],
                    'build_tools': tools, 'compile_flags': _compiled_flags(config, output)}
        create_manifest(output, identity, {'tools': report.tools, 'project_name': config.name})
        return inspect_artifact(output)
    except (OSError, ValueError, KeyError) as exc:
        # Preserve diagnostic outputs, but never leave a successful manifest.
        (output / 'manifest.json').unlink(missing_ok=True)
        if isinstance(exc, BuildError):
            raise
        raise BuildError(str(exc)) from exc
