import plistlib
import pytest
from pathlib import Path
from unittest.mock import patch

from maccleaner.scanner.discovery import discover_apps, _is_system_path, _collect_app


def make_app(base: Path, name: str, bundle_id: str) -> Path:
    app = base / f"{name}.app"
    contents = app / "Contents"
    contents.mkdir(parents=True)
    with open(contents / "Info.plist", "wb") as f:
        plistlib.dump({
            "CFBundleIdentifier": bundle_id,
            "CFBundleDisplayName": name,
            "CFBundleShortVersionString": "1.0",
        }, f)
    return app


def test_is_system_path():
    from pathlib import Path
    assert _is_system_path(Path("/System/Applications/Calculator.app"))
    assert not _is_system_path(Path("/Applications/Firefox.app"))
    assert not _is_system_path(Path.home() / "Applications" / "MyApp.app")


def test_discover_finds_apps(tmp_path):
    make_app(tmp_path, "AppOne", "com.test.appone")
    make_app(tmp_path, "AppTwo", "com.test.apptwo")

    with patch("maccleaner.scanner.discovery.USER_APP_DIRS", [tmp_path]):
        apps = discover_apps()

    assert len(apps) == 2
    names = [a.name for a in apps]
    assert "AppOne" in names
    assert "AppTwo" in names


def test_discover_deduplicates(tmp_path):
    make_app(tmp_path, "AppOne", "com.test.appone")
    # Make a second dir with the same bundle ID
    dir2 = tmp_path / "extra"
    dir2.mkdir()
    make_app(dir2, "AppOneCopy", "com.test.appone")

    with patch("maccleaner.scanner.discovery.USER_APP_DIRS", [tmp_path, dir2]):
        apps = discover_apps()

    bundle_ids = [a.bundle_id for a in apps]
    assert bundle_ids.count("com.test.appone") == 1


def test_discover_sorted_alphabetically(tmp_path):
    make_app(tmp_path, "Zebra", "com.test.zebra")
    make_app(tmp_path, "Apple", "com.test.apple")
    make_app(tmp_path, "Mango", "com.test.mango")

    with patch("maccleaner.scanner.discovery.USER_APP_DIRS", [tmp_path]):
        apps = discover_apps()

    assert [a.name for a in apps] == ["Apple", "Mango", "Zebra"]


def test_discover_skips_non_apps(tmp_path):
    make_app(tmp_path, "RealApp", "com.test.real")
    (tmp_path / "NotAnApp.txt").write_text("hello")
    (tmp_path / "SomeFolder").mkdir()

    with patch("maccleaner.scanner.discovery.USER_APP_DIRS", [tmp_path]):
        apps = discover_apps()

    assert len(apps) == 1


def test_discover_scans_subdirectory(tmp_path):
    utilities = tmp_path / "Utilities"
    utilities.mkdir()
    make_app(utilities, "UtilApp", "com.test.util")

    with patch("maccleaner.scanner.discovery.USER_APP_DIRS", [tmp_path]):
        apps = discover_apps()

    assert any(a.bundle_id == "com.test.util" for a in apps)
