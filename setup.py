"""
py2app build script for MacCleaner.

Usage:
    python setup.py py2app

Output will be in dist/MacCleaner.app
"""
from setuptools import setup

APP = ["src/maccleaner/main.py"]
DATA_FILES = [
    ("styles", [
        "src/maccleaner/ui/styles/light.qss",
        "src/maccleaner/ui/styles/dark.qss",
    ]),
    ("", ["src/maccleaner/db/schema.sql"]),
]

OPTIONS = {
    "argv_emulation": False,
    "packages": [
        "maccleaner",
        "PySide6",
        "AppKit",
        "Foundation",
        "objc",
        "send2trash",
    ],
    "includes": [
        "maccleaner.db.database",
        "maccleaner.db.models",
        "maccleaner.db.preferences",
        "maccleaner.scanner.engine",
        "maccleaner.scanner.discovery",
        "maccleaner.scanner.remover",
        "maccleaner.monitor.monitor",
        "maccleaner.ui.main_window",
        "maccleaner.ui.theme",
    ],
    "excludes": ["tkinter", "matplotlib"],
    "plist": {
        "CFBundleName": "MacCleaner",
        "CFBundleDisplayName": "MacCleaner",
        "CFBundleIdentifier": "com.maccleaner.app",
        "CFBundleVersion": "0.1.0",
        "CFBundleShortVersionString": "0.1.0",
        "LSMinimumSystemVersion": "12.0",
        "NSHumanReadableCopyright": "MacCleaner",
        "NSHighResolutionCapable": True,
        "NSRequiresAquaSystemAppearance": False,  # Support dark mode
        # Privacy descriptions
        "NSDesktopFolderUsageDescription":
            "MacCleaner scans for app remnants on your desktop.",
        "NSDocumentsFolderUsageDescription":
            "MacCleaner scans for app remnants in your Documents folder.",
        "NSDownloadsFolderUsageDescription":
            "MacCleaner scans for app remnants in your Downloads folder.",
    },
}

setup(
    app=APP,
    name="MacCleaner",
    data_files=DATA_FILES,
    options={"py2app": OPTIONS},
    setup_requires=["py2app"],
)
