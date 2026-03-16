from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QTreeWidget, QTreeWidgetItem
)

from maccleaner.db.models import ScanRecord, ScanFile


class RecoveryDialog(QDialog):
    def __init__(self, incomplete_scans: list[tuple[ScanRecord, list[ScanFile]]], parent=None):
        super().__init__(parent)
        self.setWindowTitle("Incomplete Removal Detected")
        self.setMinimumSize(500, 360)
        self._build_ui(incomplete_scans)

    def _build_ui(self, scans: list[tuple[ScanRecord, list[ScanFile]]]):
        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        title = QLabel("Incomplete Removal Detected")
        title.setObjectName("AppTitle")
        layout.addWidget(title)

        info = QLabel(
            "A previous uninstall was interrupted. Here is what was removed and what was not:"
        )
        info.setWordWrap(True)
        info.setObjectName("SubTitle")
        layout.addWidget(info)

        tree = QTreeWidget()
        tree.setHeaderLabels(["App", "File", "Status"])
        tree.setColumnWidth(0, 100)
        tree.setColumnWidth(1, 300)
        tree.setRootIsDecorated(False)

        for record, files in scans:
            for sf in files:
                item = QTreeWidgetItem()
                item.setText(0, record.app_name)
                item.setText(1, sf.file_path)
                item.setText(2, sf.removal_status.capitalize())
                tree.addTopLevelItem(item)

        layout.addWidget(tree, 1)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        ok_btn = QPushButton("Dismiss")
        ok_btn.clicked.connect(self.accept)
        btn_row.addWidget(ok_btn)
        layout.addLayout(btn_row)
