import pytest
from maccleaner.db.database import Database
from maccleaner.db.models import MonitoredInstall, MonitoredFile, ScanRecord, ScanFile


def test_wal_mode(tmp_db):
    row = tmp_db.execute("PRAGMA journal_mode").fetchone()
    assert row[0] == "wal"


def test_tables_created(tmp_db):
    tables = {r[0] for r in tmp_db.execute(
        "SELECT name FROM sqlite_master WHERE type='table'"
    ).fetchall()}
    assert {"monitored_installs", "monitored_files", "scan_history",
            "scan_history_files", "preferences"}.issubset(tables)


def test_monitored_install_crud(tmp_db):
    install = MonitoredInstall(app_name="TestApp", started_at="2026-01-01T00:00:00")
    install_id = tmp_db.insert_monitored_install(install)
    assert install_id == 1

    tmp_db.complete_monitored_install(install_id, "2026-01-01T01:00:00")
    installs = tmp_db.get_monitored_installs()
    assert len(installs) == 1
    assert installs[0].completed_at == "2026-01-01T01:00:00"


def test_monitored_files(tmp_db):
    install = MonitoredInstall(app_name="TestApp", started_at="2026-01-01T00:00:00")
    install_id = tmp_db.insert_monitored_install(install)

    files = [
        MonitoredFile(monitor_id=install_id, file_path="/Applications/Test.app", change_type="new"),
        MonitoredFile(monitor_id=install_id, file_path="~/Library/Preferences/test.plist", change_type="new"),
    ]
    tmp_db.insert_monitored_files(files)

    result = tmp_db.get_monitored_files(install_id)
    assert len(result) == 2
    assert result[0].file_path == "/Applications/Test.app"


def test_scan_record_crud(tmp_db):
    record = ScanRecord(
        app_name="TestApp", bundle_id="com.test.app", scanned_at="2026-01-01T00:00:00"
    )
    scan_id = tmp_db.insert_scan_record(record)
    assert scan_id == 1

    tmp_db.update_scan_record(scan_id, files_removed=3, status="completed")


def test_scan_files_crash_recovery(tmp_db):
    record = ScanRecord(app_name="TestApp", scanned_at="2026-01-01T00:00:00")
    scan_id = tmp_db.insert_scan_record(record)

    files = [ScanFile(scan_id=scan_id, file_path=f"/tmp/file{i}") for i in range(3)]
    tmp_db.insert_scan_files(files)

    tmp_db.update_scan_file_status(scan_id, "/tmp/file0", "completed")
    result = tmp_db.get_scan_files(scan_id)
    assert result[0].removal_status == "completed"
    assert result[1].removal_status == "pending"


def test_preferences(tmp_db):
    assert tmp_db.get_preference("removal_method") is None
    assert tmp_db.get_preference("removal_method", "trash") == "trash"

    tmp_db.set_preference("removal_method", "permanent")
    assert tmp_db.get_preference("removal_method") == "permanent"

    tmp_db.set_preference("removal_method", "trash")
    assert tmp_db.get_preference("removal_method") == "trash"


def test_incomplete_scans(tmp_db):
    r1 = ScanRecord(app_name="App1", scanned_at="2026-01-01T00:00:00", removal_status="partial")
    r2 = ScanRecord(app_name="App2", scanned_at="2026-01-01T00:00:00", removal_status="completed")
    tmp_db.insert_scan_record(r1)
    tmp_db.insert_scan_record(r2)

    incomplete = tmp_db.get_incomplete_scans()
    assert len(incomplete) == 1
    assert incomplete[0].app_name == "App1"
