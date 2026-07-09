#!/usr/bin/env python3
"""Memory Backup Script — reads Hermes agent memory files and writes dashboard data."""

import json, os, time
from pathlib import Path

HERMES_DIR = Path("/root/.hermes/profiles/agent-1/memories")
MEMORY_FILE = HERMES_DIR / "MEMORY.md"
USER_FILE = HERMES_DIR / "USER.md"
BACKUP_DIR = Path("/var/www/privseai/puter-apps/progress-dashboard")
MEMORY_LIMIT = 1375  # approx char limit per memory slot

# Read files
memory_content = ""
user_content = ""
memory_size = 0
user_size = 0

if MEMORY_FILE.exists():
    memory_content = MEMORY_FILE.read_text()
    memory_size = MEMORY_FILE.stat().st_size

if USER_FILE.exists():
    user_content = USER_FILE.read_text()
    user_size = USER_FILE.stat().st_size

memory_chars = len(memory_content)
user_chars = len(user_content)
total_chars = memory_chars + user_chars
total_limit = MEMORY_LIMIT * 2
usage_pct = int(total_chars * 100 / total_limit)

memory_entries = memory_content.count("§")
user_entries = user_content.count("§")

# Last backup time
backup_file = BACKUP_DIR / "memory-backup.json"
last_backup = "never"
backup_ts = 0
if backup_file.exists():
    backup_ts = int(backup_file.stat().st_mtime)
    last_backup = time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime(backup_ts))

# Save memory backup
backup_data = {
    "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    "memory_content": memory_content,
    "user_content": user_content,
}
BACKUP_DIR.mkdir(parents=True, exist_ok=True)
backup_file.write_text(json.dumps(backup_data, indent=2, ensure_ascii=False))

# Save memory-status.json for dashboard
status = {
    "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    "memory": {
        "path": str(MEMORY_FILE),
        "size_bytes": memory_size,
        "chars": memory_chars,
        "entries": memory_entries,
        "usage_pct": usage_pct,
    },
    "user": {
        "path": str(USER_FILE),
        "size_bytes": user_size,
        "chars": user_chars,
        "entries": user_entries,
    },
    "summary": {
        "total_chars": total_chars,
        "total_limit": total_limit,
        "usage_pct": usage_pct,
        "last_backup": last_backup,
    },
    "preview": {
        "memory": memory_content[:200],
        "user": user_content[:200],
    }
}

(BACKUP_DIR / "memory-status.json").write_text(json.dumps(status, indent=2, ensure_ascii=False))

# Also update data.json with memory section
data_json_path = BACKUP_DIR / "data.json"
if data_json_path.exists():
    try:
        data = json.loads(data_json_path.read_text())
    except:
        data = {}
    data["memory"] = {
        "usage_pct": usage_pct,
        "total_chars": total_chars,
        "total_limit": total_limit,
        "entries": memory_entries + user_entries,
        "last_backup": last_backup,
        "updated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    data_json_path.write_text(json.dumps(data, indent=2, ensure_ascii=False))

print(f"MEMORY_BACKUP_OK|usage={usage_pct}%|chars={total_chars}/{total_limit}")
