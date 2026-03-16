import sqlite3
from pathlib import Path
from typing import Any, Optional

from maccleaner.db.models import (
    MonitoredInstall, MonitoredFile, ScanRecord, ScanFile, Preference
)


class Database:
    def __init__(self, db_path: Path):
        self.db_path = db_path
        self._conn: Optional[sqlite3.Connection] = None

    def connect(self) -> None:
        db_path = Path(self.db_path)
        db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(db_path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute("PRAGMA foreign_keys=ON")
        self._create_tables()

    def close(self) -> None:
        if self._conn:
            self._conn.close()
            self._conn = None

    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, *args):
        self.close()

    @property
    def conn(self) -> sqlite3.Connection:
        if not self._conn:
            raise RuntimeError("Database not connected. Call connect() first.")
        return self._conn

    def _create_tables(self) -> None:
        schema_path = Path(__file__).parent / "schema.sql"
        sql = schema_path.read_text()
        self.conn.executescript(sql)
        self.conn.commit()
        self._migrate()

    def _migrate(self) -> None:
        """Apply schema migrations for existing databases."""
        # Migration 1: Widen CHECK constraints on scan_history and scan_history_files
        # to allow 'dismissed' and 'fda_required' statuses.
        # SQLite doesn't support ALTER CHECK, so we recreate the tables.
        # Check if the constraint allows 'dismissed' by trying an insert+rollback
        needs_migrate = False
        try:
            self.conn.execute("SAVEPOINT migrate_check")
            self.conn.execute(
                "INSERT INTO scan_history (app_name, scanned_at, removal_status) "
                "VALUES ('__migrate_test__', '2000-01-01', 'dismissed')"
            )
            self.conn.execute("ROLLBACK TO migrate_check")
            self.conn.execute("RELEASE migrate_check")
        except Exception:
            self.conn.execute("ROLLBACK TO migrate_check")
            self.conn.execute("RELEASE migrate_check")
            needs_migrate = True

        if needs_migrate:
            # Old constraint blocks 'dismissed' — recreate tables
            # Temporarily disable FK checks for the migration
            self.conn.executescript("""
                PRAGMA foreign_keys=OFF;
                ALTER TABLE scan_history RENAME TO _scan_history_old;
                CREATE TABLE scan_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    app_name TEXT NOT NULL,
                    bundle_id TEXT,
                    scanned_at TEXT NOT NULL,
                    files_found INTEGER DEFAULT 0,
                    files_removed INTEGER DEFAULT 0,
                    removal_status TEXT DEFAULT 'pending'
                        CHECK (removal_status IN ('pending','completed','partial','dismissed'))
                );
                INSERT INTO scan_history SELECT * FROM _scan_history_old;
                DROP TABLE _scan_history_old;

                ALTER TABLE scan_history_files RENAME TO _scan_history_files_old;
                CREATE TABLE scan_history_files (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    scan_id INTEGER NOT NULL REFERENCES scan_history(id),
                    file_path TEXT NOT NULL,
                    removal_status TEXT DEFAULT 'pending'
                        CHECK (removal_status IN ('pending','completed','failed','fda_required'))
                );
                INSERT INTO scan_history_files SELECT * FROM _scan_history_files_old;
                DROP TABLE _scan_history_files_old;

                PRAGMA foreign_keys=ON;
            """)
            self.conn.commit()

    def execute(self, sql: str, params: tuple = ()) -> sqlite3.Cursor:
        return self.conn.execute(sql, params)

    def executemany(self, sql: str, params_list: list) -> sqlite3.Cursor:
        return self.conn.executemany(sql, params_list)

    def commit(self) -> None:
        self.conn.commit()

    # --- MonitoredInstall ---

    def insert_monitored_install(self, install: MonitoredInstall) -> int:
        cur = self.execute(
            "INSERT INTO monitored_installs (app_name, started_at, completed_at) VALUES (?, ?, ?)",
            (install.app_name, install.started_at, install.completed_at),
        )
        self.commit()
        return cur.lastrowid

    def complete_monitored_install(self, install_id: int, completed_at: str) -> None:
        self.execute(
            "UPDATE monitored_installs SET completed_at = ? WHERE id = ?",
            (completed_at, install_id),
        )
        self.commit()

    def get_monitored_installs(self) -> list[MonitoredInstall]:
        rows = self.execute(
            "SELECT * FROM monitored_installs ORDER BY started_at DESC"
        ).fetchall()
        return [MonitoredInstall(**dict(r)) for r in rows]

    # --- MonitoredFile ---

    def insert_monitored_files(self, files: list[MonitoredFile]) -> None:
        self.executemany(
            "INSERT INTO monitored_files (monitor_id, file_path, change_type) VALUES (?, ?, ?)",
            [(f.monitor_id, f.file_path, f.change_type) for f in files],
        )
        self.commit()

    def get_monitored_files(self, monitor_id: int) -> list[MonitoredFile]:
        rows = self.execute(
            "SELECT * FROM monitored_files WHERE monitor_id = ?", (monitor_id,)
        ).fetchall()
        return [MonitoredFile(**dict(r)) for r in rows]

    # --- ScanRecord ---

    def insert_scan_record(self, record: ScanRecord) -> int:
        cur = self.execute(
            "INSERT INTO scan_history (app_name, bundle_id, scanned_at, files_found, files_removed, removal_status) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (record.app_name, record.bundle_id, record.scanned_at,
             record.files_found, record.files_removed, record.removal_status),
        )
        self.commit()
        return cur.lastrowid

    def update_scan_record(self, scan_id: int, files_removed: int, status: str) -> None:
        self.execute(
            "UPDATE scan_history SET files_removed = ?, removal_status = ? WHERE id = ?",
            (files_removed, status, scan_id),
        )
        self.commit()

    def get_incomplete_scans(self) -> list[ScanRecord]:
        rows = self.execute(
            "SELECT * FROM scan_history WHERE removal_status = 'partial'"
        ).fetchall()
        return [ScanRecord(**dict(r)) for r in rows]

    # --- ScanFile ---

    def insert_scan_files(self, files: list[ScanFile]) -> None:
        self.executemany(
            "INSERT INTO scan_history_files (scan_id, file_path, removal_status) VALUES (?, ?, ?)",
            [(f.scan_id, f.file_path, f.removal_status) for f in files],
        )
        self.commit()

    def update_scan_file_status(self, scan_id: int, file_path: str, status: str) -> None:
        self.execute(
            "UPDATE scan_history_files SET removal_status = ? WHERE scan_id = ? AND file_path = ?",
            (status, scan_id, file_path),
        )
        self.commit()

    def get_scan_files(self, scan_id: int) -> list[ScanFile]:
        rows = self.execute(
            "SELECT * FROM scan_history_files WHERE scan_id = ?", (scan_id,)
        ).fetchall()
        return [ScanFile(**dict(r)) for r in rows]

    def mark_scan_resolved(self, scan_id: int) -> None:
        """Mark a partial scan as dismissed so it no longer appears in recovery."""
        self.execute(
            "UPDATE scan_history SET removal_status = 'dismissed' WHERE id = ?",
            (scan_id,),
        )
        self.commit()

    def delete_scan_record(self, scan_id: int) -> None:
        """Permanently remove a scan record and its associated files."""
        self.execute("DELETE FROM scan_history_files WHERE scan_id = ?", (scan_id,))
        self.execute("DELETE FROM scan_history WHERE id = ?", (scan_id,))
        self.commit()

    # --- Preferences ---

    def get_preference(self, key: str, default: Optional[str] = None) -> Optional[str]:
        row = self.execute(
            "SELECT value FROM preferences WHERE key = ?", (key,)
        ).fetchone()
        return row["value"] if row else default

    def set_preference(self, key: str, value: str) -> None:
        self.execute(
            "INSERT INTO preferences (key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, value),
        )
        self.commit()
