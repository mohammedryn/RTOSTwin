"""Bounded, byte-exact application integration transactions.

Plans are portable JSON data, bound to one canonical project root and exact
original bytes. A journal is published before changing application files;
non-final stages and stale locks require explicit investigation, never replay.
The hashes detect corruption, not a malicious actor able to rewrite all state.
New files use atomic no-replace publication. For existing-file replacement,
editors/build tools must remain idle for the transaction: portable filesystem
APIs provide no hash-conditional atomic replacement against arbitrary writers.
"""
from __future__ import annotations

import base64
import binascii
import copy
import difflib
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import tempfile

MAX_OPERATIONS = 128
MAX_FILE_BYTES = 4 * 1024 * 1024
MAX_TOTAL_BYTES = 16 * 1024 * 1024
MAX_METADATA_BYTES = 64 * 1024
MAX_DOCUMENT_BYTES = 48 * 1024 * 1024
_MANIFEST = '.rtostwin/integration-manifest.json'
_BACKUPS = '.rtostwin/backups'
_LOCK = '.rtostwin/integration.lock'
_HASH = re.compile(r'[0-9a-f]{64}\Z')
_DEVICES = re.compile(r'(CON|CONIN\$|CONOUT\$|PRN|AUX|NUL|COM[1-9¹²³]|LPT[1-9¹²³])(?:\.|$)', re.I)
_PLAN_KEYS = {'schema_version', 'project_root', 'metadata', 'operations', 'plan_id'}
_OP_KEYS = {'path', 'before_sha256', 'before_base64', 'after_sha256', 'after_base64'}


class IntegrationError(ValueError):
    """An unsafe, stale, corrupt or incomplete integration was refused."""


def _json_bytes(value: object) -> bytes:
    try:
        return json.dumps(value, sort_keys=True, separators=(',', ':'),
                          ensure_ascii=True, allow_nan=False).encode('ascii')
    except (TypeError, ValueError, RecursionError, OverflowError) as exc:
        raise IntegrationError(f'Invalid JSON data: {exc}') from exc


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _digest(value: dict, field: str) -> str:
    return _sha(_json_bytes({key: item for key, item in value.items() if key != field}))


def _relative(value: object, *, internal: bool = False) -> str:
    if not isinstance(value, str) or not value or len(value) > 1024:
        raise IntegrationError('File paths must be nonempty bounded relative strings')
    parts = value.split('/')
    if any(not part or part in {'.', '..'} or part[-1:] in {' ', '.'}
           or _DEVICES.match(part) or any(ord(c) < 32 or c in '\\:*?"<>|' for c in part)
           for part in parts):
        raise IntegrationError(f'Unsafe or aliased relative path: {value!r}')
    folded = value.casefold()
    if not internal and (folded == '.rtostwin' or any(
            folded == control or folded.startswith(control + '/')
            for control in (_MANIFEST, _LOCK, _BACKUPS))):
        raise IntegrationError(f'Transaction control path cannot be changed: {value}')
    return value


def _guard(path: Path) -> None:
    """Reject links/reparse points, hardlinks and existing spelling aliases."""
    path = path.absolute()
    current = Path(path.anchor)
    for part in path.parts[1:]:
        try:
            if current.exists():
                with os.scandir(current) as entries:
                    count = 0
                    for entry in entries:
                        count += 1
                        if count > 20000:
                            raise IntegrationError(f'Directory entry limit exceeded: {current}')
                        if entry.name.casefold() == part.casefold() and entry.name != part:
                            raise IntegrationError(f'Case alias refused: {current / part}')
            current /= part
            info = current.lstat()
        except FileNotFoundError:
            # No later component can exist without this directory.
            return
        except OSError as exc:
            raise IntegrationError(f'Cannot inspect {current}: {exc}') from exc
        if stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400:
            raise IntegrationError(f'Link or reparse point refused: {current}')
        if stat.S_ISREG(info.st_mode) and info.st_nlink > 1:
            raise IntegrationError(f'Hard-linked file refused: {current}')
        if os.name == 'nt' and current.resolve(strict=True) != current:
            raise IntegrationError(f'Filesystem path alias refused: {current}')
        if current != path and not stat.S_ISDIR(info.st_mode):
            raise IntegrationError(f'Parent is not a directory: {current}')


