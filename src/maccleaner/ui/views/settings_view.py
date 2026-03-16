from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QComboBox,
    QGroupBox, QListWidget, QPushButton, QFileDialog, QFrame
)
from PySide6.QtCore import Qt
import json

from maccleaner import __version__


class SettingsView(QWidget):
    def __init__(self, db=None, parent=None):
        super().__init__(parent)
        self.db = db
        self._build_ui()
        if db:
            self._load_preferences()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 32, 32, 32)
        layout.setSpacing(24)
        layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        title = QLabel("Settings")
        title.setObjectName("AppTitle")
        layout.addWidget(title)

        # Removal method
        removal_group = QGroupBox("Default Removal Method")
        removal_layout = QVBoxLayout(removal_group)
        self.method_combo = QComboBox()
        self.method_combo.addItem("Move to Trash (recommended)", "trash")
        self.method_combo.addItem("Delete Permanently", "permanent")
        self.method_combo.currentIndexChanged.connect(self._save_removal_method)
        removal_layout.addWidget(self.method_combo)
        removal_desc = QLabel(
            "Trash allows you to recover files if something goes wrong. "
            "Permanent delete frees space immediately."
        )
        removal_desc.setWordWrap(True)
        removal_desc.setObjectName("SubTitle")
        removal_layout.addWidget(removal_desc)
        layout.addWidget(removal_group)

        # Excluded directories
        exclude_group = QGroupBox("Excluded Scan Directories")
        exclude_layout = QVBoxLayout(exclude_group)
        self.exclude_list = QListWidget()
        self.exclude_list.setMaximumHeight(150)
        exclude_layout.addWidget(self.exclude_list)

        btn_row = QHBoxLayout()
        add_btn = QPushButton("Add Directory")
        add_btn.setObjectName("SecondaryButton")
        add_btn.clicked.connect(self._add_exclude_dir)
        remove_btn = QPushButton("Remove Selected")
        remove_btn.setObjectName("SecondaryButton")
        remove_btn.clicked.connect(self._remove_exclude_dir)
        btn_row.addWidget(add_btn)
        btn_row.addWidget(remove_btn)
        btn_row.addStretch()
        exclude_layout.addLayout(btn_row)
        layout.addWidget(exclude_group)

        # About
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        layout.addWidget(sep)

        about_layout = QHBoxLayout()
        about_layout.addWidget(QLabel("MacCleaner"))
        version_label = QLabel(f"Version {__version__}")
        version_label.setObjectName("SubTitle")
        about_layout.addWidget(version_label)
        about_layout.addStretch()
        layout.addLayout(about_layout)

        layout.addStretch()

    def _load_preferences(self):
        method = self.db.get_preference("removal_method", "trash")
        idx = self.method_combo.findData(method)
        if idx >= 0:
            self.method_combo.blockSignals(True)
            self.method_combo.setCurrentIndex(idx)
            self.method_combo.blockSignals(False)

        excluded_json = self.db.get_preference("excluded_scan_dirs", "[]")
        try:
            excluded = json.loads(excluded_json)
        except (json.JSONDecodeError, TypeError):
            excluded = []
        self.exclude_list.clear()
        for path in excluded:
            self.exclude_list.addItem(path)

    def _save_removal_method(self):
        if self.db:
            method = self.method_combo.currentData()
            self.db.set_preference("removal_method", method)

    def _add_exclude_dir(self):
        path = QFileDialog.getExistingDirectory(self, "Select Directory to Exclude")
        if path:
            self.exclude_list.addItem(path)
            self._save_excluded_dirs()

    def _remove_exclude_dir(self):
        for item in self.exclude_list.selectedItems():
            self.exclude_list.takeItem(self.exclude_list.row(item))
        self._save_excluded_dirs()

    def _save_excluded_dirs(self):
        if not self.db:
            return
        paths = [self.exclude_list.item(i).text() for i in range(self.exclude_list.count())]
        self.db.set_preference("excluded_scan_dirs", json.dumps(paths))
