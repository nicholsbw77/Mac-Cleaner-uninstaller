from dataclasses import dataclass, field
from typing import Optional


@dataclass
class MonitoredInstall:
    app_name: str
    started_at: str
    id: Optional[int] = None
    completed_at: Optional[str] = None


@dataclass
class MonitoredFile:
    monitor_id: int
    file_path: str
    change_type: str  # 'new' or 'modified'
    id: Optional[int] = None


@dataclass
class ScanRecord:
    app_name: str
    scanned_at: str
    id: Optional[int] = None
    bundle_id: Optional[str] = None
    files_found: int = 0
    files_removed: int = 0
    removal_status: str = "pending"


@dataclass
class ScanFile:
    scan_id: int
    file_path: str
    id: Optional[int] = None
    removal_status: str = "pending"


@dataclass
class Preference:
    key: str
    value: str
