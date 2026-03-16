from pathlib import Path
from typing import Optional

from maccleaner.scanner.app_info import AppInfo, read_app_info

SYSTEM_APP_DIRS = {
    Path("/System/Applications"),
    Path("/System/Library"),
}

USER_APP_DIRS = [
    Path("/Applications"),
    Path.home() / "Applications",
]


def discover_apps() -> list[AppInfo]:
    apps: list[AppInfo] = []
    seen_bundle_ids: set[str] = set()

    for app_dir in USER_APP_DIRS:
        if not app_dir.exists():
            continue
        for path in sorted(app_dir.iterdir()):
            _collect_app(path, apps, seen_bundle_ids)

    apps.sort(key=lambda a: a.name.lower())
    return apps


def _collect_app(path: Path, apps: list[AppInfo], seen: set[str]) -> None:
    if path.suffix != ".app":
        # Check one level of subdirectory (e.g. /Applications/Utilities/)
        if path.is_dir() and not _is_system_path(path):
            for sub in sorted(path.iterdir()):
                if sub.suffix == ".app":
                    _collect_app(sub, apps, seen)
        return

    if _is_system_path(path):
        return

    info = read_app_info(path)
    if info is None:
        return
    if info.bundle_id in seen:
        return

    seen.add(info.bundle_id)
    apps.append(info)


def _is_system_path(path: Path) -> bool:
    for sys_dir in SYSTEM_APP_DIRS:
        try:
            path.relative_to(sys_dir)
            return True
        except ValueError:
            pass
    return False


def is_app_running(bundle_id: str) -> bool:
    try:
        from AppKit import NSWorkspace
        running = NSWorkspace.sharedWorkspace().runningApplications()
        for app in running:
            if app.bundleIdentifier() == bundle_id:
                return True
    except Exception:
        pass
    return False
