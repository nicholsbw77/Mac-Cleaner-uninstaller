import pytest
from pathlib import Path
from maccleaner.scanner.remover import _sort_children_first, FileRemover
from maccleaner.scanner.results import FoundFile


def make_found(path_str: str, confidence: str = "definite") -> FoundFile:
    return FoundFile(path=Path(path_str), size=0, confidence=confidence)


def test_sort_children_first():
    files = [
        make_found("/a"),
        make_found("/a/b/c"),
        make_found("/a/b"),
    ]
    sorted_files = _sort_children_first(files)
    paths = [str(f.path) for f in sorted_files]
    assert paths == ["/a/b/c", "/a/b", "/a"]


@pytest.mark.skip(reason="send2trash can block on macOS Accessibility prompt in CI/test context")
def test_remove_files_trash(tmp_path, tmp_db):
    target = tmp_path / "test_file.txt"
    target.write_text("hello")

    found = FoundFile(path=target, size=5, confidence="definite")
    remover = FileRemover(tmp_db, method="trash")
    removed, failed = remover.remove_files([found], app_name="TestApp")

    assert removed == 1
    assert failed == 0
    assert not target.exists()


def test_remove_files_permanent(tmp_path, tmp_db):
    target = tmp_path / "test_dir"
    target.mkdir()
    (target / "child.txt").write_text("data")

    found = FoundFile(path=target, size=100, confidence="definite")
    remover = FileRemover(tmp_db, method="permanent")
    removed, failed = remover.remove_files([found], app_name="TestApp")

    assert removed == 1
    assert failed == 0
    assert not target.exists()


def test_remove_nonexistent_file(tmp_path, tmp_db):
    ghost = FoundFile(path=tmp_path / "ghost.txt", size=0, confidence="definite")
    remover = FileRemover(tmp_db, method="permanent")
    removed, failed = remover.remove_files([ghost], app_name="TestApp")
    # Already gone counts as success
    assert removed == 1
    assert failed == 0


def test_crash_recovery_logged(tmp_path, tmp_db):
    target = tmp_path / "file.txt"
    target.write_text("data")

    found = FoundFile(path=target, size=4, confidence="definite")
    remover = FileRemover(tmp_db, method="permanent")
    remover.remove_files([found], app_name="TestApp", bundle_id="com.test.app")

    scans = tmp_db.get_incomplete_scans()
    # Should be 0 since removal succeeded (status = completed)
    assert len(scans) == 0

    history = tmp_db.execute("SELECT * FROM scan_history").fetchall()
    assert len(history) == 1
    assert history[0]["removal_status"] == "completed"


def test_removal_order_children_before_parents(tmp_path, tmp_db):
    parent = tmp_path / "parent"
    parent.mkdir()
    child = parent / "child.txt"
    child.write_text("data")

    files = [
        FoundFile(path=parent, size=0, confidence="definite"),
        FoundFile(path=child, size=4, confidence="definite"),
    ]
    remover = FileRemover(tmp_db, method="permanent")
    removed, failed = remover.remove_files(files, app_name="TestApp")
    assert removed == 2
    assert failed == 0
    assert not parent.exists()
