from PySide6.QtCore import QThread, Signal

from maccleaner.scanner.app_info import AppInfo
from maccleaner.scanner.engine import ScannerEngine
from maccleaner.scanner.results import ScanResult


class ScanWorker(QThread):
    progress = Signal(int, str)      # percent, message
    finished = Signal(object)        # ScanResult or None

    def __init__(self, app_info: AppInfo, parent=None):
        super().__init__(parent)
        self.app_info = app_info
        self.engine = ScannerEngine()

    def run(self):
        result = self.engine.scan(
            self.app_info,
            progress_callback=lambda pct, msg: self.progress.emit(pct, msg),
        )
        self.finished.emit(result)

    def cancel(self):
        self.engine.cancel()
