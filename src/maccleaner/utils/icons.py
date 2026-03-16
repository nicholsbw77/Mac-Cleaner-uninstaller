from pathlib import Path
from typing import Optional


def extract_icon(app_path: Path) -> Optional[object]:
    """Extract app icon as QPixmap. Returns None if unavailable."""
    try:
        from AppKit import NSWorkspace, NSImage
        from PySide6.QtGui import QPixmap, QImage
        import struct

        ns_image = NSWorkspace.sharedWorkspace().iconForFile_(str(app_path))
        if ns_image is None:
            return None

        # Get the best representation at 64x64
        ns_image.setSize_((64, 64))
        tiff_data = ns_image.TIFFRepresentation()
        if tiff_data is None:
            return None

        # Write to temp file and load as QPixmap
        import tempfile, os
        with tempfile.NamedTemporaryFile(suffix=".tiff", delete=False) as f:
            tmp_path = f.name
            f.write(bytes(tiff_data))

        pixmap = QPixmap(tmp_path)
        os.unlink(tmp_path)
        return pixmap if not pixmap.isNull() else None

    except Exception:
        return None


def get_generic_icon() -> Optional[object]:
    """Return a generic app icon QPixmap."""
    try:
        from PySide6.QtGui import QPixmap
        from PySide6.QtCore import Qt
        pixmap = QPixmap(64, 64)
        pixmap.fill(Qt.GlobalColor.transparent)
        return pixmap
    except Exception:
        return None
