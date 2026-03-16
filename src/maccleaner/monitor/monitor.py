from datetime import datetime
from pathlib import Path
from typing import Optional

from maccleaner.db.database import Database
from maccleaner.db.models import MonitoredInstall, MonitoredFile
from maccleaner.monitor.snapshot import take_snapshot
from maccleaner.monitor.differ import diff_snapshots


MONITORED_DIRS = [
    Path("/Applications"),
    Path.home() / "Library",
    Path("/Library"),
    Path("/usr/local"),
]


class InstallMonitor:
    def __init__(self, db: Database):
        self.db = db
        self._before_snapshot: Optional[dict[str, float]] = None
        self._install_id: Optional[int] = None
        self._app_name: Optional[str] = None
        self.is_monitoring: bool = False

    def start(self, app_name: str) -> None:
        """Take a 'before' snapshot. Call before the user installs their app."""
        self._app_name = app_name
        self._before_snapshot = take_snapshot(MONITORED_DIRS)
        self.is_monitoring = True

        install = MonitoredInstall(
            app_name=app_name,
            started_at=datetime.now().isoformat(),
        )
        self._install_id = self.db.insert_monitored_install(install)

    def stop(self) -> int:
        """
        Take an 'after' snapshot, diff, and store results.
        Returns the monitor_id.
        """
        if not self.is_monitoring or self._before_snapshot is None:
            raise RuntimeError("Monitor was not started")

        after = take_snapshot(MONITORED_DIRS)
        changes = diff_snapshots(self._before_snapshot, after)

        files = [
            MonitoredFile(
                monitor_id=self._install_id,
                file_path=c.path,
                change_type=c.change_type,
            )
            for c in changes
        ]

        if files:
            self.db.insert_monitored_files(files)

        completed_at = datetime.now().isoformat()
        self.db.complete_monitored_install(self._install_id, completed_at)

        install_id = self._install_id
        self._reset()
        return install_id

    def _reset(self) -> None:
        self._before_snapshot = None
        self._install_id = None
        self._app_name = None
        self.is_monitoring = False
