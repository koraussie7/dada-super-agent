# LoopMasterWorker: Loops/TikTok File Operations Worker Specialization

## Overview

LoopMasterWorker is a specialized background worker for managing TikTok/K-pop video file operations on a remote server. It extends the base `background-service-worker` pattern with file monitoring, auto-download, metadata generation, import management, and cleanup.

## What It Monitors

### File Monitoring (every 10 min)
| Check | What It Finds |
|-------|--------------|
| File Count | Total `.mp4` files in `/root/loops/tiktok/` and `/root/loops/storage/app/public/tiktok/` |
| Total Size | Cumulative size of all video files |
| Metadata Presence | Checks if each storage file has a `.meta` JSON companion |
| Disk Space | Usage percentage and free GB |

### Auto-Download (every 5 min)
- **Trigger**: When storage directory has <50 `.mp4` files
- **Action**: Runs `download_kpop_tiktok.py` (discovers top ~120 K-pop TikTok videos), then `gen_metadata.py` (generates metadata JSON)
- **Status**: Tracks `download_status` (idle/running/completed/failed), `downloads_today`, `download_total`

### Cleanup (every 1 hour)
- **Age threshold**: 7 days
- **Action**: Removes `.mp4` and `.meta` files older than 7 days from storage directory
- **Logging**: Reports `removed count` + `freed bytes`

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/status` | GET | Full worker status JSON |
| `/health` | GET | Simple health check |
| `/scan` | GET | Trigger on-demand file scan + health check |
| `/task/download` | POST | Run `download_kpop.py` (small batch) |
| `/task/download-tiktok` | POST | Run `download_kpop_tiktok.py` (large batch) |
| `/task/metadata` | POST | Run `gen_metadata.py` |
| `/task/import` | POST | Run `import_videos.php` |
| `/task/cleanup` | POST | Run cleanup (remove files >7 days old) |
| `/task/scan` | POST | Run scan + health check |

Port: **9879**

## Deployment

LoopMasterWorker is designed to be deployed to a **remote server** (e.g., 185.55.240.110 — "110 server") using paramiko SFTP. See the "Remote Deployment (via Paramiko)" section in the base SKILL.md.

### Target Server Profile
- **Hostname**: p2p
- **OS**: Ubuntu 22.04 (5.15.0-176-generic)
- **Projects**: Laravel web app (Kowinsblue 3PL) at `/root/loops/`
- **Key Services**: nginx, php8.1-fpm, mariadb, docker, postgres
- **Videos**: TikTok kpop shorts stored in `storage/app/public/tiktok/`

## Managed Scripts

| Script | Location | Purpose |
|--------|----------|---------|
| `download_kpop.py` | `/root/download_kpop.py` | Small K-pop download (5 videos via tikwm.com API) |
| `download_kpop_tiktok.py` | `/root/download_kpop_tiktok.py` | Large batch (top 120 videos by views across 25 search terms) |
| `gen_metadata.py` | `/root/gen_metadata.py` | Generate `.meta` JSON files (title, views, likes, author, duration) |
| `import_videos.php` | `/root/loops-import/import_videos.php` | PHP import script for Laravel app |

## Directory Structure

```
/root/
├── loops/                          # Laravel project (Kowinsblue 3PL)
│   ├── tiktok/                     # Direct kpop downloads (root-level)
│   ├── storage/app/public/tiktok/  # TikTok bulk downloads (with .meta files)
│   └── ...
├── loops-import/                   # PHP import scripts
│   ├── import_videos.php
│   ├── upload.sh
│   └── done/                       # Processed files
├── download_kpop.py
├── download_kpop_tiktok.py
├── gen_metadata.py
└── loop-master-worker.py           # The worker script
```

## Dashboard

The dashboard HTML lives at `/var/www/loop-master-worker/index.html` with auto-refresh every 30s via `/status` API fetch. Shows:
- Worker status + uptime + version
- Total files / size / per-directory counts
- Disk usage % + free space
- Health score + issues
- Download status + last download time

## Pitfalls (Specific to LoopMasterWorker)

- **`/root/loops` is actually a Laravel project** — not a flat video directory. The video files are in subdirectories (`tiktok/`, `storage/app/public/tiktok/`). Don't treat `/root/loops` itself as a video dump.
- **tikwm.com API rate limits** — The download scripts add `0.3s + random*0.2s` delay between requests. Running too frequently will get rate-limited.
- **Metadata scripts use same API** — `gen_metadata.py` calls the same tikwm.com API with the same rate limiting pattern.
- **Disk space management** — With 77% disk usage and 667MB of video files, cleanup is essential. The 7-day cleanup threshold may need adjustment based on available space.
- **import_videos.php requires Laravel context** — Must be run from the `/root/loops/` directory (with proper `cwd` in subprocess) or the Laravel bootstrap won't load.
- **systemd journalctl is empty — worker logs to file, not journald** — The worker writes logs to `/var/log/loop-master-worker/worker.log` via Python's `logging.FileHandler`, NOT to stdout/stderr that systemd captures. Running `journalctl -u loop-master-worker` returns "No entries" even when the service is fine. Always read the log file directly:
  ```bash
  # ✅ Correct — shows real logs
  tail -f /var/log/loop-master-worker/worker.log
  grep -i error /var/log/loop-master-worker/worker.log | tail -20

  # ❌ Misleading — always empty
  journalctl -u loop-master-worker
  systemctl status loop-master-worker  # shows unit status but NO log lines
  ```
  The systemd service omits `StandardOutput=` and `StandardError=`, so journald captures nothing. This is a deliberate design choice (Python self-manages its log file) but a diagnostic trap: empty journalctl ≠ stopped service.
- **Download auto-trigger threshold creates a stall trap** — The worker auto-downloads only when storage has <50 `.mp4` files. If storage has ≥50 files (even stale/never-processed ones), the pipeline never triggers. Combined with `download_status: "failed"` as the default, this creates a stall with no path to recovery. Fixes: manually `POST /task/download-tiktok` on port 9879, reduce the threshold, or clear storage files below 50.
- **`download_status` defaults to `"failed"`, not `"idle"`** — `MasterState.__init__()` sets `self.download_status = "failed"`, so the dashboard shows `status: failed` even though no download was ever attempted. Check `downloads.last_download` — if it says `"never"`, the `failed` status is the misleading default, not a real failure.
