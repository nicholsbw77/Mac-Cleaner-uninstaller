from maccleaner.monitor.differ import diff_snapshots, FileChange


def test_new_files_detected():
    before = {"/a/b.txt": 1000.0}
    after = {"/a/b.txt": 1000.0, "/a/c.txt": 2000.0}
    changes = diff_snapshots(before, after)
    assert len(changes) == 1
    assert changes[0].path == "/a/c.txt"
    assert changes[0].change_type == "new"


def test_modified_files_detected():
    before = {"/a/b.txt": 1000.0}
    after = {"/a/b.txt": 2000.0}
    changes = diff_snapshots(before, after)
    assert len(changes) == 1
    assert changes[0].change_type == "modified"


def test_deleted_files_ignored():
    before = {"/a/b.txt": 1000.0, "/a/gone.txt": 500.0}
    after = {"/a/b.txt": 1000.0}
    changes = diff_snapshots(before, after)
    assert changes == []


def test_unchanged_files_ignored():
    before = {"/a/b.txt": 1000.0}
    after = {"/a/b.txt": 1000.0}
    changes = diff_snapshots(before, after)
    assert changes == []


def test_empty_before():
    before = {}
    after = {"/a/new.txt": 500.0, "/b/other.txt": 600.0}
    changes = diff_snapshots(before, after)
    assert len(changes) == 2
    assert all(c.change_type == "new" for c in changes)
