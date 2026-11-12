"""Lexical path checks before resolution or I/O into generation inputs."""
from pathlib import Path
import stat


def reject_links(path):
    path = Path(path).absolute()
    for part in (path, *path.parents):
        # Keep is_symlink for non-Windows and hosts that simulate this boundary.
        if part.is_symlink():
            raise ValueError(f'symlink path unsupported: {part}')
        try:
            info = part.lstat()
        except (FileNotFoundError, NotADirectoryError):
            continue
        attributes = getattr(info, 'st_file_attributes', 0)
        if attributes & getattr(stat, 'FILE_ATTRIBUTE_REPARSE_POINT', 0x400):
            raise ValueError(f'reparse point or junction path unsupported: {part}')
