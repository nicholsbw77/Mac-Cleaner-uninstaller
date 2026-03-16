import subprocess
import shlex
from pathlib import Path


def run_with_privileges(command: str) -> bool:
    """Run a shell command with admin privileges via osascript. Returns True on success."""
    escaped = command.replace('"', '\\"')
    script = f'do shell script "{escaped}" with administrator privileges'
    result = subprocess.run(
        ["osascript", "-e", script],
        capture_output=True,
        text=True,
    )
    return result.returncode == 0


def needs_privileges(path: Path) -> bool:
    """Return True if deleting this path requires elevated privileges."""
    privileged_prefixes = [
        "/Library/",
        "/usr/local/",
        "/private/var/db/",
        "/var/db/",
        "/System/",
    ]
    # ~/Library/Containers and ~/Library/Group Containers require Full Disk Access
    # on modern macOS; fall back to privileged removal for these too.
    home = str(Path.home())
    user_protected_prefixes = [
        f"{home}/Library/Containers/",
        f"{home}/Library/Group Containers/",
    ]
    path_str = str(path)
    return any(path_str.startswith(p) for p in privileged_prefixes + user_protected_prefixes)
