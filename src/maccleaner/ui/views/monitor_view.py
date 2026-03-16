from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QListWidget, QListWidgetItem, QLineEdit, QTreeWidget, QTreeWidgetItem,
    QSplitter, QMessageBox
)
from PySide6.QtCore import Qt, QThread, Signal

from maccleaner.monitor.monitor import InstallMonitor
from maccleaner.db.database import Database


class SnapshotWorker(QThread):
    """Runs take_snapshot in background to avoid blocking the UI."""
    finished = Signal()

    def __init__(self, monitor: InstallMonitor, app_name: str, parent=None):
        super().__init__(parent)
        self._monitor = monitor
        self._app_name = app_name

    def run(self):
        self._monitor.start(self._app_name)
        self.finished.emit()


class StopWorker(QThread):
    finished = Signal(int)  # monitor_id

    def __init__(self, monitor: InstallMonitor, parent=None):
        super().__init__(parent)
        self._monitor = monitor

    def run(self):
        monitor_id = self._monitor.stop()
        self.finished.emit(monitor_id)


class MonitorView(QWidget):
    def __init__(self, db: Database = None, parent=None):
        super().__init__(parent)
        self.db = db
        self._monitor = InstallMonitor(db) if db else None
        self._build_ui()
        if db:
            self._load_history()

    def _build_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        layout.addWidget(splitter)

        # Left: controls + history list
        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(16, 16, 16, 16)
        left_layout.setSpacing(10)

        header = QLabel("Install Monitor")
        header.setObjectName("AppTitle")
        left_layout.addWidget(header)

        desc = QLabel(
            "Click 'Start Monitoring' before installing an app, then 'Stop Monitoring' when done."
        )
        desc.setWordWrap(True)
        desc.setObjectName("SubTitle")
        left_layout.addWidget(desc)

        self.app_name_input = QLineEdit()
        self.app_name_input.setPlaceholderText("App name (e.g. Spotify)")
        left_layout.addWidget(self.app_name_input)

        btn_row = QHBoxLayout()
        self.start_btn = QPushButton("Start Monitoring")
        self.start_btn.clicked.connect(self._start_monitoring)
        btn_row.addWidget(self.start_btn)

        self.stop_btn = QPushButton("Stop Monitoring")
        self.stop_btn.setObjectName("DestructiveButton")
        self.stop_btn.setEnabled(False)
        self.stop_btn.clicked.connect(self._stop_monitoring)
        btn_row.addWidget(self.stop_btn)
        left_layout.addLayout(btn_row)

        self.status_label = QLabel("Not monitoring")
        self.status_label.setObjectName("SubTitle")
        left_layout.addWidget(self.status_label)

        history_header = QLabel("Previous Monitored Installs")
        history_header.setObjectName("SectionHeader")
        left_layout.addWidget(history_header)

        self.history_list = QListWidget()
        self.history_list.currentItemChanged.connect(self._on_history_selected)
        left_layout.addWidget(self.history_list, 1)

        splitter.addWidget(left)

        # Right: file detail
        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(16, 16, 16, 16)

        self.detail_label = QLabel("Select a monitored install to view its files")
        self.detail_label.setObjectName("SubTitle")
        right_layout.addWidget(self.detail_label)

        self.file_tree = QTreeWidget()
        self.file_tree.setHeaderLabels(["File Path", "Change Type"])
        self.file_tree.setColumnWidth(0, 480)
        right_layout.addWidget(self.file_tree, 1)

        splitter.addWidget(right)
        splitter.setSizes([360, 640])

    def _load_history(self):
        if not self.db:
            return
        self.history_list.clear()
        for install in self.db.get_monitored_installs():
            item = QListWidgetItem(
                f"{install.app_name} — {install.started_at[:10]}"
            )
            item.setData(Qt.ItemDataRole.UserRole, install)
            self.history_list.addItem(item)

    def _on_history_selected(self, current, previous):
        if not current or not self.db:
            return
        install = current.data(Qt.ItemDataRole.UserRole)
        self.file_tree.clear()
        self.detail_label.setText(
            f"{install.app_name} — monitored on {install.started_at[:10]}"
        )
        for mf in self.db.get_monitored_files(install.id):
            item = QTreeWidgetItem()
            item.setText(0, mf.file_path)
            item.setText(1, mf.change_type.capitalize())
            self.file_tree.addTopLevelItem(item)

    def _start_monitoring(self):
        if not self._monitor:
            return
        name = self.app_name_input.text().strip()
        if not name:
            QMessageBox.warning(self, "App Name Required", "Please enter the app name before monitoring.")
            return

        self.status_label.setText("Taking snapshot... please wait")
        self.start_btn.setEnabled(False)
        self.stop_btn.setEnabled(False)

        self._snapshot_worker = SnapshotWorker(self._monitor, name)
        self._snapshot_worker.finished.connect(self._on_snapshot_done)
        self._snapshot_worker.start()

    def _on_snapshot_done(self):
        self.status_label.setText(f"Monitoring '{self._monitor._app_name}'... Install your app now.")
        self.stop_btn.setEnabled(True)

    def _stop_monitoring(self):
        if not self._monitor:
            return
        self.status_label.setText("Comparing snapshots...")
        self.stop_btn.setEnabled(False)

        self._stop_worker = StopWorker(self._monitor)
        self._stop_worker.finished.connect(self._on_stop_done)
        self._stop_worker.start()

    def _on_stop_done(self, monitor_id: int):
        self.status_label.setText("Monitoring complete.")
        self.start_btn.setEnabled(True)
        self.app_name_input.clear()
        self._load_history()
