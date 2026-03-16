from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QStackedWidget,
    QStatusBar, QMessageBox, QMenuBar
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QKeySequence

from maccleaner.ui.sidebar import Sidebar
from maccleaner.ui.views.apps_view import AppsView
from maccleaner.ui.views.monitor_view import MonitorView
from maccleaner.ui.views.settings_view import SettingsView
from maccleaner.ui.widgets.confirm_dialog import ConfirmRemovalDialog
from maccleaner.ui.widgets.recovery_dialog import RecoveryDialog
from maccleaner.ui.widgets.permission_banner import PermissionBanner
from maccleaner.scanner.remover import FileRemover
from maccleaner.scanner.discovery import is_app_running
from maccleaner.utils.permissions import check_full_disk_access
from maccleaner import __version__


class MainWindow(QMainWindow):
    def __init__(self, db=None):
        super().__init__()
        self.db = db
        self.setWindowTitle("MacCleaner")
        self.setMinimumSize(900, 600)
        self.resize(1100, 700)

        # Menu bar
        self._build_menu()

        # Root widget holds banner + content
        root = QWidget()
        self.setCentralWidget(root)
        root_layout = QVBoxLayout(root)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # Permission banner (shown if no Full Disk Access)
        self.perm_banner = PermissionBanner()
        root_layout.addWidget(self.perm_banner)
        self.perm_banner.setVisible(False)

        # Main content: sidebar + stack
        content = QWidget()
        content_layout = QHBoxLayout(content)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(0)

        self.sidebar = Sidebar()
        content_layout.addWidget(self.sidebar)

        self.stack = QStackedWidget()
        self.stack.setObjectName("ContentArea")
        self.apps_view = AppsView()
        self.monitor_view = MonitorView(db=db)
        self.settings_view = SettingsView(db=db)
        self.stack.addWidget(self.apps_view)
        self.stack.addWidget(self.monitor_view)
        self.stack.addWidget(self.settings_view)
        content_layout.addWidget(self.stack, 1)

        root_layout.addWidget(content, 1)

        # Status bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Ready")

        # Connect sidebar
        self.sidebar.currentRowChanged.connect(self.stack.setCurrentIndex)

        # Connect uninstall signal
        self.apps_view.uninstall_requested.connect(self._on_uninstall_requested)

        # Check for incomplete previous removals
        if self.db:
            self._check_recovery()

        # Check Full Disk Access
        if not check_full_disk_access():
            self.perm_banner.setVisible(True)

    def _build_menu(self):
        menu_bar = self.menuBar()

        # File menu
        file_menu = menu_bar.addMenu("File")
        refresh_action = QAction("Refresh App List", self)
        refresh_action.setShortcut(QKeySequence("Ctrl+R"))
        refresh_action.triggered.connect(lambda: self.apps_view.refresh_apps())
        file_menu.addAction(refresh_action)
        file_menu.addSeparator()
        quit_action = QAction("Quit MacCleaner", self)
        quit_action.setShortcut(QKeySequence("Ctrl+Q"))
        quit_action.triggered.connect(self.close)
        file_menu.addAction(quit_action)

        # Edit menu (for search focus)
        edit_menu = menu_bar.addMenu("Edit")
        search_action = QAction("Search", self)
        search_action.setShortcut(QKeySequence("Ctrl+F"))
        search_action.triggered.connect(self._focus_search)
        edit_menu.addAction(search_action)

        # Help menu
        help_menu = menu_bar.addMenu("Help")
        about_action = QAction("About MacCleaner", self)
        about_action.triggered.connect(self._show_about)
        help_menu.addAction(about_action)

    def _focus_search(self):
        self.sidebar.setCurrentRow(0)
        self.stack.setCurrentIndex(0)
        self.apps_view.search_bar.setFocus()
        self.apps_view.search_bar.selectAll()

    def _show_about(self):
        QMessageBox.about(
            self,
            "About MacCleaner",
            f"<b>MacCleaner</b> v{__version__}<br><br>"
            "A thorough macOS app uninstaller.<br><br>"
            "Built with Python, PySide6, and PyObjC.",
        )

    def _check_recovery(self):
        incomplete = self.db.get_incomplete_scans()
        if not incomplete:
            return
        scan_data = []
        for record in incomplete:
            files = self.db.get_scan_files(record.id)
            scan_data.append((record, files))
        dialog = RecoveryDialog(scan_data, db=self.db, parent=self)
        dialog.exec()

    def _on_uninstall_requested(self, app_info, selected_files):
        if not selected_files:
            return

        if is_app_running(app_info.bundle_id):
            QMessageBox.warning(
                self,
                "App is Running",
                f"{app_info.name} is currently running.\nPlease quit it before uninstalling.",
            )
            return

        method = "trash"
        if self.db:
            method = self.db.get_preference("removal_method", "trash")

        dialog = ConfirmRemovalDialog(app_info, selected_files, default_method=method, parent=self)
        if dialog.exec() != ConfirmRemovalDialog.DialogCode.Accepted:
            return

        method = dialog.selected_method
        remover = FileRemover(self.db, method=method)

        self.status_bar.showMessage(f"Removing {app_info.name}...")
        removed, failed = remover.remove_files(
            selected_files,
            app_name=app_info.name,
            bundle_id=app_info.bundle_id,
        )

        if failed == 0:
            self.status_bar.showMessage(f"Removed {removed} items from {app_info.name}.")
        else:
            self.status_bar.showMessage(
                f"Removed {removed} items. {failed} failed."
            )
            # Check if any failures are due to Full Disk Access
            fda_hint = self._has_fda_failures()
            if fda_hint:
                QMessageBox.information(
                    self,
                    "Some Files Could Not Be Removed",
                    f"Removed {removed} items successfully.\n\n"
                    f"{failed} item(s) in ~/Library/Containers or "
                    f"~/Library/Group Containers could not be removed.\n\n"
                    f"To remove these, grant MacCleaner Full Disk Access:\n"
                    f"System Settings → Privacy & Security → Full Disk Access",
                )

        # Refresh the app list so removed apps no longer appear
        self.apps_view.refresh_apps()

    def _has_fda_failures(self) -> bool:
        """Check if the most recent scan has any fda_required failures."""
        if not self.db:
            return False
        incomplete = self.db.get_incomplete_scans()
        if not incomplete:
            return False
        latest = incomplete[-1]
        files = self.db.get_scan_files(latest.id)
        return any(f.removal_status == "fda_required" for f in files)
