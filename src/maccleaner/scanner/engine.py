import threading
from pathlib import Path
from typing import Callable, Optional

from maccleaner.scanner.app_info import AppInfo
from maccleaner.scanner.results import FoundFile, ScanResult
from maccleaner.scanner.rules import (
    DEFINITE_RULES, PROBABLE_RULES, POSSIBLE_RULES, expand_rule
)
from maccleaner.scanner.spotlight import find_by_bundle_id
from maccleaner.utils.fs import path_size, is_symlink_or_alias


ProgressCallback = Callable[[int, str], None]  # (percent, message)


class ScannerEngine:
    def __init__(self):
        self._cancel_event = threading.Event()

    def cancel(self) -> None:
        self._cancel_event.set()

    def reset(self) -> None:
        self._cancel_event.clear()

    def scan(
        self,
        app_info: AppInfo,
        progress_callback: Optional[ProgressCallback] = None,
    ) -> Optional[ScanResult]:
        self.reset()
        result = ScanResult(app_name=app_info.name, bundle_id=app_info.bundle_id)
        seen: set[Path] = set()

        bundle_id = app_info.bundle_id
        app_name = app_info.name
        developer = app_info.developer

        steps = [
            (DEFINITE_RULES, "definite", 0, 30),
            (PROBABLE_RULES, "probable", 30, 65),
            (POSSIBLE_RULES, "possible", 65, 85),
        ]

        for rules, confidence, pct_start, pct_end in steps:
            if self._cancel_event.is_set():
                return None

            total = len(rules)
            for i, (base_dir, pattern_type, pattern) in enumerate(rules):
                if self._cancel_event.is_set():
                    return None

                pct = pct_start + int((i / total) * (pct_end - pct_start))
                if progress_callback:
                    progress_callback(pct, f"Scanning {confidence} locations...")

                try:
                    paths = expand_rule(base_dir, pattern_type, pattern,
                                        bundle_id, app_name, developer)
                except PermissionError:
                    continue

                for path in paths:
                    if path not in seen:
                        seen.add(path)
                        found = FoundFile(
                            path=path,
                            size=path_size(path),
                            confidence=confidence,
                            is_symlink=is_symlink_or_alias(path),
                        )
                        getattr(result, confidence).append(found)

        # Spotlight search for additional Probable matches
        if progress_callback:
            progress_callback(86, "Running Spotlight search...")

        if not self._cancel_event.is_set():
            spotlight_paths = find_by_bundle_id(bundle_id)
            for path in spotlight_paths:
                if self._cancel_event.is_set():
                    break
                # Skip the .app bundle itself — that's handled by the caller
                if path == app_info.path:
                    continue
                if path not in seen:
                    seen.add(path)
                    result.probable.append(FoundFile(
                        path=path,
                        size=path_size(path),
                        confidence="probable",
                        is_symlink=is_symlink_or_alias(path),
                    ))

        # Always include the .app bundle itself as a Definite match
        app_path = app_info.path
        if app_path.exists() and app_path not in seen:
            seen.add(app_path)
            result.definite.insert(0, FoundFile(
                path=app_path,
                size=path_size(app_path),
                confidence="definite",
                is_symlink=is_symlink_or_alias(app_path),
            ))

        if progress_callback:
            progress_callback(100, "Scan complete")

        return result
