"""Read-only preflight. Never provisions tools or contacts the network."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess

from .config import SDK_VERSION, ProjectConfig, ValidationReport, validate_config

PINNED_GCC = '13.3.1'
PINNED_CMAKE = '3.31.6'
PINNED_NINJA = '1.11.1.git.kitware.jobserver-1'
PINNED_FREERTOS_COMMIT = 'dbf70559b27d39c1fdb68dfb9a32140b6a6777a0'


def resolve_tool(name: str, search_path: str | None = None) -> Path | None:
    """Resolve before CreateProcess; a child PATH override is insufficient on Windows."""
    found = shutil.which(name, path=search_path)
    return Path(found).resolve() if found else None


def _query(args):
    completed = subprocess.run([str(arg) for arg in args], capture_output=True, text=True,
                               check=False, shell=False, timeout=30)
    if completed.returncode:
        raise ValueError(f'exit {completed.returncode}: {completed.stderr.strip()}')
    return completed.stdout.strip()


def dependency_status(config: ProjectConfig):
    """Require the actual pinned kernel commit and an unmodified checkout.

    The full dependency tree and supplied FreeRTOSConfig bytes are hashed later.
    Tarball-only inputs intentionally fail until a reviewed archive hash exists.
    """
    if config.rtos_kind != 'freertos':
        return []
    kernel = config.kernel_path
    git = resolve_tool('git')
    if git is None:
        raise ValueError('git required to verify pinned FreeRTOS source provenance')
    if kernel is None or not (kernel / '.git').exists():
        raise ValueError('FreeRTOS requires the pinned Git checkout; unverified archives are unsupported')
    commit = _query([git, '-C', kernel, 'rev-parse', 'HEAD'])
    if commit != PINNED_FREERTOS_COMMIT:
        raise ValueError(f'FreeRTOS dependency commit mismatch: expected {PINNED_FREERTOS_COMMIT}, found {commit}')
    if _query([git, '-C', kernel, 'status', '--porcelain', '--untracked-files=all']):
        raise ValueError('FreeRTOS dependency has modified/untracked source; restore the pinned checkout')
    task_header = (kernel / 'include/task.h').read_text(encoding='utf-8')
    if not re.search(r'tskKERNEL_VERSION_NUMBER\s+"V11\.1\.0"', task_header):
        raise ValueError('FreeRTOS header version mismatch: expected V11.1.0')
    if config.port_dir is None or not (config.port_dir / 'portmacro.h').is_file():
        raise ValueError('FreeRTOS port_dir must contain the actual portmacro.h')
    if config.config_dir is None or not (config.config_dir / 'FreeRTOSConfig.h').is_file():
        raise ValueError('FreeRTOS config_dir must contain the application FreeRTOSConfig.h')
    return [{'name': 'FreeRTOS-Kernel', 'version': '11.1.0', 'commit': commit, 'license': 'MIT'}]


def doctor(config: ProjectConfig) -> ValidationReport:
    report = validate_config(config)
    tools = [('compiler', 'arm-none-eabi-gcc', ['-dumpfullversion'], PINNED_GCC,
              str(config.toolchain_bin) if config.toolchain_bin else os.environ.get('PATH', '')),
             ('cmake', config.cmake, ['--version'], PINNED_CMAKE, None),
             ('ninja', config.ninja, ['--version'], PINNED_NINJA, None)]
    for key, executable, args, expected, search_path in tools:
        resolved = resolve_tool(executable, search_path)
        if resolved is None:
            report.errors.append(f'Missing {key}: {executable}; provision the pinned tool explicitly.')
            continue
        try:
            version = _query([resolved, *args]).splitlines()[0]
            if key == 'cmake':
                version = version.removeprefix('cmake version ')
            report.tools[key] = {'path': str(resolved), 'version': version,
                                 'sha256': hashlib.sha256(resolved.read_bytes()).hexdigest()}
            if version != expected:
                report.errors.append(f'{key} version mismatch: expected {expected}, found {version}')
        except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
            report.errors.append(f'Cannot execute {key} {resolved}: {exc}')
    if not (config.source / 'sdk/CMakeLists.txt').is_file():
        report.errors.append('project.source must name an RTOSTwin repository containing sdk/CMakeLists.txt')
    try:
        lock = json.loads((config.source / 'dependencies.lock.json').read_text(encoding='utf-8'))
        if lock['reference_toolchain']['gcc_version'] != PINNED_GCC:
            report.errors.append('Repository compiler pin does not match CLI GCC contract')
        if config.rtos_kind == 'freertos':
            pinned = next(dep for dep in lock['sources'] if dep['name'] == 'FreeRTOS-Kernel')
            if pinned['version'] != '11.1.0' or pinned['commit'] != PINNED_FREERTOS_COMMIT:
                report.errors.append('Repository FreeRTOS dependency pin mismatch')
        cmake = (config.source / 'sdk/CMakeLists.txt').read_text(encoding='utf-8')
        if not re.search(r'set\(RTOSTWIN_SDK_VERSION\s+' + re.escape(SDK_VERSION) + r'\)', cmake):
            report.errors.append('Repository SDK version does not match CLI SDK contract')
        if report.ok:
            dependency_status(config)
    except (OSError, ValueError, KeyError, TypeError, StopIteration, subprocess.TimeoutExpired) as exc:
        report.errors.append(f'Cannot verify source/dependency provenance: {exc}')
    return report