def _root(value: Path | str, *, canonical: bool = False) -> Path:
    if not isinstance(value, (str, Path)):
        raise IntegrationError('project_root must be a path')
    if not str(value) or '\x00' in str(value) or len(str(value)) > 32768:
        raise IntegrationError('project_root is empty, invalid or oversized')
    raw = Path(value)
    if canonical and (not raw.is_absolute() or str(raw) != value):
        raise IntegrationError('Plan project_root must use an absolute canonical path')
    absolute = raw.absolute()
    _guard(absolute)
    if not absolute.is_dir():
        raise IntegrationError(f'Project root is not a directory: {absolute}')
    resolved = absolute.resolve(strict=True)
    if canonical and str(resolved) != value:
        raise IntegrationError('Plan project_root is not canonical')
    return resolved


def _target(root: Path, relative: str) -> Path:
    path = root.joinpath(*_relative(relative, internal=True).split('/'))
    _guard(path)
    return path


def _read(path: Path, limit: int = MAX_FILE_BYTES) -> bytes | None:
    _guard(path)
    try:
        info = path.stat()
    except FileNotFoundError:
        return None
    if not stat.S_ISREG(info.st_mode):
        raise IntegrationError(f'Expected a regular file: {path}')
    if info.st_size > limit:
        raise IntegrationError(f'File exceeds {limit} byte limit: {path}')
    with path.open('rb') as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise IntegrationError(f'File exceeds {limit} byte limit: {path}')
    return data


