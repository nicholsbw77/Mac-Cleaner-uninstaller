from PySide6.QtWidgets import QTreeWidget, QTreeWidgetItem
from PySide6.QtCore import Qt

from maccleaner.scanner.results import ScanResult, FoundFile
from maccleaner.utils.fs import format_size


CONFIDENCE_LABELS = {
    "definite": "Definite — Bundle ID match",
    "probable": "Probable — App name match",
    "possible": "Possible — Fuzzy match",
}

CONFIDENCE_COLORS = {
    "definite": "#34c759",
    "probable": "#ff9f0a",
    "possible": "#8e8e93",
}


class ScanResultsWidget(QTreeWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setHeaderLabels(["File", "Size"])
        self.setColumnWidth(0, 480)
        self.setAlternatingRowColors(True)
        self.setRootIsDecorated(True)
        self._result: ScanResult | None = None

    def load_result(self, result: ScanResult) -> None:
        self._result = result
        self.clear()

        for confidence in ("definite", "probable", "possible"):
            files: list[FoundFile] = getattr(result, confidence)
            if not files:
                continue

            group = QTreeWidgetItem(self)
            label = CONFIDENCE_LABELS[confidence]
            total = sum(f.size for f in files)
            group.setText(0, f"{label}  ({len(files)} items, {format_size(total)})")
            group.setFlags(group.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            group.setCheckState(0, Qt.CheckState.Checked if confidence == "definite" else Qt.CheckState.Unchecked)
            group.setExpanded(True)

            for found in files:
                item = QTreeWidgetItem(group)
                item.setText(0, str(found.path))
                item.setText(1, format_size(found.size))
                item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                item.setCheckState(0, Qt.CheckState.Checked if confidence == "definite" else Qt.CheckState.Unchecked)
                item.setData(0, Qt.ItemDataRole.UserRole, found)
                if found.is_symlink:
                    item.setToolTip(0, "Symbolic link")

        self.itemChanged.connect(self._on_item_changed)

    def _on_item_changed(self, item: QTreeWidgetItem, column: int) -> None:
        if column != 0:
            return
        # Sync children when parent changes
        if item.childCount() > 0:
            state = item.checkState(0)
            for i in range(item.childCount()):
                item.child(i).setCheckState(0, state)

    def get_selected_files(self) -> list[FoundFile]:
        selected = []
        root = self.invisibleRootItem()
        for i in range(root.childCount()):
            group = root.child(i)
            for j in range(group.childCount()):
                child = group.child(j)
                if child.checkState(0) == Qt.CheckState.Checked:
                    found = child.data(0, Qt.ItemDataRole.UserRole)
                    if found:
                        selected.append(found)
        return selected

    def total_selected_size(self) -> int:
        return sum(f.size for f in self.get_selected_files())
