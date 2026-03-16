from pathlib import Path


def get_data_dir() -> Path:
    data_dir = Path.home() / "Library" / "Application Support" / "MacCleaner"
    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir


def get_db_path() -> Path:
    return get_data_dir() / "maccleaner.db"
