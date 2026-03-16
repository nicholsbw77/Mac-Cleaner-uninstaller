import os
import shlex
import shutil
from datetime import datetime
from pathlib import Path
from typing import Callable, Optional

from send2trash import send2trash

from maccleaner.db.database import Database
from maccleaner.db.models import ScanRecord, ScanFile
from maccleaner.scanner.results import FoundFile
from maccleaner.utils.privileges import needs_privileges, run_with_privileges


ProgressCallback = Callable[[int, str], None]


def _sort_children_first(files: list[FoundFile]) -> list[FoundFile]:
    """Sort so that deepest paths come first (children before parents)."""
    return sorted(files, key=lambda f: len(f.path.parts), reverse=True)


class FileRemover:
    def __init__(self, db: Database, method: str = "trash"):
        self.db = db
        self.method = method  # "trash" or "permanent"

    def remove_files(
        self,
        files: list[FoundFile],
        app_name: str,
        bundle_id: Optional[str] = None,
        progress_callback: Optional[ProgressCallback] = None,
    ) -> tuple[int, int]:
        """
        Remove files. Returns (removed_count, failed_count).
        Logs each operation to the database for crash recovery.
        """
        sorted_files = _sort_children_first(files)

        # Create scan record
        record = ScanRecord(
            app_name=app_name,
            bundle_id=bundle_id,
            scanned_at=datetime.now().isoformat(),
            files_found=len(files),
            removal_status="partial",
        )
        scan_id = self.db.insert_scan_record(record)

        # Log all files as pending before starting
        scan_files = [ScanFile(scan_id=scan_id, file_path=str(f.path)) for f in sorted_files]
        self.db.insert_scan_files(scan_files)

        removed = 0
        failed = 0
        total = len(sorted_files)

        for i, found in enumerate(sorted_files):
            if progress_callback:
                pct = int((i / total) * 100)
                progress_callback(pct, f"Removing {found.path.name}...")

            success = self._remove_one(found.path)
            if success:
                removed += 1
                self.db.update_scan_file_status(scan_id, str(found.path), "completed")
            else:
                failed += 1
                self.db.update_scan_file_status(scan_id, str(found.path), "failed")

        final_status = "completed" if failed == 0 else "partial"
        self.db.update_scan_record(scan_id, removed, final_status)

        if progress_callback:
            progress_callback(100, "Done")

        return removed, failed

    def _remove_one(self, path: Path) -> bool:
        if not path.exists() and not path.is_symlink():
            return True  # Already gone

        if needs_privileges(path):
            return self._remove_privileged(path)

        try:
            if self.method == "trash":
                send2trash(str(path))
            else:
                if path.is_symlink() or path.is_file():
                    path.unlink()
                else:
                    shutil.rmtree(path)
            return True
        except PermissionError:
            # Fall back to privileged removal for permission-denied paths
            # (e.g. ~/Library/Containers without Full Disk Access)
            return self._remove_privileged(path)
        except Exception:
            return False

    def _remove_privileged(self, path: Path) -> bool:
        if self.method == "trash":
            # Can't send privileged files to trash via osascript easily; use rm
            cmd = f"rm -rf {shlex.quote(str(path))}"
        else:
            cmd = f"rm -rf {shlex.quote(str(path))}"
        return run_with_privileges(cmd)


