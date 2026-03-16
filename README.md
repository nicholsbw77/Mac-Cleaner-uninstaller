# MacCleaner

A thorough macOS app uninstaller built with Python, PySide6, and PyObjC — inspired by Revo Uninstaller for Windows. Unlike simply dragging an app to the Trash, MacCleaner finds and removes every file an app leaves behind: preferences, caches, containers, launch agents, receipts, and more.

---

## Features

- **Full app inventory** — Scans `/Applications` and `~/Applications` on launch, shows all installed apps with icons, name, version, and size
- **Deep remnant scanning** — Searches 25+ macOS file locations across three confidence tiers:
  - **Definite** — Bundle ID exact matches (preferences, caches, containers, saved state, cookies)
  - **Probable** — App name matches in Library directories, launch agents/daemons, privileged helpers
  - **Possible** — Developer name matches, kernel extensions, plugins, receipt files
- **Install monitoring** — Snapshot the filesystem before and after an installation to track every file an app drops; monitored installs show all files as Definite confidence at uninstall time
- **Spotlight integration** — Uses `mdfind` for deep discovery beyond standard Library paths
- **Trash-by-default** — Files go to Trash (recoverable) unless you explicitly enable permanent deletion
- **Crash safety** — All removals are logged to the database before deletion; if the app crashes mid-uninstall, the recovery dialog shows exactly what was removed and what wasn't
- **Admin escalation** — Files in protected system directories (e.g. `/Library/LaunchDaemons`) trigger a native macOS admin password prompt, not a blanket root request
- **Native macOS feel** — Sidebar navigation, system icon resolution, full light/dark mode support via PyObjC

---

## Screenshots

> _Coming soon_

---

## Requirements

| Requirement | Version |
|---|---|
| macOS | 12.0 Monterey or later |
| Python | 3.10+ |
| PySide6 | 6.6.0+ |
| pyobjc-framework-Cocoa | 10.0+ |
| pyobjc-framework-FSEvents | 10.0+ |
| send2trash | 1.8.3+ |

---

## Installation (Development)

```bash
# Clone the repo
git clone https://github.com/nicholsbw77/mac-cleaner.git
cd mac-cleaner

# Create and activate a virtual environment
python3 -m venv .
source bin/activate

# Install dependencies
pip install -e ".[dev]"

# Run directly
python src/maccleaner/main.py
```

---

## Building the App

Requires [PyInstaller](https://pyinstaller.org/):

```bash
pip install pyinstaller

# Clean build
rm -rf build dist && pyinstaller MacCleaner.spec
```

The built app will be at `dist/MacCleaner.app`. Drag it to `/Applications` to install.

---

## Running Tests

```bash
pytest
```

---

## Project Structure

```
mac-cleaner/
├── src/maccleaner/
│   ├── main.py                   # Entry point
│   ├── db/
│   │   ├── database.py           # SQLite interface
│   │   ├── models.py             # Data models
│   │   ├── preferences.py        # User settings
│   │   └── schema.sql            # DB schema
│   ├── scanner/
│   │   ├── engine.py             # Orchestrates the scan
│   │   ├── discovery.py          # File discovery logic
│   │   ├── rules.py              # Scan rules (Definite/Probable/Possible)
│   │   ├── spotlight.py          # mdfind integration
│   │   ├── app_info.py           # Reads app bundle metadata
│   │   ├── remover.py            # File removal + crash-safe logging
│   │   └── results.py            # FoundFile data model
│   ├── monitor/
│   │   ├── monitor.py            # Install monitor controller
│   │   ├── snapshot.py           # Filesystem snapshot
│   │   └── differ.py             # Before/after diff
│   ├── ui/
│   │   ├── main_window.py        # Main application window
│   │   ├── sidebar.py            # Navigation sidebar
│   │   ├── theme.py              # Light/dark mode handling
│   │   ├── workers.py            # Background QThreads
│   │   ├── views/
│   │   │   ├── apps_view.py      # App list + scan results
│   │   │   ├── monitor_view.py   # Install monitor UI
│   │   │   └── settings_view.py  # Settings panel
│   │   └── widgets/
│   │       ├── confirm_dialog.py         # Pre-removal confirmation
│   │       ├── permission_banner.py      # Full Disk Access prompt
│   │       ├── recovery_dialog.py        # Crash recovery dialog
│   │       └── scan_results_widget.py    # Grouped file results list
│   └── utils/
│       ├── fs.py                 # Filesystem helpers
│       ├── icons.py              # App icon resolution
│       ├── paths.py              # Path utilities
│       ├── permissions.py        # Full Disk Access checks
│       └── privileges.py         # Admin escalation via osascript
├── tests/                        # pytest test suite
├── resources/
│   └── MacCleaner.icns           # App icon
├── MacCleaner.spec               # PyInstaller build spec
└── pyproject.toml
```

---

## How the Scanner Works

When you select an app and click **Scan**, the engine:

1. Reads the app's `Info.plist` to extract bundle ID, version, and developer name
2. Checks all **Definite** rule paths for exact bundle ID matches
3. Checks all **Probable** rule paths for app name matches
4. Checks all **Possible** rule paths for developer name and partial matches
5. Runs an `mdfind` Spotlight query for any additional matches
6. Deduplicates and sorts results, children before parents
7. Presents results grouped by confidence with file sizes and checkboxes

You choose exactly which files to remove before anything is deleted.

---

## How Install Monitoring Works

1. Click **Start Monitoring** before running an installer
2. MacCleaner snapshots all key directories (paths + modification times)
3. Run your installer normally
4. Click **Stop Monitoring**
5. MacCleaner diffs the before/after snapshots and records every new or modified file in SQLite, linked to the app name you provide
6. When you later uninstall that app, all monitored files appear as **Definite** confidence — no guessing

---

## Permissions

MacCleaner works best with **Full Disk Access** enabled in **System Settings → Privacy & Security → Full Disk Access**. Without it, some Library directories (Containers, Application Support) may not be fully scanned. The app detects this and shows a banner guiding you through the process.

---

## Tech Stack

| Component | Technology |
|---|---|
| UI | PySide6 (Qt 6) |
| macOS APIs | PyObjC (AppKit, FSEvents) |
| File removal | send2trash |
| Database | SQLite (stdlib) |
| Packaging | PyInstaller |
| Tests | pytest + pytest-qt |

---

## License

MIT License — see [LICENSE](LICENSE) for details.

---

## Contributing

Pull requests welcome. For major changes, please open an issue first to discuss what you'd like to change.

---

_Built with [Claude Code](https://claude.com/claude-code)_
