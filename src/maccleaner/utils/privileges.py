import logging
import os
import subprocess
import shlex
from pathlib import Path

log = logging.getLogger(__name__)


def run_with_privileges(command: str) -> bool:
    """Run a shell command with admin privileges via osascript. Returns True on success."""
    escaped = command.replace("\\", "\\\\").replace('"', '\\"')
    script = f'do shell script "{escaped}" with administrator privileges'
    result = subprocess.run(
        ["osascript", "-e", script],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        log.warning("Privileged command failed: %s\nstderr: %s", command, result.stderr.strip())
    return result.returncode == 0


def run_privileged_batch(commands: list[str]) -> bool:
    """Run multiple shell commands in a single osascript admin prompt.

    This asks for the password only once, regardless of how many commands
    are in the batch.  Returns True if the combined script exited 0.
    """
    if not commands:
        return True
    # Use semicolons so that one failure doesn't prevent subsequent removals
    combined = " ; ".join(commands)
    return run_with_privileges(combined)


def needs_privileges(path: Path) -> bool:
    """Return True if deleting this path requires elevated privileges.

    Checks both known system prefixes AND actual filesystem permissions,
    so root-owned files in /Applications are correctly detected.
    """
    privileged_prefixes = [
        "/Applications/",
        "/Library/",
        "/usr/local/",
        "/private/var/db/",
        "/var/db/",
        "/System/",
    ]
    path_str = str(path)
    if any(path_str.startswith(p) for p in privileged_prefixes):
        return True

    # Fallback: check if the user can actually write to the parent directory
    # (needed for paths we didn't anticipate in the prefix list)
    parent = path.parent
    if parent.exists() and not os.access(parent, os.W_OK):
        return True

    return False


def needs_full_disk_access(path: Path) -> bool:
    """Return True if the path is in a macOS sandbox-protected directory.

    These paths cannot be deleted even with sudo — the app must be granted
    Full Disk Access in System Settings > Privacy & Security.
    """
    home = str(Path.home())
    fda_prefixes = [
        f"{home}/Library/Containers/",
        f"{home}/Library/Group Containers/",
    ]
    path_str = str(path)
    return any(path_str.startswith(p) for p in fda_prefixes)
