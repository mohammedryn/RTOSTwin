"""Bounded, local-only discovery of facts supported by the selected build.

No build scripts, dependency managers or compiler commands are executed. A fact
without build evidence remains unknown; unused source trees never establish RTOS
selection. Sources stay inside root; only explicitly selected external build
metadata is read outside it. Evidence uses absolute paths.
"""
from __future__ import annotations

import configparser
import fnmatch
import json
import os
from pathlib import Path
import re
import shlex
import stat

MAX_FILES = 8192
MAX_ENTRIES = 16384
MAX_FILE_BYTES = 1024 * 1024
MAX_TOTAL_BYTES = 16 * 1024 * 1024
MAX_COMPILE_ENTRIES = 4096
MAX_DEPTH = 32
MAX_INCLUDE_FILES = 256
SOURCE_SUFFIXES = {'.c', '.cc', '.cpp', '.cxx'}
EXCLUDED = {'.git', '.venv', 'venv', 'build', 'builds', 'archive', 'archives',
            'archived', 'learning', 'node_modules', '.rtostwin', 'personal',
            '__pycache__', '.pio', '.cache', 'dist', 'generated', 'graphify-out',
            '.worktrees', '.superpowers', '.claude', '.codex', '.vscode',
            '.pytest_cache', 'evidence', 'rtos_twin_learning', 'origin_roadmap',
            'roles', 'tmp', 'artifacts', 'wiki'}
FACT_NAMES = ('cpu', 'float_abi', 'fpu', 'device', 'rtos_kind', 'rtos_version')


class DiscoveryError(ValueError):
    """An unsafe, malformed, unreadable or excessive discovery input."""


def _local_only(value: str | Path) -> None:
    text = str(value)
    if '\x00' in text or text.startswith(('\\\\', '//')) or '://' in text:
        raise DiscoveryError(f'Only ordinary local filesystem paths are supported: {value}')


def _linked(path: Path) -> bool:
    info = path.lstat()
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, 'st_file_attributes', 0) & getattr(stat, 'FILE_ATTRIBUTE_REPARSE_POINT', 0x400))


def _check_links(path: Path) -> None:
    for component in reversed((path, *path.parents)):
        if component.exists() or component.is_symlink():
            if _linked(component):
                raise DiscoveryError(f'Links and reparse points are not supported: {component}')


def _tokens(value: str, context: str) -> list[str]:
    # Disabling escape processing retains Windows drive paths while still
    # accepting quoted paths and adjacent -I"path with spaces" arguments.
    lexer = shlex.shlex(value, posix=True)
    lexer.whitespace_split = True
    lexer.commenters = ''
    lexer.escape = ''
    try:
        return list(lexer)
    except ValueError as exc:
        raise DiscoveryError(f'Malformed arguments in {context}: {exc}') from exc


def _without_comments(text: str) -> str:
    # Preserve strings and line counts, including quoted include filenames.
    pattern = r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|//[^\n]*|/\*[\s\S]*?\*/'
    return re.sub(pattern, lambda m: ('\n' * m[0].count('\n') or ' ')
                  if m[0].startswith(('//', '/*')) else m[0], text)


