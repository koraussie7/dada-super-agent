# Memory Backup & Monitoring (Dashboard Panel)

## Overview
Hermes agent memory (`USER.md` + `MEMORY.md` in `/root/.hermes/profiles/agent-1/memories/`) is backed up to the progress dashboard every 30 minutes, where a Memory Status panel displays usage at-a-glance.

## Architecture
```
Cron job (every 30m)
  └── memory-backup.py (no_agent=true)
        ├── Reads USER.md + MEMORY.md
        ├── Saves /dashboard/memory-backup.json (full content snapshot)
        ├── Saves /dashboard/memory-status.json (metadata: usage%, char count, entries)
        └── Updates /dashboard/data.json (adds "memory" section for dashboard)
```

## Files
| File | Purpose |
|------|---------|
| `~/.hermes/scripts/memory-backup.py` | Python script: reads memory files, writes JSON to dashboard dir |
| `/dashboard/memory-backup.json` | Full memory contents backup |
| `/dashboard/memory-status.json` | Metadata (usage %, char count, entries count) |

## Dashboard Panel
The dashboard at `https://privseai.com/dashboard/` shows a **🧠 Memory Status** card with: usage %, chars used/limit, entries count, last backup time. Bar is green (<50%), yellow (50-70%), or red (>70%).

## Cron Jobs
| Job | Schedule | Purpose |
|-----|----------|---------|
| `memory-backup-dashboard` | every 30m | memory-backup.py — no_agent=true, silent (deliver: local) |
| `memory-auto-purge` | every 10m | If memory >60%, saves to Obsidian vault then clears |

## Pitfalls
- Memory limit is ~1375 chars per store (USER.md + MEMORY.md); the script assumes 2750 total.
- cron no_agent=true scripts deliver stdout if non-empty; set deliver: local to avoid spamming the user.
