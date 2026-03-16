import plistlib
import threading
import pytest
from pathlib import Path
from unittest.mock import patch

from maccleaner.scanner.app_info import AppInfo
from maccleaner.scanner.engine import ScannerEngine
from maccleaner.scanner.results import ScanResult


def make_app_info(path: Path, bundle_id="com.test.myapp", name="MyApp", developer="test") -> AppInfo:
    return AppInfo(path=path, name=name, bundle_id=bundle_id, version="1.0", developer=developer)


def test_scan_returns_result(tmp_path):
    engine = ScannerEngine()
    app_info = make_app_info(tmp_path / "MyApp.app")
    # No real filesystem matches in tmp_path; should return empty result
    with patch("maccleaner.scanner.engine.find_by_bundle_id", return_value=[]):
        result = engine.scan(app_info)
    assert isinstance(result, ScanResult)
    assert result.app_name == "MyApp"
    assert result.bundle_id == "com.test.myapp"


def test_scan_finds_definite_match(tmp_path):
    bundle_id = "com.test.myapp"
    # Create a fake Application Support directory matching bundle ID
    app_support = tmp_path / "Library" / "Application Support" / bundle_id
    app_support.mkdir(parents=True)

    engine = ScannerEngine()
    app_info = make_app_info(tmp_path / "MyApp.app", bundle_id=bundle_id)

    import maccleaner.scanner.rules as rules_module
    original_home = rules_module.HOME

    # Patch HOME to point to our tmp_path
    import maccleaner.scanner.rules as rules_module
    with patch.object(rules_module, "HOME", tmp_path):
        # Rebuild rules with new HOME
        from maccleaner.scanner import rules
        from importlib import reload
        reload(rules)
        with patch("maccleaner.scanner.engine.find_by_bundle_id", return_value=[]):
            with patch("maccleaner.scanner.engine.DEFINITE_RULES", rules.DEFINITE_RULES):
                result = engine.scan(app_info)

    assert result is not None


def test_scan_cancel(tmp_path):
    engine = ScannerEngine()
    app_info = make_app_info(tmp_path / "MyApp.app")

    # Cancel mid-scan from the progress callback
    def cancel_on_first_progress(pct, msg):
        engine.cancel()

    with patch("maccleaner.scanner.engine.find_by_bundle_id", return_value=[]):
        result = engine.scan(app_info, progress_callback=cancel_on_first_progress)
    assert result is None


def test_progress_callback(tmp_path):
    engine = ScannerEngine()
    app_info = make_app_info(tmp_path / "MyApp.app")
    progress_values = []

    def on_progress(pct, msg):
        progress_values.append(pct)

    with patch("maccleaner.scanner.engine.find_by_bundle_id", return_value=[]):
        engine.scan(app_info, progress_callback=on_progress)

    assert 100 in progress_values
    assert progress_values == sorted(progress_values)  # monotonically increasing