class _Scan:
    def __init__(self, root: Path):
        _local_only(root)
        raw = Path(os.path.abspath(root))
        _check_links(raw)
        if not raw.is_dir():
            raise DiscoveryError(f'Project root is not a directory: {raw}')
        self.root = raw.resolve()
        self.seen: set[Path] = set()
        self.cache: dict[Path, str] = {}
        self.metadata: set[Path] = set()
        self.total_bytes = 0
        self.warnings: list[str] = []
        self.blockers: list[str] = []
        self.candidates: dict[str, list[tuple[str, str, dict]]] = {name: [] for name in FACT_NAMES}

    def local_path(self, value: str | Path, base: Path | None = None, *, exists: bool = True) -> Path:
        """Validate a named local path without authorizing reading its bytes."""
        _local_only(value)
        path = Path(value)
        path = Path(os.path.abspath(path if path.is_absolute() else (base or self.root) / path))
        _check_links(path)
        if exists and not path.exists():
            raise DiscoveryError(f'Project path does not exist: {path}')
        return path

    def path(self, value: str | Path, base: Path | None = None, *, exists: bool = True) -> Path:
        path = self.local_path(value, base, exists=exists)
        if not path.is_relative_to(self.root):
            raise DiscoveryError(f'Path escapes project root: {value}')
        return path

    def read(self, path: Path) -> str:
        path = self.local_path(path) if path in self.metadata else self.path(path)
        if path in self.cache:
            return self.cache[path]
        if not path.is_file():
            raise DiscoveryError(f'Expected a regular file: {path}')
        size = path.stat().st_size
        if size > MAX_FILE_BYTES:
            raise DiscoveryError(f'File exceeds {MAX_FILE_BYTES} byte discovery limit: {path}')
        try:
            with path.open('rb') as handle:
                data = handle.read(MAX_FILE_BYTES + 1)
            if len(data) > MAX_FILE_BYTES:
                raise DiscoveryError(f'File grew beyond discovery limit: {path}')
            self.total_bytes += len(data)
            if self.total_bytes > MAX_TOTAL_BYTES:
                raise DiscoveryError('Project exceeds total discovery byte limit')
            text = data.decode('utf-8-sig')
        except (OSError, UnicodeError) as exc:
            raise DiscoveryError(f'Cannot read UTF-8 project input {path}: {exc}') from exc
        self.seen.add(path)
        self._count()
        self.cache[path] = text
        return text

    def _count(self):
        if len(self.seen) > MAX_FILES:
            raise DiscoveryError(f'Project exceeds {MAX_FILES} file discovery limit')

    def walk(self) -> list[Path]:
        files: list[Path] = []
        pending = [(self.root, 0)]
        entries_seen = 0
        while pending:
            directory, depth = pending.pop()
            if depth > MAX_DEPTH:
                raise DiscoveryError(f'Project exceeds {MAX_DEPTH} directory depth limit')
            try:
                with os.scandir(directory) as entries:
                    for entry in entries:
                        entries_seen += 1
                        if entries_seen > MAX_ENTRIES:
                            raise DiscoveryError(f'Project exceeds {MAX_ENTRIES} directory entry limit')
                        path = Path(entry.path)
                        if _linked(path):
                            self.warnings.append(f'Skipped link or reparse point: {path}')
                            continue
                        name = entry.name.casefold()
                        if name.startswith(('personal-', 'personal_', 'mohammed_rayan_ge.')):
                            continue
                        if entry.is_dir(follow_symlinks=False):
                            if (name not in EXCLUDED and not name.startswith(('build-', 'build_', 'cmake-build-', 'personal-', 'personal_'))):
                                pending.append((path, depth + 1))
                        elif entry.is_file(follow_symlinks=False):
                            self.seen.add(path)
                            self._count()
                            files.append(path)
            except OSError as exc:
                raise DiscoveryError(f'Cannot inspect directory {directory}: {exc}') from exc
        return sorted(files)

    def add(self, name: str, value: str, path: Path, line: int, detail: str, status='confirmed'):
        evidence = {'path': str(path), 'line': line, 'detail': detail}
        item = (value, status, evidence)
        if item not in self.candidates[name]:
            self.candidates[name].append(item)

    def facts(self) -> dict:
        result = {}
        for name, candidates in self.candidates.items():
            values = {item[0] for item in candidates}
            status = ('unknown' if not values else 'conflict' if len(values) > 1 else
                      'confirmed' if any(c[1] == 'confirmed' for c in candidates) else 'inferred')
            result[name] = {'value': next(iter(values)) if len(values) == 1 else None,
                            'status': status, 'evidence': [c[2] for c in candidates]}
            if status == 'conflict':
                self.blockers.append(f'Conflicting {name} evidence: {", ".join(sorted(values))}')
        return result

    def flags(self, args: list[str], origin: Path, line: int, directory: Path) -> tuple[list[Path], set[str]]:
        includes: list[Path] = []
        defines: set[str] = set()
        index = 0
        while index < len(args):
            arg = args[index]
            if arg.startswith('@'):
                self.blockers.append(f'Response files are unsupported; compiler facts may be incomplete: {origin}')
                return [], set()
            index += 1
        index = 0
        while index < len(args):
            arg = args[index]
            index += 1
            for flag, fact in (('-mcpu', 'cpu'), ('-mfloat-abi', 'float_abi'), ('-mfpu', 'fpu')):
                if arg == flag or arg.startswith(flag + '='):
                    if arg == flag:
                        if index >= len(args):
                            raise DiscoveryError(f'Missing {flag} value in {origin}')
                        value = args[index]
                        index += 1
                    else:
                        value = arg.split('=', 1)[1]
                    if not re.fullmatch(r'[A-Za-z0-9_.+\-]+', value):
                        raise DiscoveryError(f'Invalid {flag} value in {origin}')
                    self.add(fact, value.lower().split('+')[0] if fact == 'cpu' else value.lower(), origin, line, f'Compiler option {flag}={value}')
                    break
            else:
                include = None
                for flag in ('-isystem', '-iquote', '-I'):
                    if arg == flag:
                        if index >= len(args):
                            raise DiscoveryError(f'Missing {flag} path in {origin}')
                        include = args[index]
                        index += 1
                        break
                    if arg.startswith(flag) and len(arg) > len(flag):
                        include = arg[len(flag):].lstrip('=')
                        break
                if include is not None:
                    include_path = self.local_path(include, directory, exists=False)
                    if not include_path.is_relative_to(self.root):
                        self.warnings.append(f'Skipped include directory outside project root: {include_path}')
                        continue
                    if include_path.exists() and not include_path.is_dir():
                        raise DiscoveryError(f'Include path is not a directory: {include_path}')
                    includes.append(include_path)
                elif arg == '-D' or arg.startswith('-D'):
                    if arg == '-D':
                        if index >= len(args):
                            raise DiscoveryError(f'Missing -D value in {origin}')
                        definition = args[index]
                        index += 1
                    else:
                        definition = arg[2:]
                    name = definition.split('=', 1)[0]
                    defines.add(name)
                    if re.fullmatch(r'(?:STM32[A-Za-z0-9_]+|__IMXRT[A-Za-z0-9_]+__)', name):
                        self.add('device', name.strip('_'), origin, line, f'Compiler definition {definition}')
                elif arg in ('-include', '-imacros'):
                    self.blockers.append(f'Forced compiler includes are unsupported: {origin}')
                    if index < len(args):
                        index += 1
        return includes, defines

    def rtos(self, source: Path, includes: list[Path], defines: set[str]):
        visited: set[Path] = set()
        headers: dict[str, Path] = {}
        queue = [(source, 0)]
        while queue:
            path, depth = queue.pop()
            if path in visited:
                continue
            if len(visited) >= MAX_INCLUDE_FILES or depth > MAX_DEPTH:
                raise DiscoveryError(f'Active include graph exceeds discovery limit: {source}')
            visited.add(path)
            content = _without_comments(self.read(path))
            # Conditional includes cannot be proven active without preprocessing.
            # Only unconditional includes and literal #if 1 branches are used.
            states: list[bool] = []
            guard = re.match(r'\s*#\s*ifndef\s+(\w+)\s*\n\s*#\s*define\s+\1\b', content)
            for number, text in enumerate(content.splitlines(), 1):
                directive = re.match(r'^\s*#\s*(if|ifdef|ifndef|elif|else|endif)\b(.*)', text)
                if directive:
                    kind, expression = directive.groups()
                    if kind in ('if', 'ifdef', 'ifndef'):
                        is_guard = (kind == 'ifndef' and guard is not None and
                                    expression.strip() == guard[1] and not states)
                        states.append(is_guard or (kind == 'if' and expression.strip() == '1') or
                                      (kind == 'ifdef' and expression.strip() in defines))
                    elif kind in ('else', 'elif') and states:
                        states[-1] = False
                    elif kind == 'endif' and states:
                        states.pop()
                    continue
                if states and not all(states):
                    continue
                match = re.match(r'^\s*#\s*include\s*([<"])([^>"\r\n]+)[>"]', text)
                if not match:
                    continue
                quoted, name = match.groups()
                search = ([path.parent] if quoted == '"' else []) + includes
                for base in search:
                    target = self.path(name, base, exists=False)
                    if target.is_file():
                        headers[target.name.casefold()] = target
                        queue.append((target, depth + 1))
                        break
        free = headers.get('freertos.h')
        task = headers.get('task.h')
        if free and not task:
            for base in [free.parent, *includes]:
                target = self.path('task.h', base, exists=False)
                if target.is_file():
                    task = target
                    break
        source_text = _without_comments(self.read(source))
        kernel = (source.name.casefold() == 'tasks.c' and
                  re.search(r'\bvTaskStartScheduler\s*\(', source_text) and
                  re.search(r'\bxTaskCreate(?:Static)?\s*\(', source_text))
        if free and (task or kernel):
            self.add('rtos_kind', 'freertos', source, 1,
                     'Active compiled source resolves FreeRTOS headers' if not kernel else 'Active compiled FreeRTOS scheduler implementation')
            if task:
                self.version(task)

    def version(self, task: Path):
        text = _without_comments(self.read(task))
        match = re.search(r'^\s*#\s*define\s+tskKERNEL_VERSION_NUMBER\s+"V?([0-9]+\.[0-9]+\.[0-9]+)"', text, re.M)
        if match:
            self.add('rtos_version', match[1], task, text[:match.start()].count('\n') + 1, 'FreeRTOS tskKERNEL_VERSION_NUMBER')
        else:
            parts = [re.search(r'^\s*#\s*define\s+tskKERNEL_VERSION_' + name + r'\s+([0-9]+)\b', text, re.M)
                     for name in ('MAJOR', 'MINOR', 'BUILD')]
            if all(parts):
                self.add('rtos_version', '.'.join(p[1] for p in parts), task, 1, 'FreeRTOS kernel version macros')


