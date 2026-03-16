import pytest
from maccleaner.db.preferences import PreferencesManager


def test_defaults_set_on_init(tmp_db):
    prefs = PreferencesManager(tmp_db)
    assert prefs.get("removal_method") == "trash"
    assert prefs.get("first_launch") == "true"


def test_get_returns_set_value(tmp_db):
    prefs = PreferencesManager(tmp_db)
    prefs.set("removal_method", "permanent")
    assert prefs.get("removal_method") == "permanent"


def test_get_with_default_for_unknown_key(tmp_db):
    prefs = PreferencesManager(tmp_db)
    assert prefs.get("unknown_key", "fallback") == "fallback"


def test_set_overrides_default(tmp_db):
    prefs = PreferencesManager(tmp_db)
    assert prefs.get("removal_method") == "trash"
    prefs.set("removal_method", "permanent")
    assert prefs.get("removal_method") == "permanent"

    # Reset
    prefs.set("removal_method", "trash")
    assert prefs.get("removal_method") == "trash"


def test_persists_across_instances(tmp_db):
    prefs1 = PreferencesManager(tmp_db)
    prefs1.set("removal_method", "permanent")

    prefs2 = PreferencesManager(tmp_db)
    assert prefs2.get("removal_method") == "permanent"
