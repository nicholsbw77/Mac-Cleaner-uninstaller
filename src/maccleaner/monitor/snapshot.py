import os
from pathlib import Path


def take_snapshot(directories: list[Path]) -> dict[str, float]:
    """
    Walk directories and record path -> mtime mappings.
    Skips paths that raise PermissionError.
    Returns dict of absolute path string -> modification time.
    """
    snapshot: dict[str, float] = {}
    for base in directories:
        base = Path(base).expanduser()
        if not base.exists():
            continue
        try:
            for root, dirs, files in os.walk(base, followlinks=False):
                root_path = Path(root)
                for name in files + dirs:
                    path = root_path / name
                    try:
                        snapshot[str(path)] = path.lstat().st_mtime
                    except (PermissionError, OSError):
                        pass
        except PermissionError:
            pass
    return snapshot
