import subprocess
from pathlib import Path


def mdfind_query(query: str, timeout: int = 10) -> list[Path]:
    try:
        result = subprocess.run(
            ["mdfind", query],
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        if result.returncode == 0:
            return [Path(p) for p in result.stdout.strip().splitlines() if p]
    except (subprocess.TimeoutExpired, FileNotFoundError):
        pass
    return []


def find_by_bundle_id(bundle_id: str, timeout: int = 10) -> list[Path]:
    return mdfind_query(f'kMDItemCFBundleIdentifier == "{bundle_id}"', timeout)


def find_by_name(app_name: str, timeout: int = 10) -> list[Path]:
    return mdfind_query(f'-name "{app_name}"', timeout)
