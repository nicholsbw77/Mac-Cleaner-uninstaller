import logging
import shlex
from pathlib import Path

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTreeWidget, QTreeWidgetItem, QHeaderView
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QBrush

from maccleaner.db.models import ScanRecord, ScanFile
from maccleaner.utils.privileges import needs_privileges, needs_full_disk_access, run_privileged_batch

log = logging.getLogger(__name__)


# Status colours
_STATUS_COLORS = {
    "completed": QColor("#34c759"),   # green
    "failed":    QColor("#ff3b30"),   # red
    "pending":   QColor("#ff9500"),   # amber
}


class RecoveryDialog(QDialog):
    def __init__(
        self,
        incomplete_scans: list[tuple[ScanRecord, list[ScanFile]]],
        db=None,
        parent=None,
    ):
        super().__init__(parent)
        self.db = db
        self._scans = incomplete_scans  # [(ScanRecord, [ScanFile]), ...]
        self.setWindowTitle("Incomplete Removal Detected")
        self.setMinimumSize(640, 420)
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        title = QLabel("Incomplete Removal Detected")
        title.setObjectName("AppTitle")
        layout.addWidget(title)

        info = QLabel(
            "A previous uninstall was interrupted. "
            "Failed items are highlighted — use <b>Retry Failed</b> to attempt them again, "
            "or <b>Clear All</b> to dismiss this history."
        )
        info.setWordWrap(True)
        info.setObjectName("SubTitle")
        layout.addWidget(info)

        # Tree: one top-level item per app, children = files
        self._tree = QTreeWidget()
        self._tree.setHeaderLabels(["App / File", "Status"])
        self._tree.header().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self._tree.header().setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)
        self._tree.header().resizeSection(1, 100)
        self._tree.setRootIsDecorated(True)
        self._populate_tree()
        layout.addWidget(self._tree, 1)

        # Button row
        btn_row = QHBoxLayout()
        self._retry_btn = QPushButton("Retry Failed")
        self._retry_btn.setToolTip("Attempt to remove all items that previously failed")
        self._retry_btn.clicked.connect(self._retry_failed)
        btn_row.addWidget(self._retry_btn)

        btn_row.addStretch()

        clear_btn = QPushButton("Clear All")
        clear_btn.setObjectName("SecondaryButton")
        clear_btn.setToolTip("Dismiss this history without retrying")
        clear_btn.clicked.connect(self._clear_all)
        btn_row.addWidget(clear_btn)

        ok_btn = QPushButton("Dismiss")
        ok_btn.clicked.connect(self.accept)
        btn_row.addWidget(ok_btn)

        layout.addLayout(btn_row)
        self._update_retry_button()

    def _populate_tree(self):
        self._tree.clear()
        for record, files in self._scans:
            # Deduplicate files by path within a single scan record
            seen_paths = set()
            unique_files = []
            for sf in files:
                if sf.file_path not in seen_paths:
                    seen_paths.add(sf.file_path)
                    unique_files.append(sf)

            # Count failed items for the app-level summary
            failed_count = sum(1 for sf in unique_files if sf.removal_status == "failed")
            done_count = sum(1 for sf in unique_files if sf.removal_status == "completed")
            summary = f"{done_count} completed, {failed_count} failed"

            app_item = QTreeWidgetItem()
            app_item.setText(0, record.app_name)
            app_item.setText(1, summary)
            app_item.setData(0, Qt.ItemDataRole.UserRole, record)
            if failed_count > 0:
                app_item.setForeground(1, QBrush(_STATUS_COLORS["failed"]))
            else:
                app_item.setForeground(1, QBrush(_STATUS_COLORS["completed"]))
            font = app_item.font(0)
            font.setBold(True)
            app_item.setFont(0, font)
            self._tree.addTopLevelItem(app_item)

            for sf in unique_files:
                child = QTreeWidgetItem()
                child.setText(0, sf.file_path)
                child.setText(1, sf.removal_status.capitalize())
                color = _STATUS_COLORS.get(sf.removal_status, QColor("#ffffff"))
                child.setForeground(1, QBrush(color))
                app_item.addChild(child)

            app_item.setExpanded(True)

    def _update_retry_button(self):
        has_failed = any(
            sf.removal_status == "failed"
            for _, files in self._scans
            for sf in files
        )
        self._retry_btn.setEnabled(has_failed)

    def _retry_failed(self):
        """Retry all failed file removals without creating new scan records.

        Batches privileged files into a single admin prompt, skips FDA-protected
        files (they can't be removed without Full Disk Access entitlement).
        """
        if not self.db:
            return

        # Collect all failed files across all scans, grouped by type
        normal_items: list[tuple[ScanRecord, ScanFile, Path]] = []
        priv_items: list[tuple[ScanRecord, ScanFile, Path]] = []

        for record, files in self._scans:
            for sf in files:
                if sf.removal_status != "failed":
                    continue
                p = Path(sf.file_path)
                if not p.exists():
                    # Already gone — mark as completed
                    self.db.update_scan_file_status(record.id, sf.file_path, "completed")
                    continue
                if needs_full_disk_access(p):
                    # Can't retry these — leave as failed
                    log.info("Skipping FDA-protected path: %s", p)
                    continue
                if needs_privileges(p):
                    priv_items.append((record, sf, p))
                else:
                    normal_items.append((record, sf, p))

        # Retry normal files
        for record, sf, p in normal_items:
            try:
                import shutil
                if p.is_symlink() or p.is_file():
                    p.unlink()
                else:
                    shutil.rmtree(p)
                self.db.update_scan_file_status(record.id, sf.file_path, "completed")
                log.info("Retry removed: %s", p)
            except Exception as e:
                log.warning("Retry failed for %s: %s", p, e)

        # Retry privileged files in ONE batch
        if priv_items:
            commands = [f"rm -rf {shlex.quote(str(p))}" for _, _, p in priv_items]
            batch_ok = run_privileged_batch(commands)
            for record, sf, p in priv_items:
                if batch_ok and not p.exists():
                    self.db.update_scan_file_status(record.id, sf.file_path, "completed")
                    log.info("Retry (privileged) removed: %s", p)
                else:
                    log.warning("Retry (privileged) failed for: %s", p)

        # Mark scans as resolved if all files are now completed
        for record, _ in self._scans:
            remaining = self.db.get_scan_files(record.id)
            all_done = all(f.removal_status in ("completed",) for f in remaining)
            if all_done and record.id is not None:
                self.db.mark_scan_resolved(record.id)

        # Reload
        self._scans = self._reload_scans()
        self._populate_tree()
        self._update_retry_button()

    def _clear_all(self):
        if self.db:
            for record, _ in self._scans:
                if record.id is not None:
                    self.db.mark_scan_resolved(record.id)
        self.accept()

    def _reload_scans(self) -> list[tuple[ScanRecord, list[ScanFile]]]:
        if not self.db:
            return []
        records = self.db.get_incomplete_scans()
        return [(r, self.db.get_scan_files(r.id)) for r in records]
