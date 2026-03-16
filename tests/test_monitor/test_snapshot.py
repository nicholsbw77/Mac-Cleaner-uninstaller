from pathlib import Path
from maccleaner.monitor.snapshot import take_snapshot


def test_snapshot_captures_files(tmp_path):
    (tmp_path / "a.txt").write_text("hello")
    (tmp_path / "b.txt").write_text("world")

    snap = take_snapshot([tmp_path])
    assert str(tmp_path / "a.txt") in snap
    assert str(tmp_path / "b.txt") in snap


def test_snapshot_captures_subdirs(tmp_path):
    sub = tmp_path / "subdir"
    sub.mkdir()
    (sub / "nested.txt").write_text("data")

    snap = take_snapshot([tmp_path])
    assert str(sub / "nested.txt") in snap
    assert str(sub) in snap


def test_snapshot_skips_nonexistent():
    snap = take_snapshot([Path("/nonexistent/path/12345")])
    assert snap == {}


def test_snapshot_multiple_dirs(tmp_path):
    dir1 = tmp_path / "dir1"
    dir2 = tmp_path / "dir2"
    dir1.mkdir()
    dir2.mkdir()
    (dir1 / "f1.txt").write_text("a")
    (dir2 / "f2.txt").write_text("b")

    snap = take_snapshot([dir1, dir2])
    assert str(dir1 / "f1.txt") in snap
    assert str(dir2 / "f2.txt") in snap
