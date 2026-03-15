# MacCleaner Implementation Plan

## 10 Phases, Built and Tested Incrementally

### Phase Dependency Graph

```
Phase 1 (DB)
  ├── Phase 2 (Scanner)        ← can run in parallel with Phase 4
  │     └── Phase 3 (Discovery)
  │           └── Phase 5 (Apps View) → Phase 6 (Removal)
  ├── Phase 4 (UI Shell)       ← can run in parallel with Phase 2
  │     ├── Phase 5 (Apps View)
  │     ├── Phase 7 (Monitor View)
  │     └── Phase 8 (Settings View)
  └── Phase 7 (Monitor - backend needs DB)

Phase 9 (Polish) depends on Phases 5-8
Phase 10 (Packaging) depends on all prior phases
```

---

## Phase 1: Project Skeleton and Database Layer

**Goal:** Establish project structure, install dependencies, create database module.

**Files:**
- `pyproject.toml` — dependencies: PySide6, pyobjc-framework-Cocoa, pyobjc-framework-FSEvents, send2trash, pytest
- `src/maccleaner/__init__.py` — package init, `__version__`
- `src/maccleaner/main.py` — entry point stub
- `src/maccleaner/db/__init__.py`
- `src/maccleaner/db/database.py` — `Database` class: connection management, schema creation, WAL mode
- `src/maccleaner/db/models.py` — dataclasses: `MonitoredInstall`, `MonitoredFile`, `ScanRecord`, `Preference`
- `src/maccleaner/db/schema.sql` — SQL for all four tables
- `src/maccleaner/utils/__init__.py`
- `src/maccleaner/utils/paths.py` — `get_data_dir()`, `get_db_path()`
- `tests/conftest.py` — shared fixtures
- `tests/test_database.py`

**Verify:** `pytest tests/test_database.py` passes. `python -m maccleaner.main` exits cleanly. SQLite file has all tables with WAL mode.

---

## Phase 2: Scanner Engine (Core Logic, No UI)

**Goal:** Build the scanner that finds and categorizes app remnants.

**Files:**
- `src/maccleaner/scanner/__init__.py`
- `src/maccleaner/scanner/app_info.py` — `AppInfo` dataclass, `read_app_info(app_path)` using `plistlib`
- `src/maccleaner/scanner/engine.py` — `ScannerEngine.scan(app_info, progress_callback)`, `cancel()`
- `src/maccleaner/scanner/rules.py` — `DEFINITE_PATTERNS`, `PROBABLE_PATTERNS`, `POSSIBLE_PATTERNS`
- `src/maccleaner/scanner/spotlight.py` — `mdfind_query(query, timeout=10)`
- `src/maccleaner/scanner/results.py` — `ScanResult`, `FoundFile(path, size, confidence, is_symlink)`
- `src/maccleaner/utils/fs.py` — `dir_size()`, `is_symlink_or_alias()`, `resolve_link()`
- `tests/test_scanner/test_app_info.py`
- `tests/test_scanner/test_engine.py`
- `tests/test_scanner/test_rules.py`

**Verify:** Tests pass. Manual test against a real app (e.g., Firefox) prints categorized remnants.

---

## Phase 3: Application Discovery

**Goal:** List all installed apps, filter system apps, extract icons.

**Files:**
- `src/maccleaner/scanner/discovery.py` — `discover_apps()`, `is_app_running(bundle_id)`
- `src/maccleaner/utils/icons.py` — `extract_icon(app_path) -> QPixmap`
- `tests/test_scanner/test_discovery.py`

**Verify:** Manual script prints real app names. No system apps from `/System/Applications/`.

---

## Phase 4: UI Shell (Main Window, Sidebar, Navigation)

**Goal:** Main window with sidebar and three placeholder views. Dark/light mode support.

**Files:**
- `src/maccleaner/ui/__init__.py`
- `src/maccleaner/ui/main_window.py` — `MainWindow(QMainWindow)` with sidebar + `QStackedWidget`
- `src/maccleaner/ui/sidebar.py` — `Sidebar(QListWidget)` with three entries
- `src/maccleaner/ui/views/__init__.py`
- `src/maccleaner/ui/views/apps_view.py` — placeholder
- `src/maccleaner/ui/views/monitor_view.py` — placeholder
- `src/maccleaner/ui/views/settings_view.py` — placeholder
- `src/maccleaner/ui/theme.py` — `apply_theme(app)` using NSAppearance for dark mode detection
- `src/maccleaner/ui/styles/light.qss`
- `src/maccleaner/ui/styles/dark.qss`
- `src/maccleaner/main.py` — updated: creates QApplication, applies theme, shows MainWindow

