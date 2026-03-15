# MacCleaner — Design Spec

## Overview

A native-feeling macOS uninstaller built with PySide6 + PyObjC. Deeply scans for app remnants across the filesystem, categorizes findings by confidence level, and supports proactive install monitoring. Similar to Revo Uninstaller for Windows.

## Tech Stack

- **Language:** Python 3
- **GUI:** PySide6 with QSS stylesheets for native macOS look
- **Native bridges:** PyObjC for NSAppearance (dark mode), NSWorkspace (app discovery), FSEvents (install monitoring)
- **Database:** SQLite
- **Packaging:** py2app for standalone .app bundle

## Architecture

Four layers:

```
+----------------------------------+
|           UI Layer               |
|  (PySide6 + QSS + PyObjC)       |
+--------------+-------------------+
| Scanner      | Install Monitor   |
| Engine       | (FSEvents)        |
+--------------+-------------------+
|       Data Layer (SQLite)        |
+----------------------------------+
```

1. **UI Layer** — Main window with sidebar navigation. Three views: Applications, Install Monitor, Settings. Follows system light/dark mode via PyObjC NSAppearance.
2. **Scanner Engine** — Finds app remnants using bundle ID, app name, and developer name. Categorizes results by confidence.
3. **Install Monitor** — Snapshots filesystem before/after app installation, stores diffs in SQLite.
4. **Data Layer** — SQLite database for monitored installs, scan history, and preferences.

## UI Layout

Sidebar + Content pattern (like Finder, System Settings):

### Sidebar
- **Applications** — list of all installed apps
- **Install Monitor** — start/stop monitoring, view monitored installs
- **Settings** — preferences

### Applications View
- Search/filter bar at top
- App list: icon, name, version, size, install date
- Selecting an app shows detail panel with "Scan for files" button
- After scanning: grouped file list (Definite / Probable / Possible) with checkboxes, file sizes, paths
- "Uninstall" button at bottom with total size to be freed

### Install Monitor View
- "Start Monitoring" button — user clicks, installs app, clicks "Stop"
- List of previously monitored installs with timestamps
- Can view exact files added during each monitored install

### Settings View
- Default removal method (Trash / Permanent delete)
- Scan locations to include/exclude
- About / version info

## Scanning Strategy

### Definite (bundle ID match)
- `~/Library/Application Support/<bundleID>`
- `~/Library/Preferences/<bundleID>.plist`
- `~/Library/Caches/<bundleID>`
- `~/Library/Containers/<bundleID>`
- `~/Library/Group Containers/*<bundleID>*`
- `~/Library/Saved Application State/<bundleID>.savedState`
- `~/Library/HTTPStorages/<bundleID>`
- `~/Library/WebKit/<bundleID>`

### Probable (app name match in expected locations)
- `~/Library/Application Support/<appName>`
- `~/Library/Logs/<appName>`
- `~/Library/LaunchAgents/*<appName>*`
- `/Library/LaunchDaemons/*<appName>*`
- `/Library/Application Support/<appName>`
- `/Library/Preferences/*<appName>*`
- Spotlight (`mdfind`) results matching app name or bundle ID

### Possible (fuzzy / developer name matches)
- Files referencing developer/organization name in Library directories
- Kernel extensions or plugins matching app name
- Login items referencing the app
- Receipt files in `/var/db/receipts/`
- Browser plugins matching app name

The scanner reads the app's `Info.plist` to extract bundle ID, developer, and helper app references.

**Symlinks and aliases:** If a found file is a symlink or alias, the scanner follows and includes the target. Only the link is removed, not the target (unless the target is also independently matched).

**Performance:** `mdfind` calls use a 10-second timeout. Scans run in a background thread with progress reporting. Users can cancel an in-progress scan; partial results are discarded.

## Install Monitor

1. User clicks "Start Monitoring"
2. App snapshots key directories (file paths + modification times) in background thread
3. User installs their app normally
4. User clicks "Stop Monitoring"
5. Second snapshot taken, diffed against first
6. New/modified files recorded in SQLite, linked to user-provided app name
7. When uninstalling monitored apps, files shown as Definite confidence

### Snapshotted directories
- `/Applications/`
- `~/Library/` (all subdirectories, includes LaunchAgents)
- `/Library/` (all subdirectories, includes LaunchDaemons — reads may require Full Disk Access)
- `/usr/local/`

**Note:** Snapshots only record paths and modification times (not file contents), so they are fast and lightweight. Directories requiring elevated access are skipped gracefully if permission is unavailable, with a warning to the user.

## Data Layer

SQLite database at `~/Library/Application Support/MacCleaner/maccleaner.db`.

### Tables
- **monitored_installs** — `id`, `app_name`, `started_at`, `completed_at`
- **monitored_files** — `id`, `monitor_id`, `file_path`, `change_type`
- **scan_history** — `id`, `app_name`, `bundle_id`, `scanned_at`, `files_found`, `files_removed`
- **preferences** — key/value store for settings

## File Removal

- **Default:** `send2trash` library (uses macOS Trash with undo support)
- **Optional permanent delete:** `shutil.rmtree` for directories, `os.remove` for files
- **Elevated privileges:** prompt user, use `osascript` for native macOS authorization dialog. Required for files in `/Library/`, `/usr/local/`, and other root-owned paths.
- **Removal order:** Children before parents (files first, then empty directories)
- **Uninstall scope:** The .app bundle is always included. Scanned remnant files are pre-checked by confidence (Definite checked by default, Probable/Possible unchecked). User can toggle any file before confirming.
- **Crash recovery:** Each file removal is logged to the database with status (pending/completed). If the app crashes mid-removal, on next launch it shows a recovery dialog listing what was and wasn't removed.
- All removals logged to scan_history
- **SQLite concurrency:** WAL mode enabled; UI reads and background writes don't block each other

## Error Handling & Safety

- **Protected apps:** System apps (`/System/Applications/`) excluded from app list
- **SIP-protected paths:** Detected by attempting access and catching permission errors; marked non-removable with explanation
- **Pre-removal summary:** Confirmation dialog listing every file, total size, removal method before any action
- **Permissions:** Clear message guiding user to grant Full Disk Access if needed
- **Crash safety:** Removals logged to database before deletion
- **Running apps:** Detects if target app is running, prompts user to quit first

## Packaging

- `py2app` for standalone `.app` bundle
- App icon and proper `Info.plist` with bundle ID `com.maccleaner.app`
- Optional code signing with Apple Developer account

## Testing

- Unit tests for scanner engine (mock filesystem, verify categorization)
- Unit tests for install monitor (mock snapshots, verify diff logic)
- Integration tests for database operations
- Manual testing on real apps for scanner accuracy
