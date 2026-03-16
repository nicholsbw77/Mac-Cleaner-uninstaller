# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller spec file for MacCleaner.

Build with:
    ./bin/pyinstaller MacCleaner.spec

Output: dist/MacCleaner.app
"""

import sys
from pathlib import Path

SRC = Path("src/maccleaner")

a = Analysis(
    [str(SRC / "main.py")],
    pathex=["src"],
    binaries=[],
    datas=[
        # QSS stylesheets
        (str(SRC / "ui/styles/light.qss"),  "maccleaner/ui/styles"),
        (str(SRC / "ui/styles/dark.qss"),   "maccleaner/ui/styles"),
        # Database schema
        (str(SRC / "db/schema.sql"),        "maccleaner/db"),
    ],
    hiddenimports=[
        # PyObjC frameworks
        "AppKit",
        "Foundation",
        "objc",
        "FSEvents",
        # PySide6 modules used at runtime
        "PySide6.QtCore",
        "PySide6.QtGui",
        "PySide6.QtWidgets",
        # maccleaner internals (ensure nothing is missed)
        "maccleaner.db.database",
        "maccleaner.db.models",
        "maccleaner.db.preferences",
        "maccleaner.scanner.engine",
        "maccleaner.scanner.discovery",
        "maccleaner.scanner.remover",
        "maccleaner.scanner.results",
        "maccleaner.scanner.rules",
        "maccleaner.scanner.spotlight",
        "maccleaner.scanner.app_info",
        "maccleaner.monitor.monitor",
        "maccleaner.monitor.snapshot",
        "maccleaner.monitor.differ",
        "maccleaner.ui.main_window",
        "maccleaner.ui.theme",
        "maccleaner.ui.sidebar",
        "maccleaner.ui.views.apps_view",
        "maccleaner.ui.views.monitor_view",
        "maccleaner.ui.views.settings_view",
        "maccleaner.ui.widgets.confirm_dialog",
        "maccleaner.ui.widgets.permission_banner",
        "maccleaner.ui.widgets.recovery_dialog",
        "maccleaner.ui.widgets.scan_results_widget",
        "maccleaner.ui.workers",
        "maccleaner.utils.fs",
        "maccleaner.utils.icons",
        "maccleaner.utils.paths",
        "maccleaner.utils.permissions",
        "maccleaner.utils.privileges",
        "send2trash",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["tkinter", "matplotlib", "numpy", "scipy"],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="MacCleaner",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="MacCleaner",
)

app = BUNDLE(
    coll,
    name="MacCleaner.app",
    icon="resources/MacCleaner.icns",
    bundle_identifier="com.maccleaner.app",
    version="0.1.0",
    info_plist={
        "CFBundleName":                 "MacCleaner",
        "CFBundleDisplayName":          "MacCleaner",
        "CFBundleVersion":              "0.1.0",
        "CFBundleShortVersionString":   "0.1.0",
        "LSMinimumSystemVersion":       "12.0",
        "NSHighResolutionCapable":      True,
        "NSRequiresAquaSystemAppearance": False,   # Support dark mode
        # Privacy usage strings (required for App Store / notarization)
        "NSDesktopFolderUsageDescription":
            "MacCleaner scans for app remnants on your Desktop.",
        "NSDocumentsFolderUsageDescription":
            "MacCleaner scans for app remnants in your Documents folder.",
        "NSDownloadsFolderUsageDescription":
            "MacCleaner scans for app remnants in your Downloads folder.",
        "NSSystemAdministrationUsageDescription":
            "MacCleaner requires administrator access to remove certain app files.",
    },
)
