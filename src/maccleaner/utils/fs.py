import os
from pathlib import Path


def path_size(path: Path) -> int:
    if not path.exists() and not path.is_symlink():
        return 0
    if path.is_symlink():
        return path.lstat().st_size
    if path.is_file():
        return path.stat().st_size
    total = 0
    try:
        for entry in os.scandir(path):
            ep = Path(entry.path)
            if entry.is_symlink() or entry.is_file(follow_symlinks=False):
                total += entry.stat(follow_symlinks=False).st_size
            elif entry.is_dir(follow_symlinks=False):
                total += path_size(ep)
    except PermissionError:
        pass
    return total


def is_symlink_or_alias(path: Path) -> bool:
    return path.is_symlink()


def resolve_link(path: Path) -> Path:
    if path.is_symlink():
        return path.resolve()
    return path


def format_size(size_bytes: int) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if size_bytes < 1024:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.1f} TB"
