from pathlib import Path

HOME = Path.home()

# Each rule is a tuple of (base_dir, pattern_type, pattern)
# pattern_type: 'exact' = exact subpath, 'glob' = glob pattern
# {bundle_id}, {app_name}, {developer} are placeholders

DEFINITE_RULES = [
    # Direct bundle ID matches
    (HOME / "Library" / "Application Support", "exact", "{bundle_id}"),
    (HOME / "Library" / "Preferences",         "glob",  "{bundle_id}*.plist"),
    (HOME / "Library" / "Caches",              "exact", "{bundle_id}"),
    (HOME / "Library" / "Containers",          "exact", "{bundle_id}"),
    (HOME / "Library" / "Group Containers",    "glob",  "*{bundle_id}*"),
    (HOME / "Library" / "Saved Application State", "exact", "{bundle_id}.savedState"),
    (HOME / "Library" / "HTTPStorages",        "exact", "{bundle_id}"),
    (HOME / "Library" / "WebKit",              "exact", "{bundle_id}"),
    (HOME / "Library" / "Cookies",             "glob",  "{bundle_id}*.binarycookies"),
]

PROBABLE_RULES = [
    # App name matches in known locations
    (HOME / "Library" / "Application Support", "exact", "{app_name}"),
    (HOME / "Library" / "Logs",               "exact", "{app_name}"),
    (HOME / "Library" / "LaunchAgents",        "glob",  "*{app_name}*"),
    (Path("/Library") / "LaunchAgents",        "glob",  "*{app_name}*"),
    (Path("/Library") / "LaunchDaemons",       "glob",  "*{app_name}*"),
    (Path("/Library") / "Application Support", "exact", "{app_name}"),
    (Path("/Library") / "Preferences",         "glob",  "*{app_name}*"),
    (Path("/Library") / "PrivilegedHelperTools","glob",  "*{bundle_id}*"),
    (HOME / "Library" / "Preferences",         "glob",  "*{app_name}*"),
]

POSSIBLE_RULES = [
    # Developer name matches and receipt files
    (HOME / "Library" / "Application Support", "exact", "{developer}"),
    (Path("/Library") / "Application Support", "exact", "{developer}"),
    (Path("/var/db/receipts"),                 "glob",  "*{bundle_id}*"),
    (Path("/Library") / "Extensions",          "glob",  "*{app_name}*"),
    (HOME / "Library" / "Internet Plug-Ins",   "glob",  "*{app_name}*"),
    (Path("/Library") / "Internet Plug-Ins",   "glob",  "*{app_name}*"),
    (HOME / "Library" / "PreferencePanes",     "glob",  "*{app_name}*"),
]


def expand_rule(base_dir: Path, pattern_type: str, pattern: str,
                bundle_id: str, app_name: str, developer: str) -> list[Path]:
    filled = (
        pattern
        .replace("{bundle_id}", bundle_id)
        .replace("{app_name}", app_name)
        .replace("{developer}", developer)
    )

    if not base_dir.exists():
        return []

    if pattern_type == "exact":
        candidate = base_dir / filled
        return [candidate] if candidate.exists() else []
    elif pattern_type == "glob":
        return list(base_dir.glob(filled))

    return []
