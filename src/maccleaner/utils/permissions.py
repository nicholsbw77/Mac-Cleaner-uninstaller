import os
from pathlib import Path


def check_full_disk_access() -> bool:
    """
    Returns True if the app has Full Disk Access.
    Detects by attempting to read a known protected directory.
    """
    protected_paths = [
        Path.home() / "Library" / "Mail",
        Path.home() / "Library" / "Messages",
        Path("/Library/Application Support/com.apple.TCC"),
    ]
    for path in protected_paths:
        if path.exists():
            try:
                list(path.iterdir())
                return True
            except PermissionError:
                continue
    # If we can't even check, assume we don't have it
    return False


def check_sip_protected(path: Path) -> bool:
    """
    Returns True if path appears to be SIP-protected (not writable).
    """
    sip_roots = [
        Path("/System"),
        Path("/usr/bin"),
        Path("/usr/sbin"),
        Path("/sbin"),
        Path("/bin"),
    ]
    path_str = str(path)
    for root in sip_roots:
        try:
            path.relative_to(root)
            return True
        except ValueError:
            pass
    return not os.access(str(path), os.W_OK) and path_str.startswith("/System")
