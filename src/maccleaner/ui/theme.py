from pathlib import Path


def is_dark_mode() -> bool:
    try:
        from AppKit import NSAppearance, NSApp
        appearance = NSAppearance.currentDrawingAppearance()
        name = appearance.bestMatchFromAppearancesWithNames_(
            ["NSAppearanceNameAqua", "NSAppearanceNameDarkAqua"]
        )
        return name == "NSAppearanceNameDarkAqua"
    except Exception:
        return False


def apply_theme(app) -> None:
    dark = is_dark_mode()
    styles_dir = Path(__file__).parent / "styles"
    qss_file = styles_dir / ("dark.qss" if dark else "light.qss")
    if qss_file.exists():
        app.setStyleSheet(qss_file.read_text())
