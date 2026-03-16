# MacCleaner — Deep macOS App Uninstaller

**MacCleaner** is a thorough macOS application uninstaller inspired by [Revo Uninstaller](https://www.revouninstaller.com/) for Windows. Built with Python, PySide6, and PyObjC.

When you drag a macOS app to the Trash, you only remove the `.app` bundle — but apps scatter files across dozens of locations: preferences, caches, containers, launch agents, login items, receipts, cookies, saved state, and more. Even popular "cleaner" tools miss many of these. **MacCleaner finds them all.**

---

## Why MacCleaner?

| Problem | MacCleaner's Solution |
|---|---|
| Dragging to Trash leaves dozens of orphaned files | Deep scan across **30+ macOS Library locations** |
| Other tools only check a few common paths | **Three-tier confidence system** — Definite, Probable, and Possible matches |
| No way to know what an installer actually puts on your system | **Install Monitor** — snapshots before/after to track every file |
| Accidental deletion of important files | **Trash by default** with full undo support; confirmation dialog before every removal |
| Cleaner tools crash mid-removal, leaving partial state | **Crash recovery** — every file is logged before deletion; recovery dialog on next launch |
| Need admin privileges for some files | **Native macOS admin prompt** — no blanket root access, just targeted escalation |

---

## Features

### Deep Remnant Scanner
- Searches **30+ known macOS locations** where apps store data:
  - `~/Library/Application Support/`, `~/Library/Caches/`, `~/Library/Containers/`
  - `~/Library/Preferences/`, `~/Library/Saved Application State/`
  - `~/Library/HTTPStorages/`, `~/Library/WebKit/`, `~/Library/Cookies/`
  - `~/Library/Group Containers/`, `~/Library/Logs/`
  - `~/Library/LaunchAgents/`, `/Library/LaunchAgents/`, `/Library/LaunchDaemons/`
  - `/Library/Application Support/`, `/Library/Preferences/`
  - `/Library/PrivilegedHelperTools/`, `/Library/Extensions/`
  - `/Library/Internet Plug-Ins/`, `~/Library/Internet Plug-Ins/`
  - `~/Library/PreferencePanes/`, `/var/db/receipts/`
- Uses **multiple matching strategies**:
  - **Bundle ID** matching (e.g., `com.spotify.client`)
  - **App name** matching with path-aware logic
  - **Developer/organization** name matching
  - **Spotlight** (`mdfind`) deep queries for anything the rules miss
- Results categorized into **three confidence tiers**:
  - **Definite** — Direct bundle ID match. Safe to remove. *(checked by default)*
  - **Probable** — App name match in expected locations. Very likely related. *(checked by default)*
  - **Possible** — Fuzzy matches, developer name, receipts. Review before removing. *(unchecked by default)*

### Install Monitor
Not sure what an installer actually puts on your system? Now you can find out.

1. Click **Start Monitoring** and enter the app name
2. Install the app as you normally would
3. Click **Stop Monitoring**
4. MacCleaner records **every file** that was added or modified
5. When you later uninstall that app, all monitored files appear as **Definite** — no guessing

**Monitored directories:**
- `/Applications/`
- `~/Library/` (all subdirectories)
- `/Library/` (all subdirectories)
- `/usr/local/` (CLI tools some apps install here)

All monitoring data is stored locally in SQLite — no background daemons, no persistent watchers.

### Safe Removal
- **Trash by default** — uses macOS-native Trash via `send2trash` with full undo support
- **Optional permanent delete** — immediate space recovery when you're sure
- **Children-first removal** — nested files are removed before parent directories to prevent errors
- **Crash recovery** — all pending removals are logged to SQLite *before* deletion; if the app crashes or you force-quit mid-removal, the recovery dialog shows exactly what was removed and what wasn't
- **Privileged removal** — files in protected locations (e.g., `/Library/LaunchDaemons/`) trigger the native macOS admin password dialog via `osascript`

### Smart Safety
- **System app protection** — `/System/Applications/` apps are excluded entirely
- **SIP awareness** — System Integrity Protection-guarded paths are detected and marked non-removable
- **Running app detection** — warns if the target app is currently running before removal
- **Pre-removal confirmation** — always shows a full file list, sizes, and removal method before acting
- **Full Disk Access guidance** — clear banner directing you to System Settings when permissions are missing

### Native macOS Look & Feel
- **Sidebar + content layout** matching Finder and System Settings
- Automatic **light/dark mode** via PyObjC `NSAppearance` detection
- Custom QSS stylesheets for both themes
- App icons extracted from `.app` bundles using macOS APIs
- Keyboard shortcut: **⌘R** to refresh the app list

---

## Screenshots

> *Coming soon*

---

## Tech Stack

| Component | Technology |
|---|---|
| GUI Framework | [PySide6](https://doc.qt.io/qtforpython-6/) (Qt 6 for Python, LGPL license) |
| macOS Integration | [PyObjC](https://pyobjc.readthedocs.io/) (AppKit for theming, FSEvents for monitoring) |
| File Removal | [send2trash](https://github.com/arsenetar/send2trash) (Trash) + `shutil` (permanent) |
| Database | SQLite via Python's built-in `sqlite3` |
| Packaging | [PyInstaller](https://pyinstaller.org/) |
| Testing | [pytest](https://pytest.org/) + [pytest-qt](https://pytest-qt.readthedocs.io/) |
| Language | Python 3.10+ |

---

## Project Structure

```
Mac-Cleaner-uninstaller/
├── src/maccleaner/
│   ├── main.py                          # Application entry point
│   ├── db/
│   │   ├── database.py                  # SQLite database wrapper
│   │   ├── models.py                    # Data classes (ScanRecord, MonitoredInstall, etc.)
│   │   ├── preferences.py              # Key/value user preferences store
│   │   └── schema.sql                  # Database schema (tables, indexes)
│   ├── scanner/
│   │   ├── app_info.py                  # AppInfo — reads Info.plist from .app bundles
│   │   ├── discovery.py                 # Discovers all installed apps on the system
│   │   ├── engine.py                    # ScannerEngine — orchestrates the multi-tier scan
│   │   ├── remover.py                   # FileRemover — trash/delete with crash-safe logging
│   │   ├── results.py                   # ScanResult / FoundFile data classes
│   │   ├── rules.py                     # 30+ Definite/Probable/Possible scan rules
│   │   └── spotlight.py                 # Spotlight (mdfind) integration
│   ├── monitor/
│   │   ├── monitor.py                   # InstallMonitor — before/after snapshot controller
│   │   ├── snapshot.py                  # Filesystem snapshot (paths + modification times)
│   │   └── differ.py                    # Snapshot diff engine
│   ├── ui/
│   │   ├── main_window.py              # Main window with sidebar navigation
│   │   ├── sidebar.py                   # Navigation sidebar widget
│   │   ├── theme.py                     # Light/dark mode detection via NSAppearance
│   │   ├── workers.py                   # QThread workers for scanning & removal
│   │   ├── styles/
│   │   │   ├── light.qss               # Light mode stylesheet
│   │   │   └── dark.qss                # Dark mode stylesheet
│   │   ├── views/
│   │   │   ├── apps_view.py            # App list + scan results + uninstall
│   │   │   ├── monitor_view.py         # Install monitor UI
│   │   │   └── settings_view.py        # Preferences panel
│   │   └── widgets/
│   │       ├── confirm_dialog.py       # Pre-removal confirmation dialog
│   │       ├── permission_banner.py    # Full Disk Access guidance banner
│   │       ├── recovery_dialog.py      # Crash recovery / incomplete removal dialog
│   │       └── scan_results_widget.py  # Grouped file list with checkboxes & sizes
│   └── utils/
│       ├── fs.py                        # File size formatting, path utilities
│       ├── icons.py                     # App icon extraction from .app bundles
│       ├── paths.py                     # Database and config path helpers
│       ├── permissions.py              # Full Disk Access detection
│       └── privileges.py              # Admin escalation via osascript
├── tests/                              # pytest test suite
│   ├── test_database.py
│   ├── test_preferences.py
│   ├── test_remover.py
│   ├── test_scanner/
│   │   ├── test_engine.py
│   │   ├── test_discovery.py
│   │   ├── test_app_info.py
│   │   └── test_rules.py
│   └── test_monitor/
│       ├── test_snapshot.py
│       └── test_differ.py
├── resources/
│   └── MacCleaner.icns                 # Application icon
├── MacCleaner.spec                     # PyInstaller build configuration
├── pyproject.toml                      # Project metadata & dependencies
└── setup.py
```

---

## Installation

### Prerequisites
- macOS 12.0 (Monterey) or later
- Python 3.10+

### From Source (Development)

```bash
# Clone the repository
git clone https://github.com/nicholsbw77/Mac-Cleaner-uninstaller.git
cd Mac-Cleaner-uninstaller

# Create and activate a virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -e ".[dev]"

# Run the app
python src/maccleaner/main.py
```

### Build as Standalone `.app`

```bash
# Install PyInstaller (if not already installed)
pip install pyinstaller

# Build
rm -rf build dist && pyinstaller MacCleaner.spec

# Output:
# dist/MacCleaner.app  (~97 MB, fully self-contained)
#
# Drag to /Applications to install
```

---

## Usage

### Uninstalling an App

1. Launch MacCleaner — it scans and displays all installed applications
2. Browse or search the list to find the app you want to remove
3. Select the app and click **Scan for Files**
4. Review the results, grouped by confidence:
   - **Definite** *(checked)* — bundle ID matches, safe to remove
   - **Probable** *(checked)* — app name matches, very likely related
   - **Possible** *(unchecked)* — fuzzy matches, review carefully
5. Uncheck any files you want to keep
6. Click **Uninstall** → review the confirmation dialog → confirm
7. Files go to Trash (or permanent delete, based on your settings)
8. Click **↺** or press **⌘R** to refresh the app list

### Monitoring an Installation

1. Switch to the **Install Monitor** tab in the sidebar
2. Click **Start Monitoring** and enter the app name
3. Install the app as you normally would (drag to Applications, run a `.pkg`, etc.)
4. Return to MacCleaner and click **Stop Monitoring**
5. MacCleaner diffs the filesystem and records every added/modified file
6. Later, when uninstalling, all monitored files show as **Definite** confidence

### Settings

- **Removal method** — Trash (default, recoverable) or Permanent Delete
- **Scan locations** — Include or exclude specific directories

---

## Permissions

For the most thorough scanning, grant **Full Disk Access**:

1. Open **System Settings** → **Privacy & Security** → **Full Disk Access**
2. Click **+** and add MacCleaner (or the Terminal app if running from source)
3. Restart MacCleaner

Without Full Disk Access, some directories (especially `~/Library/Containers`) may not be scannable. The app detects this and displays a guidance banner.

---

## How the Scanner Works

When you select an app and click **Scan**, the engine:

1. **Reads `Info.plist`** from the `.app` bundle to extract bundle ID, version, and developer name
2. **Definite scan** — checks all rule paths for exact bundle ID matches (e.g., `~/Library/Preferences/com.spotify.client.plist`)
3. **Probable scan** — checks Library directories for app name matches (e.g., `~/Library/Logs/Spotify/`)
4. **Possible scan** — checks for developer name matches, kernel extensions, plugins, and system receipts
5. **Spotlight query** — runs `mdfind kMDItemCFBundleIdentifier == "com.spotify.client"` for deep discovery
6. **Deduplicates** all results and **sorts children before parents**
7. **Presents results** grouped by confidence with file sizes and checkboxes

---

## Development

```bash
# Install dev dependencies
pip install -e ".[dev]"

# Run tests
pytest tests/

# Run the app directly
python src/maccleaner/main.py
```

---

## Roadmap

- [ ] Drag-and-drop `.app` files onto the window for quick scanning
- [ ] Export scan results to CSV
- [ ] Scheduled scans for leftover orphan files
- [ ] Code signing and notarization for distribution
- [ ] Homebrew cask formula

---

## License

MIT License — see [LICENSE](LICENSE) for details.

---

## Contributing

Pull requests welcome. For major changes, please open an issue first to discuss what you'd like to change.

---

*Built with [Claude Code](https://claude.com/claude-code)*
