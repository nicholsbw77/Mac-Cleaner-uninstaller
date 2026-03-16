import plistlib
import pytest
from pathlib import Path
from maccleaner.scanner.app_info import read_app_info


def make_app(tmp_path, bundle_id="com.test.myapp", name="MyApp", version="1.0") -> Path:
    app = tmp_path / "MyApp.app"
    contents = app / "Contents"
    contents.mkdir(parents=True)
    resources = contents / "Resources"
    resources.mkdir()

    plist = {
        "CFBundleIdentifier": bundle_id,
        "CFBundleDisplayName": name,
        "CFBundleShortVersionString": version,
        "CFBundleIconFile": "AppIcon",
    }
    with open(contents / "Info.plist", "wb") as f:
        plistlib.dump(plist, f)

    (resources / "AppIcon.icns").write_bytes(b"fake")
    return app


def test_read_app_info_basic(tmp_path):
    app = make_app(tmp_path)
    info = read_app_info(app)
    assert info is not None
    assert info.bundle_id == "com.test.myapp"
    assert info.name == "MyApp"
    assert info.version == "1.0"
    assert info.developer == "test"


def test_read_app_info_icon(tmp_path):
    app = make_app(tmp_path)
    info = read_app_info(app)
    assert info.icon_path is not None
    assert info.icon_path.exists()


def test_read_app_info_missing_plist(tmp_path):
    app = tmp_path / "Fake.app"
    app.mkdir()
    assert read_app_info(app) is None


def test_read_app_info_no_bundle_id(tmp_path):
    app = tmp_path / "NoBundleID.app"
    contents = app / "Contents"
    contents.mkdir(parents=True)
    with open(contents / "Info.plist", "wb") as f:
        plistlib.dump({"CFBundleName": "NoBundleID"}, f)
    assert read_app_info(app) is None