def _compile_database(scan: _Scan, database: Path) -> list[Path]:
    try:
        database_text = scan.read(database)
        entries = json.loads(database_text)
    except (ValueError, RecursionError) as exc:
        if isinstance(exc, DiscoveryError):
            raise
        raise DiscoveryError(f'Malformed compile database {database}: {exc}') from exc
    if not isinstance(entries, list) or len(entries) > MAX_COMPILE_ENTRIES:
        raise DiscoveryError(f'Compile database must contain at most {MAX_COMPILE_ENTRIES} entries')
    sources: set[Path] = set()
    # JSON is already validated. Find each entry's actual text line, including
    # databases emitted as a single compact JSON line.
    cursor = database_text.index('[') + 1
    decoder = json.JSONDecoder()
    for index, entry in enumerate(entries, 1):
        while database_text[cursor].isspace() or database_text[cursor] == ',':
            cursor += 1
        line = database_text[:cursor].count('\n') + 1
        _, cursor = decoder.raw_decode(database_text, cursor)
        if not isinstance(entry, dict) or not isinstance(entry.get('file'), str) or not isinstance(entry.get('directory'), str):
            raise DiscoveryError(f'Malformed compile database entry {index}')
        directory = scan.local_path(entry['directory'], database.parent)
        if not directory.is_dir():
            raise DiscoveryError(f'Compile directory is not a directory: {directory}')
        source = scan.local_path(entry['file'], directory, exists=False)
        if not source.is_relative_to(scan.root):
            scan.warnings.append(f'Skipped dependency translation unit outside project root: {source}')
            continue
        source = scan.path(source)
        if source.suffix.casefold() not in SOURCE_SUFFIXES:
            continue
        args = entry.get('arguments')
        if args is not None:
            if not isinstance(args, list) or not args or any(not isinstance(arg, str) for arg in args):
                raise DiscoveryError(f'Malformed arguments in compile database entry {index}')
        elif isinstance(entry.get('command'), str):
            args = _tokens(entry['command'], f'{database} entry {index}')
            if any(token in {'&&', '||', ';', '|', '>', '<'} for token in args):
                scan.blockers.append(f'Shell command unsupported in compile database entry {index}')
                continue
        else:
            raise DiscoveryError(f'Missing compiler arguments in compile database entry {index}')
        sources.add(source)
        includes, defines = scan.flags(args, database, line, directory)
        scan.rtos(source, includes, defines)
    return sorted(sources)


