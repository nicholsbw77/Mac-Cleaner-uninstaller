from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTreeWidget, QTreeWidgetItem, QRadioButton, QButtonGroup, QFrame
)
from PySide6.QtCore import Qt

from maccleaner.scanner.app_info import AppInfo
from maccleaner.scanner.results import FoundFile
from maccleaner.utils.fs import format_size


class ConfirmRemovalDialog(QDialog):
    def __init__(self, app_info: AppInfo, files: list[FoundFile],
                 default_method: str = "trash", parent=None):
        super().__init__(parent)
        self.app_info = app_info
        self.files = files
        self.selected_method = default_method

        self.setWindowTitle("Confirm Uninstall")
        self.setMinimumSize(560, 440)
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(16)

        # Title
        title = QLabel(f"Remove {self.app_info.name}?")
        title.setObjectName("AppTitle")
        layout.addWidget(title)

        # File list
        total = sum(f.size for f in self.files)
        summary = QLabel(
            f"{len(self.files)} item{'s' if len(self.files) != 1 else ''} will be removed — "
            f"{format_size(total)} freed"
        )
        summary.setObjectName("SubTitle")
        layout.addWidget(summary)

        tree = QTreeWidget()
        tree.setHeaderLabels(["Path", "Size", "Type"])
        tree.setColumnWidth(0, 360)
        tree.setColumnWidth(1, 70)
        tree.setRootIsDecorated(False)
        for found in self.files:
            item = QTreeWidgetItem()
            item.setText(0, str(found.path))
            item.setText(1, format_size(found.size))
            item.setText(2, found.confidence.capitalize())
            tree.addTopLevelItem(item)
        layout.addWidget(tree, 1)

        # Removal method
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        layout.addWidget(sep)

        method_label = QLabel("Removal method:")
        layout.addWidget(method_label)

        method_row = QHBoxLayout()
        self.trash_radio = QRadioButton("Move to Trash (recommended)")
        self.delete_radio = QRadioButton("Delete permanently")
        self.trash_radio.setChecked(self.selected_method == "trash")
        self.delete_radio.setChecked(self.selected_method == "permanent")
        self.trash_radio.toggled.connect(
            lambda checked: setattr(self, "selected_method", "trash" if checked else "permanent")
        )
        method_row.addWidget(self.trash_radio)
        method_row.addWidget(self.delete_radio)
        method_row.addStretch()
        layout.addLayout(method_row)

        # Buttons
        btn_row = QHBoxLayout()
        btn_row.addStretch()
        cancel_btn = QPushButton("Cancel")
        cancel_btn.setObjectName("SecondaryButton")
        cancel_btn.clicked.connect(self.reject)
        btn_row.addWidget(cancel_btn)

        confirm_btn = QPushButton("Uninstall")
        confirm_btn.setObjectName("DestructiveButton")
        confirm_btn.clicked.connect(self.accept)
        btn_row.addWidget(confirm_btn)
        layout.addLayout(btn_row)
