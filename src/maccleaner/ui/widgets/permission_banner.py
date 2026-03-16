import subprocess
from PySide6.QtWidgets import QWidget, QHBoxLayout, QLabel, QPushButton
from PySide6.QtCore import Qt


class PermissionBanner(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("PermissionBanner")
        self.setStyleSheet(
            "#PermissionBanner { background-color: #ff9f0a; border-bottom: 1px solid #e68900; }"
        )

        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 8, 16, 8)

        icon = QLabel("⚠")
        layout.addWidget(icon)

        msg = QLabel(
            "MacCleaner needs Full Disk Access for a complete scan. "
            "Some files may not be found without it."
        )
        msg.setWordWrap(True)
        layout.addWidget(msg, 1)

        open_btn = QPushButton("Open Privacy Settings")
        open_btn.clicked.connect(self._open_privacy_settings)
        layout.addWidget(open_btn)

        dismiss_btn = QPushButton("✕")
        dismiss_btn.setFixedWidth(32)
        dismiss_btn.setObjectName("SecondaryButton")
        dismiss_btn.clicked.connect(self.hide)
        layout.addWidget(dismiss_btn)

    def _open_privacy_settings(self):
        subprocess.run([
            "open",
            "x-apple.systempreferences:com.apple.preference.security?Privacy_AllFiles",
        ])
