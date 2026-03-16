import pytest
from pathlib import Path
from maccleaner.db.database import Database


@pytest.fixture
def tmp_db(tmp_path) -> Database:
    db = Database(tmp_path / "test.db")
    db.connect()
    yield db
    db.close()
