from pathlib import Path
from maccleaner.scanner.rules import expand_rule


def test_exact_rule_match(tmp_path):
    target = tmp_path / "com.test.app"
    target.mkdir()
    results = expand_rule(tmp_path, "exact", "{bundle_id}", "com.test.app", "TestApp", "test")
    assert target in results


def test_exact_rule_no_match(tmp_path):
    results = expand_rule(tmp_path, "exact", "{bundle_id}", "com.test.app", "TestApp", "test")
    assert results == []


def test_glob_rule_match(tmp_path):
    plist = tmp_path / "com.test.app.plist"
    plist.write_text("fake")
    results = expand_rule(tmp_path, "glob", "{bundle_id}*.plist", "com.test.app", "TestApp", "test")
    assert plist in results


def test_nonexistent_base_dir():
    results = expand_rule(Path("/nonexistent/path"), "exact", "{bundle_id}", "com.test.app", "TestApp", "test")
    assert results == []


def test_developer_substitution(tmp_path):
    target = tmp_path / "acme"
    target.mkdir()
    results = expand_rule(tmp_path, "exact", "{developer}", "com.acme.app", "AcmeApp", "acme")
    assert target in results
