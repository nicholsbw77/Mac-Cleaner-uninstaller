import plistlib
from dataclasses import dataclass
from pathlib import Path
from typing import Optional


@dataclass
class AppInfo:
    path: Path
    name: str
    bundle_id: str
    version: str
    developer: str
    icon_path: Optional[Path] = None

    @property
    def display_name(self) -> str:
        return self.name or self.path.stem


def read_app_info(app_path: Path) -> Optional["AppInfo"]:
    plist = _load_plist(app_path)
    if plist is None:
        return None

    bundle_id = plist.get("CFBundleIdentifier", "")

    name = (
        plist.get("CFBundleDisplayName")
        or plist.get("CFBundleName")
        or app_path.stem
    )
    version = plist.get("CFBundleShortVersionString") or plist.get("CFBundleVersion", "")

    # If no bundle ID, synthesize one from the app name so it can still be listed
    if not bundle_id:
        safe_name = name.lower().replace(" ", "-").replace(".", "-")
        bundle_id = f"unknown.{safe_name}"

    developer = _extract_developer(bundle_id, plist)
    icon_path = _find_icon(app_path, plist)

    return AppInfo(
        path=app_path,
        name=name,
        bundle_id=bundle_id,
        version=version,
        developer=developer,
        icon_path=icon_path,
    )


def _load_plist(app_path: Path) -> Optional[dict]:
    """Load Info.plist from a standard or iOS WrappedBundle app."""
    # Standard macOS app: Contents/Info.plist
    plist_path = app_path / "Contents" / "Info.plist"
    if plist_path.exists():
        try:
            with open(plist_path, "rb") as f:
                return plistlib.load(f)
        except Exception:
            return None

    # iOS/iPad app on Apple Silicon: Wrapper/<AppName>.app/Info.plist
    wrapper_dir = app_path / "Wrapper"
    if wrapper_dir.is_dir():
        for child in wrapper_dir.iterdir():
            if child.suffix == ".app":
                plist_path = child / "Info.plist"
                if plist_path.exists():
                    try:
                        with open(plist_path, "rb") as f:
                            return plistlib.load(f)
                    except Exception:
                        pass

    return None


def _extract_developer(bundle_id: str, plist: dict) -> str:
    parts = bundle_id.split(".")
    if len(parts) >= 2:
        return parts[1]
    return ""


def _find_icon(app_path: Path, plist: dict) -> Optional[Path]:
    icon_file = plist.get("CFBundleIconFile", "")
    if not icon_file:
        icon_names = plist.get("CFBundleIcons", {}).get("CFBundlePrimaryIcon", {}).get("CFBundleIconFiles", [])
        icon_file = icon_names[0] if icon_names else ""

    if not icon_file:
        return None

    resources_dir = app_path / "Contents" / "Resources"
    for ext in ("", ".icns", ".png"):
        candidate = resources_dir / (icon_file + ext)
        if candidate.exists():
            return candidate

    return None
