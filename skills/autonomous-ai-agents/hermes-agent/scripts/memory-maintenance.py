#!/usr/bin/env python3
"""Hermes Agent memory maintenance — diagnostic & auto-compression script.

Re-runnable from cron jobs, agent sessions, or standalone.
Handles the mechanical parts of the memory maintenance pipeline:
  - Reads MEMORY.md / USER.md across default + all profile dirs
  - Reports char counts vs configurable limits
  - Compresses USER.md (>80%) into a single compact line
  - Uses atomic writes (tmp file + rename)

Judgment calls (credential scanning, archive decisions, semantic compression
of user entries) remain with the agent — the script flags these and passes
structured data for the agent to process.

Usage:
    python3 scripts/memory-maintenance.py
    python3 scripts/memory-maintenance.py --help

Exit codes:
    0   All healthy — no action needed
    1   Action needed (USER.md compressed or MEMORY.md over threshold)
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# Defaults
# ---------------------------------------------------------------------------
HERMES_HOME = Path.home() / ".hermes"
DEFAULT_MEM_DIR = HERMES_HOME / "memories"
PROFILES_DIR = HERMES_HOME / "profiles"
MEMORY_LIMIT = 2200  # memory_char_limit from config default
USER_LIMIT = 1375    # hardcoded in MemoryStore

# ---------------------------------------------------------------------------
# Entry format: entries are delimited by "\n§\n"
# ---------------------------------------------------------------------------
ENTRY_SEP = "\n§\n"


def read_entries(path: Path) -> list[str]:
    """Read a memory file and return its entries as a list.

    Empty entries are stripped.  An empty/missing file returns [].
    """
    if not path.exists():
        return []
    raw = path.read_text()
    if not raw.strip():
        return []
    entries = [e.strip() for e in raw.split(ENTRY_SEP)]
    return [e for e in entries if e]


def format_entry_count(entries: list[str], limit: int) -> str:
    """Pretty-print entry info."""
    if not entries:
        return "  (empty)"
    lines = []
    for i, e in enumerate(entries, 1):
        lines.append(f"    Entry {i}: {len(e)} chars — {e[:80]}…")
    lines.append(f"    Total: {sum(len(e) for e in entries)} chars across {len(entries)} entries")
    return "\n".join(lines)


def check_memory_file(
    path: Path,
    label: str,
    limit: int,
) -> dict:
    """Check a single memory file, return structured status.

    Returns dict with keys: path, label, limit, chars, entries, pct, healthy, action.
    """
    entries = read_entries(path)
    total_chars = sum(len(e) for e in entries)
    # The file includes § separators, so the actual file size differs from
    # the sum of entry chars.  MemoryStore._char_count() counts the raw file
    # bytes as Unicode characters, so measure the file directly:
    file_chars = len(path.read_text()) if path.exists() else 0
    pct = round(file_chars / limit * 100, 1) if limit else 0
    healthy = pct <= 60 if label == "MEMORY.md" else pct <= 80

    return {
        "path": str(path),
        "label": label,
        "file_chars": file_chars,
        "limit": limit,
        "pct": pct,
        "entry_count": len(entries),
        "entry_chars": [len(e) for e in entries],
        "entry_previews": [e[:100] for e in entries],
        "healthy": healthy,
        "action": "none" if healthy else ("compress" if label == "USER.md" else "archive"),
    }


def check_dir(mem_dir: Path, name: str) -> dict:
    """Check both MEMORY.md and USER.md in a directory."""
    mem_path = mem_dir / "MEMORY.md"
    usr_path = mem_dir / "USER.md"
    return {
        "name": name,
        "mem": check_memory_file(mem_path, "MEMORY.md", MEMORY_LIMIT),
        "usr": check_memory_file(usr_path, "USER.md", USER_LIMIT),
    }


def format_report(dirs: list[dict]) -> str:
    """Generate a human-readable report string."""
    lines = ["🧠 Hermes Memory Status"]
    lines.append("=" * 50)

    all_healthy = True
    any_action = False

    for d in dirs:
        label = f"📁 {d['name']}" if d["name"] != "default" else "📁 Default"
        lines.append(f"\n{label}")
        lines.append("-" * 40)

        for key in ("mem", "usr"):
            info = d[key]
            icon = "✅" if info["healthy"] else ("🔴" if info["pct"] > 80 else "⚠️")
            action_str = {
                "none": "",
                "compress": " → needs compression",
                "archive": " → needs archive",
            }.get(info["action"], "")

            lines.append(
                f"  {icon} {info['label']}: "
                f"{info['file_chars']} chars / {info['limit']} = {info['pct']}%"
                f"{action_str}"
            )

            if info["entry_count"] > 0:
                lines.append(f"    {info['entry_count']} entries: " +
                    ", ".join(f"#{i+1}={c}c" for i, c in enumerate(info["entry_chars"])))
            else:
                lines.append("    (empty)")

            if not info["healthy"]:
                all_healthy = False
                if info["action"] == "compress":
                    any_action = True
                elif info["action"] == "archive":
                    any_action = True

    if all_healthy:
        lines.append(f"\n✅ All healthy — no action needed.")
    else:
        lines.append(f"\n{'⚠️' if any_action else 'ℹ️'} Some files need attention (see above).")

    return "\n".join(lines)


def compress_user_memory(path: Path, entries: list[str]) -> bool:
    """Compress USER.md entries into a single compact line.

    Returns True if file was modified, False if already single-entry.
    The actual compression of content into a compact summary requires
    language understanding — this flags entries as structured JSON for
    the agent, but does NOT attempt semantic compression on its own.

    This function is a NO-OP in pure-script mode.  The agent reads the
    entries via --json and writes the compressed result using --write.

    Agent workflow:
        1. Run `python3 memory-maintenance.py --json` to get structured entries
        2. Scan for credentials, condense entries into one compact line
        3. Run `python3 memory-maintenance.py --write-usr PATH "compressed text"`
           to write atomically

    Returns False (safe no-op).
    """
    _ = entries  # agent handles semantic compression
    return False


def atomic_write(path: Path, content: str) -> None:
    """Write content atomically: write to temp file, then rename."""
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(content)
    tmp.rename(path)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Hermes Agent memory maintenance — diagnostic and auto-compression.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    p.add_argument(
        "--base-dir",
        default=str(DEFAULT_MEM_DIR),
        help=f"Base memories directory (default: {DEFAULT_MEM_DIR})",
    )
    p.add_argument(
        "--json",
        action="store_true",
        help="Output machine-parseable JSON instead of human-readable report",
    )
    p.add_argument(
        "--exit-code",
        action="store_true",
        help="Exit 1 if any action needed (default: exit 0 if all healthy)",
    )
    p.add_argument(
        "--write-usr",
        nargs=2,
        metavar=("PATH", "CONTENT"),
        help="Atomically write a single-entry USER.md file. PATH can be 'auto' "
             "for auto-detection of the first non-default USER.md needing compression, "
             "or an explicit path. CONTENT is the compressed single-line text.",
    )
    p.add_argument(
        "--skip-profiles",
        action="store_true",
        help="Skip scanning profile directories",
    )
    p.add_argument(
        "--memory-limit",
        type=int,
        default=MEMORY_LIMIT,
        help=f"Character limit for MEMORY.md (default: {MEMORY_LIMIT})",
    )
    p.add_argument(
        "--user-limit",
        type=int,
        default=USER_LIMIT,
        help=f"Character limit for USER.md (default: {USER_LIMIT})",
    )
    return p


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    # Globally override limits if provided
    global MEMORY_LIMIT, USER_LIMIT  # noqa: PLW0603
    MEMORY_LIMIT = args.memory_limit
    USER_LIMIT = args.user_limit

    # --write-usr mode: atomic write of a USER.md file
    if args.write_usr:
        target_path_str, content = args.write_usr
        if target_path_str == "auto":
            # Scan dirs and find the first USER.md needing compression
            base = Path(args.base_dir)
            dirs_to_check = [("default", base)]
            if not args.skip_profiles and PROFILES_DIR.exists():
                for pd in sorted(PROFILES_DIR.iterdir()):
                    md = pd / "memories"
                    if md.is_dir():
                        dirs_to_check.append((pd.name, md))

            for name, mem_dir in dirs_to_check:
                usr_path = mem_dir / "USER.md"
                if not usr_path.exists():
                    continue
                file_chars = len(usr_path.read_text())
                pct = round(file_chars / USER_LIMIT * 100, 1)
                if pct > 80:
                    atomic_write(usr_path, content)
                    print(json.dumps({
                        "action": "compressed",
                        "path": str(usr_path),
                        "before_chars": file_chars,
                        "after_chars": len(content),
                    }))
                    return 0
            print(json.dumps({"action": "none", "reason": "no USER.md found above 80% threshold"}))
            return 0
        else:
            target_path = Path(target_path_str)
            if not target_path.parent.exists():
                print(json.dumps({"error": f"Parent directory does not exist: {target_path.parent}"}),
                      file=sys.stderr)
                return 1
            atomic_write(target_path, content)
            print(json.dumps({
                "action": "written",
                "path": str(target_path),
                "chars": len(content),
            }))
            return 0

    # Build list of dirs to check
    base = Path(args.base_dir)
    dirs_to_check: list[tuple[str, Path]] = [("default", base)]

    if not args.skip_profiles and PROFILES_DIR.exists():
        for pd in sorted(PROFILES_DIR.iterdir()):
            md = pd / "memories"
            if md.is_dir():
                dirs_to_check.append((pd.name, md))

    # Check all dirs
    results = [check_dir(d[1], d[0]) for d in dirs_to_check]

    # Output
    if args.json:
        print(json.dumps(results, indent=2, ensure_ascii=False))
    else:
        print(format_report(results))

    # Determine exit code
    if args.exit_code:
        for d in results:
            if not d["mem"]["healthy"] or not d["usr"]["healthy"]:
                return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