**Verify:** Window opens with sidebar. Clicking items switches views. Dark/light mode follows system.

---

## Phase 5: Applications View (List + Scan + Results)

**Goal:** Full Applications view with real data, scanning, and categorized results.

**Files:**
- `src/maccleaner/ui/views/apps_view.py` — full implementation: search bar, app list, detail/scan panel
- `src/maccleaner/ui/widgets/__init__.py`
- `src/maccleaner/ui/widgets/app_list_item.py` — custom widget for app row
- `src/maccleaner/ui/widgets/scan_results_widget.py` — grouped QTreeWidget with checkboxes
- `src/maccleaner/ui/widgets/progress_dialog.py` — scan progress with cancel
- `src/maccleaner/ui/workers.py` — `ScanWorker(QThread)`

**Verify:** App list populates. Scanning shows progress then categorized results. Search filters work. Cancel stops scan.

---

## Phase 6: File Removal

**Goal:** Uninstall flow: confirmation, trash/delete, privilege escalation, crash recovery.

**Files:**
- `src/maccleaner/scanner/remover.py` — `FileRemover`: ordered deletion, logging, privilege escalation
- `src/maccleaner/ui/widgets/confirm_dialog.py` — lists files, size, method, confirm/cancel
- `src/maccleaner/ui/widgets/recovery_dialog.py` — shown on launch if previous removal interrupted
- `src/maccleaner/utils/privileges.py` — `run_with_privileges(command)` via osascript
- `tests/test_remover.py`

**Verify:** Files go to Trash. Recovery dialog appears after simulated crash. Privileged paths prompt for admin.

---

## Phase 7: Install Monitor

**Goal:** FSEvents-based install monitoring with snapshot/diff.

**Files:**
- `src/maccleaner/monitor/__init__.py`
- `src/maccleaner/monitor/snapshot.py` — `take_snapshot(directories) -> dict[str, float]`
- `src/maccleaner/monitor/differ.py` — `diff_snapshots(before, after) -> list[FileChange]`
- `src/maccleaner/monitor/monitor.py` — `InstallMonitor`: start/stop, persist to DB
- `src/maccleaner/ui/views/monitor_view.py` — full implementation
- `src/maccleaner/ui/workers.py` — add `SnapshotWorker(QThread)`
- `tests/test_monitor/test_snapshot.py`
- `tests/test_monitor/test_differ.py`

**Verify:** Start monitoring, install a small app, stop. Files list matches reality. Monitored files appear as Definite in scanner.

---

## Phase 8: Settings View and Preferences

**Goal:** Settings UI with SQLite-persisted preferences.

**Files:**
- `src/maccleaner/ui/views/settings_view.py` — full implementation
- `src/maccleaner/db/preferences.py` — `PreferencesManager`: get/set with defaults
- `tests/test_preferences.py`

**Verify:** Settings persist across restarts. Excluded directories affect scanner behavior.

---

## Phase 9: Polish, Error Handling, Edge Cases

**Goal:** Running app detection, SIP handling, Full Disk Access guidance, keyboard shortcuts, menu bar.

**Files:**
- `src/maccleaner/utils/permissions.py` — `check_full_disk_access()`, `check_sip_protected(path)`
- `src/maccleaner/ui/widgets/permission_banner.py` — FDA guidance banner
- `src/maccleaner/ui/widgets/running_app_dialog.py` — prompts user to quit target app

**Additional work:**
- Permission banner in MainWindow
- Running app check before removal
- SIP-protected files show lock icon, non-removable
- Cmd+F search, Cmd+Q quit, menu bar

**Verify:** Banner appears without FDA. Running app dialog works. SIP files locked.

---

## Phase 10: Packaging with py2app

**Goal:** Standalone `.app` bundle.

**Files:**
- `setup.py` — py2app config
- `resources/AppIcon.icns` — app icon
- `resources/Info.plist` — bundle ID `com.maccleaner.app`

**Verify:** `python setup.py py2app` succeeds. `dist/MacCleaner.app` launches and works identically to source.

---

## Dependencies (install in Phase 1)

```
pip install PySide6 pyobjc-framework-Cocoa pyobjc-framework-FSEvents send2trash pytest
```
