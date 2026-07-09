# LoopMasterWorker — Reference Implementation

Deployed on server `185.55.240.110` (hostname: `p2p`) on 2026-05-17.

## Purpose
Monitors and manages TikTok/K-pop loop video files in `/root/loops/`. Handles:
- File monitoring (scan directories, count files, measure sizes)
- Auto-download (runs `download_kpop_tiktok.py` when storage < 50 files)
- Metadata generation (view counts, likes, author info)
- Import management (PHP import script)
- Periodic cleanup (removes files older than 7 days)
- Health scoring + issue reporting

## Key Files
| Path | Purpose |
|------|---------|
| `/root/loop-master-worker.py` | Main script |
| `/etc/systemd/system/loop-master-worker.service` | Systemd unit |
| `/var/log/loop-master-worker/worker.log` | Logs |
| `/var/www/loop-master-worker/status.json` | Dashboard status |

## API Endpoints
```
GET  http://127.0.0.1:9879/            → {"status":"ok","worker":"loop-master-worker"}
GET  http://127.0.0.1:9879/health      → same as /
GET  http://127.0.0.1:9879/status      → full status JSON
GET  http://127.0.0.1:9879/scan        → scan files + return summary
POST /task/download                     → run download_kpop.py
POST /task/download-tiktok              → run download_kpop_tiktok.py
POST /task/metadata                     → run gen_metadata.py
POST /task/import                       → run import_videos.php
POST /task/cleanup                      → delete files older than 7 days
POST /task/scan                         → scan files
```

## Dashboard Integration

The main server reads LoopMasterWorker status via a periodic Python script (`/root/.hermes/scripts/fetch-loop-worker.py`). The script uses a **two-tier fallback**:

1. **S3 fetch** — tries `GET https://danang-hermes-data.s3.amazonaws.com/loop-master-worker.json` (for when the worker publishes directly to S3)
2. **SSH fallback** — if S3 fails, runs `ssh root@185.55.240.110 cat /var/www/loop-master-worker/status.json` via `subprocess.run()` (reads the worker's local status file directly, not via the HTTP API)
3. **Hard fallback** — if both fail, writes a synthetic `{"worker": {"status": "unreachable"}}` JSON so the dashboard always has data

```python
# /root/.hermes/scripts/fetch-loop-worker.py — actual implementation
import json, sys, subprocess, requests
from pathlib import Path

DASHBOARD_DIR = Path("/var/www/privseai/puter-apps/progress-dashboard")
PUBLIC_S3_URL = "https://danang-hermes-data.s3.amazonaws.com/loop-master-worker.json"
SSH_HOST = "root@185.55.240.110"
SSH_STATUS_FILE = "/var/www/loop-master-worker/status.json"

# Tier 1: try S3
try:
    resp = requests.get(PUBLIC_S3_URL, timeout=10)
    resp.raise_for_status()
    data = resp.json()           # valid JSON from S3
except Exception:
    # Tier 2: SSH fallback — reads status file, not API
    result = subprocess.run(["ssh", SSH_HOST, "cat", SSH_STATUS_FILE],
                            capture_output=True, text=True, timeout=15)
    if result.returncode == 0:
        data = json.loads(result.stdout.strip())
    else:
        data = {"worker": {"name": "loop-master-worker", "status": "unreachable"},
                "health": {"score": 0, "issues": ["All fetch methods failed (S3 + SSH)"]}}

(DASHBOARD_DIR / "loop-master-worker.json").write_text(json.dumps(data, indent=2))
```

## Cron Schedule
Set via Hermes cronjob (`deliver=local`):
- Runs every 5 minutes
- Fetches status via SSH + writes to dashboard JSON

## 110 Server Details
- Hostname: `p2p`
- IP: `185.55.240.110` 
- OS: Ubuntu 5.15.0-176-generic
- Disk: 117G total, 76% used
- Domain: `3pl.kowinsblue.com` (Laravel app)
- Access: SSH via `/root/.ssh/id_ed25519` key from main server