def _platformio(scan: _Scan, path: Path, environment: str | None, files: list[Path], *, use_sources=True, use_facts=True):
    text = scan.read(path)
    parser = configparser.ConfigParser(interpolation=None, strict=True, delimiters=('=',), empty_lines_in_values=False)
    try:
        parser.read_string(text)
    except configparser.Error as exc:
        raise DiscoveryError(f'Malformed PlatformIO configuration {path}: {exc}') from exc
    if parser.defaults():
        scan.blockers.append('PlatformIO DEFAULT sections are unsupported')
    environments = [section[4:] for section in parser.sections() if section.startswith('env:')]
    if not use_facts:
        return environments, None, []
    selected = environment
    if selected is None:
        defaults = parser.get('platformio', 'default_envs', fallback='')
        choices = [part for part in re.split(r'[,\s]+', defaults) if part]
        if len(choices) == 1 and choices[0] in environments:
            selected = choices[0]
        elif len(environments) == 1:
            selected = environments[0]
    if selected is not None and selected not in environments:
        raise DiscoveryError(f'Unknown PlatformIO environment {selected!r}; choose from {environments}')
    if selected is None:
        scan.blockers.append('Select one PlatformIO environment before importing build facts')
        return environments, None, []

    resolved: dict[str, dict[str, tuple[str, str]]] = {}

    def section(name: str, stack: tuple[str, ...] = ()) -> dict[str, tuple[str, str]]:
        if name in stack or len(stack) > MAX_DEPTH:
            raise DiscoveryError(f'Cyclic or excessive PlatformIO extends: {name}')
        if name in resolved:
            return dict(resolved[name])
        if not parser.has_section(name):
            raise DiscoveryError(f'Unknown PlatformIO extends section: {name}')
        values: dict[str, tuple[str, str]] = {}
        extends = parser.get(name, 'extends', fallback='')
        if '${' in extends:
            scan.blockers.append(f'Unsupported PlatformIO interpolation in [{name}] extends')
        else:
            for base in filter(None, re.split(r'[,\s]+', extends)):
                values.update(section(base, (*stack, name)))
        values.update({key: (value, name) for key, value in parser.items(name) if key != 'extends'})
        resolved[name] = values
        return dict(values)

    values = section('env') if parser.has_section('env') else {}
    values.update(section('env:' + selected))

    def option(key, default=''):
        value, owner = values.get(key, (default, 'env:' + selected))
        if '${' in value:
            scan.blockers.append(f'Unsupported PlatformIO interpolation in [{owner}] {key}')
            return default
        return value

    def line_for(key):
        owner = values.get(key, ('', 'env:' + selected))[1]
        in_section = False
        for number, raw in enumerate(text.splitlines(), 1):
            if raw.strip().startswith('['):
                in_section = raw.strip() == '[' + owner + ']'
            elif in_section and re.match(r'\s*' + re.escape(key) + r'\s*=', raw, re.I):
                return number
        return 1

    board = option('board')
    if board:
        if board == 'teensy41':
            scan.add('cpu', 'cortex-m7', path, line_for('board'), 'Known Teensy 4.1 board CPU; compiler ABI remains unknown', 'inferred')
    device = option('board_build.mcu')
    if device:
        scan.add('device', device, path, line_for('board_build.mcu'), 'PlatformIO board_build.mcu', 'inferred')
    build_flags = _tokens(option('build_flags'), str(path))
    unflags = _tokens(option('build_unflags'), str(path))
    if unflags:
        # PlatformIO removes exact flag tokens. Remove a split flag and value
        # together when the matching spelling uses the common equals form.
        cleaned = []
        position = 0
        while position < len(build_flags):
            flag = build_flags[position]
            if position + 1 < len(build_flags) and flag + '=' + build_flags[position + 1] in unflags:
                position += 2
                continue
            if flag not in unflags:
                cleaned.append(flag)
            position += 1
        build_flags = cleaned
    includes, defines = scan.flags(build_flags, path, line_for('build_flags'), scan.root)
    # These options alter compilation beyond what static discovery supports.
    for key in ('extra_scripts', 'lib_deps'):
        if key in values:
            scan.warnings.append(f'PlatformIO {key} is not executed/resolved; generated dependency/compiler settings may be incomplete')
    platformio = dict(parser.items('platformio')) if parser.has_section('platformio') else {}
    if platformio.get('extra_configs'):
        scan.blockers.append('PlatformIO extra_configs are unsupported; selected configuration may be incomplete')
    def project_dir(key, default):
        value = platformio.get(key, default)
        if '${' in value:
            scan.blockers.append(f'Unsupported PlatformIO interpolation in {key}')
            return None
        return scan.path(value, exists=False)
    src_dir = project_dir('src_dir', 'src')
    include_dir = project_dir('include_dir', 'include')
    if include_dir:
        includes.append(include_dir)
    if src_dir:
        includes.append(src_dir)
    filters = option('build_src_filter', option('src_filter', '+<*>'))
    patterns = re.findall(r'([+-])\s*<([^>]+)>', filters)
    if filters.strip() and not patterns:
        scan.blockers.append('Unsupported PlatformIO build_src_filter')
        return environments, selected, []
    sources = []
    if use_sources and src_dir:
        for source in files:
            if source.suffix.casefold() not in SOURCE_SUFFIXES or not source.is_relative_to(src_dir):
                continue
            relative = source.relative_to(src_dir).as_posix()
            active = False
            for action, pattern in patterns:
                if fnmatch.fnmatchcase(relative, pattern) or relative.startswith(pattern.rstrip('/') + '/'):
                    active = action == '+'
            if active:
                sources.append(source)
                scan.rtos(source, includes, defines)
    return environments, selected, sources


