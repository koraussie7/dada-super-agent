# LoopMasterWorker — Data Sources & Connection Reference

## Overview

The LoopMasterWorker runs on the "p2p" server (185.55.240.110, a.k.a. "110 server").
It's a Python daemon (`/root/loop-master-worker.py`) managed via systemd, PID 788
(since ~Jun 20, 2026). Its job: download Kpop/TikTok videos, manage loop files,
generate metadata, and report status.

## SSH Connection

| Host alias | IP/Port | Status | Notes |
|------------|---------|--------|-------|
| `p2p`      | 100.116.169.93:2222 (Tailscale) | ❌ Connection refused | Tailscale may be down or the port changed |
| `110-pub`  | 185.55.240.110:22 (public IP) | ✅ Works | Use this one |

**~/.ssh/config** entries that are relevant:
```
Host 110-pub
    HostName 185.55.240.110
    Port 22
    User root
    IdentityFile /root/.ssh/id_ed25519
    StrictHostKeyChecking accept-new
```

**Connection tip:** If `p2p` alias fails, always try `110-pub` before giving up.
The Tailscale overlay network (100.x.x.x) may be temporarily unreachable while
the public IP works fine.

## Status / Dashboard Data

The primary data source is a JSON status file written by the worker process:

```
ssh 110-pub "cat /var/www/loop-master-worker/status.json"
```

Contents:
```json
{
  "worker": { "name": "loop-master-worker", "hostname": "p2p", "status": "running",
              "uptime": "419h 27m", "heartbeat": "2026-07-07T17:26:40Z" },
  "loops": { "total_files": 75, "total_size_mb": 667.3,
             "directories": { "tiktok": 12, "storage": 63 } },
  "downloads": { "status": "failed", "last_download": "never", "today": 0, "total": 0 },
  "imports": { "status": "idle", "last_import": "never", "total": 0 },
  "metadata": { "count": 0, "last_generated": "2026-07-06T04:08:38Z" },
  "system": { "disk_usage_percent": 77, "disk_free_gb": 27.0 },
  "health": { "score": 90, "issues": ["📎 Disk usage high: 77%"] },
  "tasks": { "completed": 1, "failed": 68556, "current": null },
  "timestamp": "2026-07-07T17:26:40Z"
}
```

This file auto-updates via the worker's heartbeat loop (every 60 seconds by
default). The local `/root/loop-master-worker.json` is a stale copy fetched
from this remote path.

## Data Interpretation Notes

### File Count Discrepancy

`find /root/loops/storage -type f | wc -l` returns **126**, but `status.json`
reports **63 storage files**. Reason: the status file counts only `.mp4` video
files, while `find` counts **both** `.mp4` video files AND `.mp4.meta` metadata
companion files (63 + 63 = 126). The `total_files: 75` = 12 tiktok/ + 63 storage/.

When verifying, count `.mp4` specifically:
```bash
ssh 110-pub "find /root/loops/storage -name '*.mp4' | wc -l"
```

### The 68K Failed Tasks Stalemate

- `tasks.failed` climbs at ~2-3/min in a retry loop: the download pipeline calls
  `tikwm.com` API, gets rate-limited or errors, increments the counter, retries.
- `tasks.completed` stuck at 1 (the metadata generation that ran once on Jul 6
  and discovered 63 files).
- The pipeline has **never** completed a download (`last_download: "never"`,
  `total: 0` after 400+ hours).
- **Root cause hypothesis:** `tikwm.com` rate-limits or blocks requests from this
  server IP. Downloads always fail, retries compound the counter.

### Worker Process

```
PID 788  /usr/bin/python3 /root/loop-master-worker.py
Started Jun 20 (17+ days of uptime)
Systemd: active
CPU time: ~10 hours total over 17 days (very light)
```

Logs at `/var/log/loop-master-worker/worker.log` show:
- 🟢 HB every 60s — heartbeat with score, files, disk, downloads
- 📊 Download check every 5min — "63 files in storage | OK"
- 📂 Scan periodically — "Files=75 | Size=667MB | Disk=77%"
- No error/warning lines — the pipeline is failing silently (retries without
  logging the failure reason to the worker log; the error is in the task counter)

### Download Script

Located at `/root/download_kpop.py` on the remote host. It:
1. POSTs to `https://www.tikwm.com/api/feed/search` with keywords="kpop", count=5
2. Extracts video IDs from the response
3. POSTs each video ID to `https://www.tikwm.com/api/` for download
4. Saves to `/root/loops/tiktok/`

The script has no output capturing or error handling beyond an early `exit(1)` —
stderr from failed API calls is invisible in the worker log. This is why the
failure count climbs silently.

## Common Data Collection Flow

```
1. Pre-run SSH check: OK [SSH]: loop-master-worker | running | uptime=419h 27m
2. Agent SSHes to 110-pub:
   - cat /var/www/loop-master-worker/status.json  → current dashboard data
   - df -h /                                       → disk usage
   - find /root/loops/storage -name '*.mp4' | wc -l → verify file count
   - ps aux | grep loop-master                     → verify PID alive
3. Agent compares with previous run's report
4. Agent produces delta table + issue report
```

## Pitfalls

- **Never assume `p2p` alias works.** Always try `110-pub` when Tailscale is unreachable.
- **Don't directly trust `find -type f` counts** without accounting for companion
  `.meta` files. The dashboard counts videos only.
- **The status JSON on remote and local may differ by a few seconds.** The worker
  writes every 60s; the remote file is authoritative, the local copy may lag.
- **Disk was 28 GB free at 16:19 UTC, 27 GB at 17:26 UTC** — the 1 GB drop in ~1h
  was likely normal df rounding variance (117 GB × 0.77 ≈ 27 GB). Don't flag
  single-step 1 GB changes as anomalous without trend data.
- **Worker logs show no errors but 68K failures** — the error is in the task
  counter, not the log output. Don't trust "no errors in logs" as equivalent to
  "no problems."
