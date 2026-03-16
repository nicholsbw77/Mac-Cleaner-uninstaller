from dataclasses import dataclass


@dataclass
class FileChange:
    path: str
    change_type: str  # 'new' or 'modified'


def diff_snapshots(before: dict[str, float], after: dict[str, float]) -> list[FileChange]:
    """
    Compare two snapshots and return new or modified files.
    Deleted files are ignored (we care about what was added/changed).
    """
    changes: list[FileChange] = []
    for path, mtime in after.items():
        if path not in before:
            changes.append(FileChange(path=path, change_type="new"))
        elif mtime != before[path]:
            changes.append(FileChange(path=path, change_type="modified"))
    return changes