def discover_project(root: Path, *, environment: str | None = None, build_dir: Path | None = None) -> dict:
    """Inspect a selected project without executing commands or changing files.

    Only root/compile_commands.json or an explicitly selected build directory's
    compile database is consumed, including an external build directory. External
    dependency translation units and include trees are skipped, never traversed.
    PlatformIO source selection uses its selected environment; generated
    dependency state and interpolation are deliberately unsupported and reported.
    Unsafe paths, malformed files and resource limits raise DiscoveryError.
    """
    try:
        scan = _Scan(Path(root))
        files = scan.walk()
        cmake = scan.path('CMakeLists.txt', exists=False).is_file()
        pio_path = scan.path('platformio.ini', exists=False)
        pio = pio_path.is_file()
        selected_build = scan.local_path(build_dir) if build_dir is not None else scan.root
        if not selected_build.is_dir():
            raise DiscoveryError(f'Selected build directory is not a directory: {selected_build}')
        database = scan.local_path('compile_commands.json', selected_build, exists=False)
        if build_dir is not None:
            scan.metadata.add(database)
        if build_dir is not None and not database.is_file():
            scan.blockers.append(f'No compile_commands.json in selected build directory: {database.parent}')
        has_database = database.is_file()
        system = ('ambiguous' if cmake and pio and environment is None and build_dir is None else
                  'platformio' if pio and (environment is not None or not cmake) else
                  'cmake' if cmake or has_database else 'unknown')
        environments, selected, sources = [], None, []
        if pio:
            environments, selected, sources = _platformio(
                scan, pio_path, environment, files,
                use_sources=not has_database and system != 'ambiguous',
                use_facts=system not in ('cmake', 'ambiguous'))
        elif environment is not None:
            raise DiscoveryError('An environment was supplied but platformio.ini is absent')
        if has_database and system != 'ambiguous' and (system != 'platformio' or selected is not None):
            sources = _compile_database(scan, database)
        if system == 'ambiguous':
            scan.blockers.append('Both CMake and PlatformIO are present; select an environment or build directory')
            # A selected build is required before any ambiguous configuration
            # contributes facts to an integration plan.
            scan.candidates = {name: [] for name in FACT_NAMES}
        if not has_database:
            scan.warnings.append('No selected compile database; generated compiler/dependency flags are unavailable')
            if not pio:
                scan.blockers.append('Provide compile_commands.json at the project root or an explicit build directory')
        facts = scan.facts()
        if facts['rtos_kind']['status'] == 'unknown':
            scan.warnings.append('No active RTOS established; this does not establish bare metal')
        return {'schema_version': 1, 'project_root': str(scan.root), 'build_system': system,
                'environments': environments, 'environment': selected, 'facts': facts,
                'sources': sorted(str(source) for source in set(sources)),
                'candidate_sources': [str(path) for path in files if path.suffix.casefold() in SOURCE_SUFFIXES],
                'warnings': list(dict.fromkeys(scan.warnings)), 'blockers': list(dict.fromkeys(scan.blockers)),
                'scanned_files': len(scan.seen)}
    except (OSError, RuntimeError, configparser.Error) as exc:
        raise DiscoveryError(f'Cannot discover project: {exc}') from exc
