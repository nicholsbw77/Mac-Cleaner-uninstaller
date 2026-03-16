import logging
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
from maccleaner.utils.privileges import (
    needs_privileges,
    needs_full_disk_access,
    run_privileged_batch,
)

log = logging.getLogger(__name__)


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

        # Split files into three buckets:
        #   1. FDA-protected (~/Library/Containers, ~/Library/Group Containers)
        #      — cannot be deleted without Full Disk Access entitlement
        #   2. Privileged (/Library, /var/db, /usr/local)
        #      — need one admin password prompt for the whole batch
        #   3. Normal (user-writable paths)
        fda_files: list[FoundFile] = []
        privileged_files: list[FoundFile] = []
        normal_files: list[FoundFile] = []

        for f in sorted_files:
            if needs_full_disk_access(f.path):
                log.debug("FDA-protected: %s", f.path)
                fda_files.append(f)
            elif needs_privileges(f.path):
                log.debug("Privileged: %s", f.path)
                privileged_files.append(f)
            else:
                log.debug("Normal: %s", f.path)
                normal_files.append(f)

        log.info(
            "Removal plan: %d normal, %d privileged, %d FDA-protected",
            len(normal_files), len(privileged_files), len(fda_files),
        )

        removed = 0
        failed = 0
        total = len(sorted_files)
        processed = 0

        # --- Pass 1: Normal files (no password needed) ---
        for found in normal_files:
            if progress_callback:
                pct = int((processed / total) * 100)
                progress_callback(pct, f"Removing {found.path.name}...")

            success = self._remove_normal(found.path)
            if success:
                removed += 1
                self.db.update_scan_file_status(scan_id, str(found.path), "completed")
            else:
                failed += 1
                self.db.update_scan_file_status(scan_id, str(found.path), "failed")
            processed += 1

        # --- Pass 2: Privileged files (ONE password prompt for all) ---
        if privileged_files:
            if progress_callback:
                pct = int((processed / total) * 100)
                progress_callback(pct, "Requesting admin privileges...")

            # Build rm commands for each path
            priv_commands = [
                f"rm -rf {shlex.quote(str(f.path))}" for f in privileged_files
            ]
            batch_ok = run_privileged_batch(priv_commands)

            for found in privileged_files:
                path_gone = not found.path.exists()
                if path_gone:
                    removed += 1
                    self.db.update_scan_file_status(scan_id, str(found.path), "completed")
                    log.info("Removed (privileged): %s", found.path)
                else:
                    failed += 1
                    self.db.update_scan_file_status(scan_id, str(found.path), "failed")
                    log.warning("Failed to remove (privileged): %s", found.path)
                processed += 1

                if progress_callback:
                    pct = int((processed / total) * 100)
                    progress_callback(pct, f"Removing {found.path.name}...")

        # --- Pass 3: FDA-protected files ---
        # Try to remove them normally first; if that fails, mark as
        # "fda_required" so the UI can tell the user what to do.
        for found in fda_files:
            if progress_callback:
                pct = int((processed / total) * 100)
                progress_callback(pct, f"Removing {found.path.name}...")

            success = self._remove_normal(found.path)
            if success:
                removed += 1
                self.db.update_scan_file_status(scan_id, str(found.path), "completed")
            else:
                failed += 1
                self.db.update_scan_file_status(scan_id, str(found.path), "fda_required")
            processed += 1

        final_status = "completed" if failed == 0 else "partial"
        self.db.update_scan_record(scan_id, removed, final_status)

        if progress_callback:
            progress_callback(100, "Done")

        return removed, failed

    def _remove_normal(self, path: Path) -> bool:
        """Remove a file/dir without elevated privileges."""
        if not path.exists() and not path.is_symlink():
            return True  # Already gone

        try:
            if self.method == "trash":
                send2trash(str(path))
            else:
                if path.is_symlink() or path.is_file():
                    path.unlink()
                else:
                    shutil.rmtree(path)
            log.info("Removed: %s", path)
            return True
        except PermissionError as e:
            log.warning("Permission denied removing %s: %s", path, e)
            return False
        except Exception as e:
            log.error("Failed to remove %s: %s", path, e)
            return False
