from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLineEdit, QListWidget,
    QListWidgetItem, QLabel, QPushButton, QSplitter, QProgressBar,
)
from PySide6.QtCore import Qt, Signal, QSize
from PySide6.QtGui import QKeySequence, QShortcut

from maccleaner.scanner.app_info import AppInfo
from maccleaner.scanner.discovery import discover_apps
from maccleaner.scanner.results import ScanResult
from maccleaner.ui.widgets.scan_results_widget import ScanResultsWidget
from maccleaner.ui.workers import ScanWorker
from maccleaner.utils.fs import format_size
from maccleaner.utils.icons import extract_icon, get_generic_icon


class AppsView(QWidget):
    # Emitted when user wants to uninstall: (app_info, selected_files)
    uninstall_requested = Signal(object, list)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._apps: list[AppInfo] = []
        self._current_app: AppInfo | None = None
        self._scan_worker: ScanWorker | None = None
        self._build_ui()
        self._load_apps()

    def _build_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        layout.addWidget(splitter)

        # Left panel: search + app list
        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(12, 12, 12, 12)
        left_layout.setSpacing(8)

        # Search bar + refresh button row
        search_row = QHBoxLayout()
        search_row.setSpacing(6)
        self.search_bar = QLineEdit()
        self.search_bar.setPlaceholderText("Search applications...")
        self.search_bar.textChanged.connect(self._filter_apps)
        search_row.addWidget(self.search_bar, 1)

        self.refresh_button = QPushButton("↺")
        self.refresh_button.setObjectName("SecondaryButton")
        self.refresh_button.setToolTip("Refresh app list (⌘R)")
        self.refresh_button.setFixedWidth(32)
        self.refresh_button.clicked.connect(self.refresh_apps)
        search_row.addWidget(self.refresh_button)
        left_layout.addLayout(search_row)

        self.app_list = QListWidget()
        self.app_list.setObjectName("AppList")
        self.app_list.setIconSize(QSize(32, 32))
        self.app_list.currentItemChanged.connect(self._on_app_selected)
        left_layout.addWidget(self.app_list)

        self.app_count_label = QLabel()
        self.app_count_label.setObjectName("SubTitle")
        left_layout.addWidget(self.app_count_label)

        splitter.addWidget(left)

        # Right panel: detail + scan results
        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(20, 20, 20, 20)
        right_layout.setSpacing(12)

        # App detail header
        header = QHBoxLayout()
        self.icon_label = QLabel()
        self.icon_label.setFixedSize(64, 64)
        header.addWidget(self.icon_label)

        title_col = QVBoxLayout()
        self.app_title = QLabel("Select an app")
        self.app_title.setObjectName("AppTitle")
        self.app_version = QLabel("")
        self.app_version.setObjectName("SubTitle")
        self.app_path_label = QLabel("")
        self.app_path_label.setObjectName("SubTitle")
        self.app_path_label.setWordWrap(True)
        title_col.addWidget(self.app_title)
        title_col.addWidget(self.app_version)
        title_col.addWidget(self.app_path_label)
        header.addLayout(title_col, 1)
        right_layout.addLayout(header)

        # Scan button + progress
        scan_row = QHBoxLayout()
        self.scan_button = QPushButton("Scan for Files")
        self.scan_button.setEnabled(False)
        self.scan_button.clicked.connect(self._start_scan)
        scan_row.addWidget(self.scan_button)
        self.cancel_button = QPushButton("Cancel")
        self.cancel_button.setObjectName("SecondaryButton")
        self.cancel_button.setVisible(False)
        self.cancel_button.clicked.connect(self._cancel_scan)
        scan_row.addWidget(self.cancel_button)
        scan_row.addStretch()
        right_layout.addLayout(scan_row)

        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.progress_bar.setTextVisible(True)
        right_layout.addWidget(self.progress_bar)

        self.progress_label = QLabel("")
        self.progress_label.setObjectName("SubTitle")
        self.progress_label.setVisible(False)
        right_layout.addWidget(self.progress_label)

        # Scan results
        self.results_widget = ScanResultsWidget()
        self.results_widget.setVisible(False)
        right_layout.addWidget(self.results_widget, 1)

        # Bottom bar: size + uninstall
        bottom_bar = QHBoxLayout()
        self.size_label = QLabel("")
        self.size_label.setObjectName("SubTitle")
        bottom_bar.addWidget(self.size_label)
        bottom_bar.addStretch()
        self.uninstall_button = QPushButton("Uninstall")
        self.uninstall_button.setObjectName("DestructiveButton")
        self.uninstall_button.setVisible(False)
        self.uninstall_button.clicked.connect(self._on_uninstall_clicked)
        bottom_bar.addWidget(self.uninstall_button)
        right_layout.addLayout(bottom_bar)

        splitter.addWidget(right)
        splitter.setSizes([280, 720])

    def refresh_apps(self):
        """Reload the application list from disk and reset the detail panel."""
        self._current_app = None
        self._reset_detail()
        self.app_title.setText("Select an app")
        self.app_version.setText("")
        self.app_path_label.setText("")
        self.icon_label.clear()
        self.scan_button.setEnabled(False)
        self._load_apps()

    def _load_apps(self):
        self.app_list.clear()
        self._apps = discover_apps()
        for app in self._apps:
            item = QListWidgetItem(app.name)
            pixmap = extract_icon(app.path) or get_generic_icon()
            if pixmap:
                item.setIcon(pixmap.scaled(32, 32, Qt.AspectRatioMode.KeepAspectRatio,
                                           Qt.TransformationMode.SmoothTransformation))
            item.setData(Qt.ItemDataRole.UserRole, app)
            item.setToolTip(app.bundle_id)
            self.app_list.addItem(item)
        self.app_count_label.setText(f"{len(self._apps)} applications")

    def _filter_apps(self, text: str):
        text = text.lower()
        for i in range(self.app_list.count()):
            item = self.app_list.item(i)
            item.setHidden(text not in item.text().lower())

    def _on_app_selected(self, current, previous):
        if not current:
            return
        app: AppInfo = current.data(Qt.ItemDataRole.UserRole)
        self._current_app = app
        self._reset_detail()

        self.app_title.setText(app.name)
        self.app_version.setText(f"Version {app.version}" if app.version else "")
        self.app_path_label.setText(str(app.path))

        pixmap = extract_icon(app.path) or get_generic_icon()
        if pixmap:
            self.icon_label.setPixmap(
                pixmap.scaled(64, 64, Qt.AspectRatioMode.KeepAspectRatio,
                              Qt.TransformationMode.SmoothTransformation)
            )
        self.scan_button.setEnabled(True)

    def _reset_detail(self):
        self.results_widget.clear()
        self.results_widget.setVisible(False)
        self.uninstall_button.setVisible(False)
        self.size_label.setText("")
        self.progress_bar.setVisible(False)
        self.progress_label.setVisible(False)
        self.cancel_button.setVisible(False)

    def _start_scan(self):
        if not self._current_app:
            return
        self._reset_detail()
        self.scan_button.setEnabled(False)
        self.cancel_button.setVisible(True)
        self.progress_bar.setValue(0)
        self.progress_bar.setVisible(True)
        self.progress_label.setVisible(True)

        self._scan_worker = ScanWorker(self._current_app)
        self._scan_worker.progress.connect(self._on_progress)
        self._scan_worker.finished.connect(self._on_scan_finished)
        self._scan_worker.start()

    def _cancel_scan(self):
        if self._scan_worker:
            self._scan_worker.cancel()
        self._reset_detail()
        self.scan_button.setEnabled(True)

    def _on_progress(self, pct: int, msg: str):
        self.progress_bar.setValue(pct)
        self.progress_label.setText(msg)

    def _on_scan_finished(self, result):
        self.cancel_button.setVisible(False)
        self.progress_bar.setVisible(False)
        self.progress_label.setVisible(False)
        self.scan_button.setEnabled(True)

        if result is None:
            return  # cancelled

        total = len(result.all_files)
        if total == 0:
            self.size_label.setText("No remnants found.")
            return

        self.results_widget.load_result(result)
        self.results_widget.setVisible(True)
        self.results_widget.itemChanged.connect(self._update_uninstall_button)
        self._update_uninstall_button()

    def _update_uninstall_button(self):
        selected = self.results_widget.get_selected_files()
        total_size = self.results_widget.total_selected_size()
        count = len(selected)
        if count > 0:
            self.size_label.setText(
                f"{count} item{'s' if count != 1 else ''} selected — {format_size(total_size)} to free"
            )
            self.uninstall_button.setVisible(True)
        else:
            self.size_label.setText("No items selected")
            self.uninstall_button.setVisible(False)

    def _on_uninstall_clicked(self):
        if not self._current_app:
            return
        selected = self.results_widget.get_selected_files()
        self.uninstall_requested.emit(self._current_app, selected)
