from typing import Optional
from maccleaner.db.database import Database

DEFAULTS = {
    "removal_method": "trash",
    "excluded_scan_dirs": "[]",
    "first_launch": "true",
}


class PreferencesManager:
    def __init__(self, db: Database):
        self.db = db
        self._ensure_defaults()

    def _ensure_defaults(self):
        for key, value in DEFAULTS.items():
            if self.db.get_preference(key) is None:
                self.db.set_preference(key, value)

    def get(self, key: str, default: Optional[str] = None) -> Optional[str]:
        result = self.db.get_preference(key)
        if result is None:
            return default or DEFAULTS.get(key)
        return result

    def set(self, key: str, value: str) -> None:
        self.db.set_preference(key, value)