def _decode(encoded: object, digest: object, *, optional: bool) -> bytes | None:
    if optional and encoded is None and digest is None:
        return None
    if not isinstance(encoded, str) or len(encoded) > ((MAX_FILE_BYTES + 2) // 3) * 4:
        raise IntegrationError('Invalid or oversized base64 file data')
    if not isinstance(digest, str) or not _HASH.fullmatch(digest):
        raise IntegrationError('Invalid SHA-256 digest')
    try:
        data = base64.b64decode(encoded, validate=True)
    except (ValueError, binascii.Error) as exc:
        raise IntegrationError('Invalid base64 file data') from exc
    if len(data) > MAX_FILE_BYTES or base64.b64encode(data).decode('ascii') != encoded:
        raise IntegrationError('Oversized or noncanonical base64 file data')
    if _sha(data) != digest:
        raise IntegrationError('File content does not match its SHA-256 digest')
    return data


def _metadata(value: object, depth: int = 0) -> None:
    if depth > 32:
        raise IntegrationError('Metadata nesting exceeds limit')
    if isinstance(value, dict):
        for key, child in value.items():
            if not isinstance(key, str):
                raise IntegrationError('Metadata object keys must be strings')
            _metadata(child, depth + 1)
    elif isinstance(value, list):
        for child in value:
            _metadata(child, depth + 1)
    elif value is not None and type(value) not in (str, int, float, bool):
        raise IntegrationError('Metadata must contain JSON values only')


def _validate(plan: object) -> tuple[dict, Path, list[tuple[dict, bytes | None, bytes]]]:
    if not isinstance(plan, dict) or set(plan) != _PLAN_KEYS:
        raise IntegrationError('Invalid plan fields')
    # Snapshot before retaining operation dictionaries. The caller must not be
    # able to redirect parsed operations by mutating its original plan later.
    try:
        plan = copy.deepcopy(plan)
    except (RecursionError, RuntimeError, TypeError, ValueError) as exc:
        raise IntegrationError(f'Cannot snapshot integration plan: {exc}') from exc
    if type(plan['schema_version']) is not int or plan['schema_version'] != 1:
        raise IntegrationError('Unsupported plan schema_version')
    root = _root(plan['project_root'], canonical=True)
    if not isinstance(plan['metadata'], dict):
        raise IntegrationError('Plan metadata must be an object')
    _metadata(plan['metadata'])
    if len(_json_bytes(plan['metadata'])) > MAX_METADATA_BYTES:
        raise IntegrationError('Plan metadata exceeds size limit')
    operations = plan['operations']
    if not isinstance(operations, list) or not 1 <= len(operations) <= MAX_OPERATIONS:
        raise IntegrationError(f'Plans require 1..{MAX_OPERATIONS} operations')
    seen: set[str] = set()
    parsed = []
    total = 0
    for operation in operations:
        if not isinstance(operation, dict) or set(operation) != _OP_KEYS:
            raise IntegrationError('Invalid operation fields')
        name = _relative(operation['path'])
        folded = name.casefold()
        if folded in seen:
            raise IntegrationError(f'Duplicate or case-colliding plan path: {name}')
        seen.add(folded)
        _target(root, name)
        before = _decode(operation['before_base64'], operation['before_sha256'], optional=True)
        after = _decode(operation['after_base64'], operation['after_sha256'], optional=False)
        total += len(before or b'') + len(after)
        if total > MAX_TOTAL_BYTES:
            raise IntegrationError('Plan file contents exceed total byte limit')
        parsed.append((operation, before, after))
    for name in seen:
        if any('/'.join(name.split('/')[:i]) in seen for i in range(1, len(name.split('/')))):
            raise IntegrationError('Plan has a file/directory path collision')
    if not isinstance(plan['plan_id'], str) or plan['plan_id'] != _digest(plan, 'plan_id'):
        raise IntegrationError('Plan integrity digest does not match')
    # Copy so caller mutation cannot change a running transaction.
    plan = json.loads(_json_bytes(plan))
    return plan, root, parsed


def make_plan(project_root: Path, changes: dict[str, bytes], *, metadata: dict | None = None) -> dict:
    """Snapshot exact original bytes without writing the selected project."""
    try:
        root = _root(project_root)
        if not isinstance(changes, dict) or not 1 <= len(changes) <= MAX_OPERATIONS:
            raise IntegrationError(f'Changes require 1..{MAX_OPERATIONS} files')
        if any(not isinstance(path, str) for path in changes):
            raise IntegrationError('Changes must use relative string paths')
        operations = []
        for relative, after in sorted(changes.items()):
            _relative(relative)
            if not isinstance(after, bytes) or len(after) > MAX_FILE_BYTES:
                raise IntegrationError('Changes must contain bounded bytes values')
            before = _read(_target(root, relative))
            operations.append({'path': relative, 'before_sha256': _sha(before) if before is not None else None,
                               'before_base64': base64.b64encode(before).decode('ascii') if before is not None else None,
                               'after_sha256': _sha(after), 'after_base64': base64.b64encode(after).decode('ascii')})
        plan = {'schema_version': 1, 'project_root': str(root), 'metadata': {} if metadata is None else metadata,
                'operations': operations}
        plan['plan_id'] = _digest(plan, 'plan_id')
        return _validate(plan)[0]
    except OSError as exc:
        raise IntegrationError(f'Cannot make integration plan: {exc}') from exc


def preview_plan(plan: dict) -> str:
    """Return a unified diff; binary data is represented by exact byte hashes."""
    _, _, operations = _validate(plan)
    result = []
    for operation, before, after in operations:
        name = operation['path']
        try:
            left = (before or b'').decode('utf-8')
            right = after.decode('utf-8')
            if '\x00' in left or '\x00' in right:
                raise UnicodeError()
        except UnicodeError:
            result.append(f'--- {name if before is not None else "/dev/null"}\n+++ {name}\n'
                          f'Binary bytes: {operation["before_sha256"] or "absent"} -> {operation["after_sha256"]}\n')
            continue
        for line in difflib.unified_diff(left.splitlines(keepends=True), right.splitlines(keepends=True),
                                         fromfile=name if before is not None else '/dev/null', tofile=name):
            result.append(line if line.endswith('\n') else line + '\n\\ No newline at end of file\n')
    return ''.join(result)


def _json_object(pairs: list) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise IntegrationError('Duplicate JSON object key in manifest')
        result[key] = value
    return result


def _manifest(root: Path) -> dict | None:
    data = _read(_target(root, _MANIFEST), MAX_DOCUMENT_BYTES)
    if data is None:
        return None
    try:
        manifest = json.loads(data, object_pairs_hook=_json_object)
    except (ValueError, UnicodeError, RecursionError) as exc:
        raise IntegrationError(f'Invalid integration manifest: {exc}') from exc
    if not isinstance(manifest, dict) or set(manifest) != {'schema_version', 'stage', 'plan', 'manifest_sha256'}:
        raise IntegrationError('Invalid integration manifest fields')
    if type(manifest['schema_version']) is not int or manifest['schema_version'] != 1:
        raise IntegrationError('Unsupported manifest schema')
    if not isinstance(manifest['stage'], str) or manifest['stage'] not in {'applying', 'applied', 'undoing', 'failed'}:
        raise IntegrationError('Invalid transaction stage')
    if manifest['manifest_sha256'] != _digest(manifest, 'manifest_sha256'):
        raise IntegrationError('Manifest integrity digest does not match')
    _, plan_root, _ = _validate(manifest['plan'])
    if plan_root != root:
        raise IntegrationError('Manifest belongs to a different project root')
    return manifest


def _journal(plan: dict, stage: str) -> dict:
    value = {'schema_version': 1, 'stage': stage, 'plan': plan}
    value['manifest_sha256'] = _digest(value, 'manifest_sha256')
    return value


def _backup_name(plan: dict, index: int) -> str:
    return f'{_BACKUPS}/{plan["plan_id"]}/{index:04d}.bin'


def _check_backups(root: Path, plan: dict, parsed: list) -> None:
    for index, (_, before, _) in enumerate(parsed):
        if before is not None and _read(_target(root, _backup_name(plan, index))) != before:
            raise IntegrationError(f'Backup is missing or corrupt for {parsed[index][0]["path"]}')


def _check_files(root: Path, parsed: list, *, after: bool) -> None:
    for operation, before_bytes, after_bytes in parsed:
        if _read(_target(root, operation['path'])) != (after_bytes if after else before_bytes):
            raise IntegrationError(f'File changed or collided: {operation["path"]}; regenerate the plan or preserve your edit')


def integration_status(project_root: Path) -> dict:
    """Inspect transaction provenance and owned file integrity without mutation."""
    try:
        root = _root(project_root)
        manifest = _manifest(root)
        lock = _target(root, _LOCK)
        backups = _target(root, _BACKUPS)
        if backups.exists() and not backups.is_dir():
            raise IntegrationError('Backup path is not a directory')
        orphan = manifest is None and backups.is_dir() and next(backups.iterdir(), None) is not None
        if lock.exists() or orphan or (manifest and manifest['stage'] != 'applied'):
            return {'status': 'interrupted', 'stage': manifest['stage'] if manifest else 'unknown',
                    'plan_id': manifest['plan']['plan_id'] if manifest else None,
                    'reason': 'Unfinished transaction or stale lock/backup; inspect and recover explicitly'}
        if manifest is None:
            return {'status': 'absent', 'project_root': str(root)}
        plan, _, parsed = _validate(manifest['plan'])
        _check_backups(root, plan, parsed)
        modified = [op['path'] for op, _, after in parsed if _read(_target(root, op['path'])) != after]
        return {'status': 'modified' if modified else 'applied', 'stage': 'applied',
                'plan_id': plan['plan_id'], 'project_root': str(root), 'modified': modified,
                'metadata': plan['metadata'], 'files': [op['path'] for op, _, _ in parsed]}
    except OSError as exc:
        raise IntegrationError(f'Cannot inspect integration: {exc}') from exc


def _mkdir(path: Path, created: list[Path]) -> None:
    _guard(path)
    missing = []
    current = path
    while not current.exists():
        missing.append(current)
        current = current.parent
    for directory in reversed(missing):
        directory.mkdir()
        created.append(directory)
    if not path.is_dir():
        raise IntegrationError(f'Expected a directory: {path}')


def _write(path: Path, data: bytes) -> None:
    """Replace one checked file atomically using a same-directory temporary."""
    _guard(path)
    fd, temporary = tempfile.mkstemp(prefix='.rtostwin-', suffix='.tmp', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        if path.exists():
            os.chmod(temporary, stat.S_IMODE(path.stat().st_mode))
        _guard(path)
        os.replace(temporary, path)
    finally:
        if os.path.lexists(temporary):
            os.unlink(temporary)


def _create(path: Path, data: bytes, *, on_publish=None) -> None:
    """Publish a complete new file without replacing a concurrent collision.

    A same-directory hard link supplies atomic create-if-absent on NTFS and
    POSIX filesystems. Unsupported filesystems fail and roll back; an unsafe
    replace fallback would silently overwrite another writer's new file.
    """
    _guard(path)
    fd, temporary = tempfile.mkstemp(prefix='.rtostwin-', suffix='.tmp', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        _guard(path)
        os.link(temporary, path, follow_symlinks=False)
        if on_publish is not None:
            # Ownership starts at publication, including cleanup failures.
            on_publish()
    finally:
        if os.path.lexists(temporary):
            try:
                os.unlink(temporary)
            except OSError:
                # A transient cleanup failure must still enter transaction
                # rollback, with the final link recorded as owned. Retry only
                # cleanup so that its temporary hardlink does not block that
                # rollback's conservative link checks.
                try:
                    os.unlink(temporary)
                except OSError:
                    pass
                raise


def _save_manifest(root: Path, plan: dict, stage: str) -> None:
    _write(_target(root, _MANIFEST), _json_bytes(_journal(plan, stage)) + b'\n')


def _remove(path: Path) -> None:
    _guard(path)
    path.unlink()


def _remove_empty(created: list[Path]) -> None:
    for directory in reversed(created):
        try:
            _guard(directory)
            directory.rmdir()
        except OSError:
            pass  # User-created content is never recursively removed.


def _restore(root: Path, applied: list, *, undo: bool) -> None:
    """Rollback only bytes this attempt still owns; preserve concurrent edits."""
    for operation, before, after in reversed(applied):
        path = _target(root, operation['path'])
        current = before if undo else after
        target = after if undo else before
        if _read(path) != current:
            raise IntegrationError(f'Concurrent edit prevents rollback: {operation["path"]}')
        if target is None:
            _remove(path)
        elif current is None:
            _create(path, target)
        else:
            _write(path, target)


def _lock(root: Path, plan: dict) -> Path:
    path = _target(root, _LOCK)
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError as exc:
        raise IntegrationError('Another or interrupted transaction owns the integration lock') from exc
    with os.fdopen(fd, 'wb') as stream:
        stream.write(plan['plan_id'].encode('ascii'))
    return path


def apply_plan(plan: dict) -> dict:
    """Apply a validated plan after complete preflight; ordinary errors roll back."""
    plan, root, parsed = _validate(plan)
    state = integration_status(root)
    if state['status'] == 'applied' and state['plan_id'] == plan['plan_id']:
        return {**state, 'status': 'already_applied'}
    if state['status'] != 'absent':
        raise IntegrationError('An existing, modified or interrupted integration requires undo/recovery first')
    _check_files(root, parsed, after=False)
    backup_dir = _target(root, f'{_BACKUPS}/{plan["plan_id"]}')
    if backup_dir.exists():
        raise IntegrationError('Backup directory already exists; recover previous transaction first')
    created: list[Path] = []
    backups_written: list[Path] = []
    applied = []
    lock = None
    journal_written = False
    try:
        _mkdir(root / '.rtostwin', created)
        lock = _lock(root, plan)
        # Recheck after acquiring the lock, before journal/file mutations.
        if _manifest(root) is not None or backup_dir.exists():
            raise IntegrationError('Integration state changed while preparing transaction')
        _check_files(root, parsed, after=False)
        _save_manifest(root, plan, 'applying')
        journal_written = True
        _mkdir(backup_dir, created)
        for index, (_, before, _) in enumerate(parsed):
            if before is not None:
                path = _target(root, _backup_name(plan, index))
                _write(path, before)
                backups_written.append(path)
        _check_backups(root, plan, parsed)
        for operation, before, after in parsed:
            path = _target(root, operation['path'])
            _mkdir(path.parent, created)
            if _read(path) != before:
                raise IntegrationError(f'File changed during apply: {operation["path"]}')
            if before is None:
                _create(path, after, on_publish=lambda: applied.append((operation, before, after)))
            else:
                _write(path, after)
                applied.append((operation, before, after))
        _check_files(root, parsed, after=True)
        _save_manifest(root, plan, 'applied')
    except (OSError, IntegrationError) as exc:
        try:
            _restore(root, applied, undo=False)
            for path in backups_written:
                _remove(path)
            if journal_written:
                _remove(_target(root, _MANIFEST))
        except (OSError, IntegrationError) as rollback:
            # Keep the journal and lock as explicit interrupted evidence.
            lock = None
            raise IntegrationError(f'Apply failed: {exc}; rollback incomplete: {rollback}; inspect transaction journal') from exc
        raise IntegrationError(f'Apply failed; changes rolled back: {exc}') from exc
    finally:
        if lock is not None:
            _remove(lock)
        _remove_empty(created)
    return {'status': 'applied', 'plan_id': plan['plan_id'], 'project_root': str(root),
            'files': [op['path'] for op, _, _ in parsed], 'metadata': plan['metadata']}


def undo_integration(project_root: Path) -> dict:
    """Restore exact originals only when every owned file and backup still matches."""
    root = _root(project_root)
    state = integration_status(root)
    if state['status'] == 'absent':
        return state
    if state['status'] != 'applied':
        raise IntegrationError('Modified or interrupted integration cannot be undone automatically')
    manifest = _manifest(root)
    plan, _, parsed = _validate(manifest['plan'])
    _check_files(root, parsed, after=True)
    _check_backups(root, plan, parsed)
    lock = None
    restored = []
    journal_written = False
    try:
        lock = _lock(root, plan)
        if _manifest(root) != manifest:
            raise IntegrationError('Integration manifest changed during undo')
        _check_files(root, parsed, after=True)
        _check_backups(root, plan, parsed)
        _save_manifest(root, plan, 'undoing')
        journal_written = True
        for operation, before, after in parsed:
            path = _target(root, operation['path'])
            if _read(path) != after:
                raise IntegrationError(f'File changed during undo: {operation["path"]}')
            if before is None:
                _remove(path)
            else:
                _write(path, before)
            restored.append((operation, before, after))
        _check_files(root, parsed, after=False)
        # Keep the journal through backup cleanup so interruption remains visible.
        for index, (_, before, _) in enumerate(parsed):
            if before is not None:
                _remove(_target(root, _backup_name(plan, index)))
        _remove(_target(root, _MANIFEST))
    except (OSError, IntegrationError) as exc:
        if not journal_written:
            raise IntegrationError(f'Undo refused before mutation: {exc}') from exc
        try:
            _restore(root, restored, undo=True)
            # Cleanup itself can fail: reconstitute verified backup bytes.
            for index, (_, before, _) in enumerate(parsed):
                if before is not None:
                    _write(_target(root, _backup_name(plan, index)), before)
            _save_manifest(root, plan, 'applied')
        except (OSError, IntegrationError) as rollback:
            lock = None
            raise IntegrationError(f'Undo failed: {exc}; rollback incomplete: {rollback}; inspect transaction journal') from exc
        raise IntegrationError(f'Undo failed; integrated changes restored: {exc}') from exc
    finally:
        if lock is not None:
            _remove(lock)
    # Remove only empty owned directories; never walk/delete unrelated contents.
    owned = {root / '.rtostwin', root / _BACKUPS, root / _BACKUPS / plan['plan_id']}
    for operation, before, _ in parsed:
        if before is None:
            parent = (root / operation['path']).parent
            while parent != root:
                owned.add(parent)
                parent = parent.parent
    _remove_empty(sorted(owned, key=lambda p: len(p.parts)))
    return {'status': 'undone', 'plan_id': plan['plan_id'], 'project_root': str(root)}
