CREATE TABLE IF NOT EXISTS monitored_installs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    app_name TEXT NOT NULL,
    started_at TEXT NOT NULL,
    completed_at TEXT
);

CREATE TABLE IF NOT EXISTS monitored_files (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    monitor_id INTEGER NOT NULL REFERENCES monitored_installs(id),
    file_path TEXT NOT NULL,
    change_type TEXT NOT NULL CHECK (change_type IN ('new', 'modified'))
);

CREATE TABLE IF NOT EXISTS scan_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    app_name TEXT NOT NULL,
    bundle_id TEXT,
    scanned_at TEXT NOT NULL,
    files_found INTEGER DEFAULT 0,
    files_removed INTEGER DEFAULT 0,
    removal_status TEXT DEFAULT 'pending' CHECK (removal_status IN ('pending', 'completed', 'partial', 'dismissed'))
);

CREATE TABLE IF NOT EXISTS scan_history_files (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    scan_id INTEGER NOT NULL REFERENCES scan_history(id),
    file_path TEXT NOT NULL,
    removal_status TEXT DEFAULT 'pending' CHECK (removal_status IN ('pending', 'completed', 'failed', 'fda_required'))
);

CREATE TABLE IF NOT EXISTS preferences (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
