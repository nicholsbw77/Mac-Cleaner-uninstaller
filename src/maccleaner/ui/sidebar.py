from PySide6.QtWidgets import QListWidget, QListWidgetItem
from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon


SECTIONS = [
    ("Applications", "🖥"),
    ("Install Monitor", "📦"),
    ("Settings", "⚙"),
]


class Sidebar(QListWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("Sidebar")
        self.setSpacing(2)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        for name, icon_text in SECTIONS:
            item = QListWidgetItem(f"  {icon_text}  {name}")
            item.setTextAlignment(Qt.AlignmentFlag.AlignVCenter)
            self.addItem(item)

        self.setCurrentRow(0)
