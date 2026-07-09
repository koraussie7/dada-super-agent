---
name: usadisk-tv-pipeline
title: USADISK TV API Download Pipeline
description: Download Korean TV/drama content from tv.usadisk.com via GraphQL API. Uses JWT auth, 720p only, MP4 format from MinIO CDN.
version: 1.18.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [usadisk, korean-tv, video-pipeline, graphql]
    related_skills:
      - video-content-repurposing
---

# USADISK TV Download Pipeline

Decompiled from usadiskDownloaderV2.2.0.jar + Playwright network capture. Rebuilt as Python CLI tools.

## Platform

- **Website**: `tv.usadisk.com` (Next.js app, successor to `old.usadisk.com`)
- **API**: `POST https://api1.usadisk.com/graphql`
- **Auth**: JWT token from tv.usadisk.com login (`Authorization: Bearer {JWT}`)
- **CDN**: MinIO on `s1<NN>.usadisk.com:7027` (pre-signed URLs)
- **File Format**: MP4 (H.264) — **not** .ts

## Credentials

ID: `kooz` / PW: `1234`
JWT stored at `~/.usadisk_api_token.json`

## State & Data Files

| File | Purpose |
|---|---|
| `~/ott-project/data/pipeline225_state.json` | Main pipeline state — processed episodes per run (written on completion only; NOT crash-resilient) |
| `~/.hermes/data/dm_upload_state.json` | DM upload state — tracks `processed` (uploaded OK) and `failed` (upload failed) per file |
| `~/usadisk_pipeline_225_v3.py` | Pipeline v3 runner script — 5 categories, 720p filter, download → S3 → local delete |
| `~/usadisk_pipeline_225_v2.py` | Pipeline v2 (legacy, no longer in cron) — DOWNLOAD_DIR fixed 2026-06-14 from `~/usadisk_downloads` to `/mnt/usadisk-s3`. 14GB of local files were migrated to S3. |
| `~/usadisk_drama_download.py` | Drama-only HLS conversion pipeline (separate cron job, every 2h). Uses compound episode IDs like `TVN.프로그램명-에피소드` (not numeric). State not crash-resilient — written once at end of `main()`. |
| `~/ott-project/data/drama_state.json` | Drama HLS pipeline state — tracks processed episode IDs, program/channel/status per entry. Compound key format. Written only on clean completion. |

## Cron Jobs

| Name | Schedule | Function | Status |
|------|----------|----------|--------|
| `USADISK 225 Pipeline v3` | **every 4h** | ✅ **Active** — `usadisk_pipeline_225_v3.py` — 5 categories, 720p, download → S3 → local delete (MP4 only, no inline HLS) | ✅ Active |
| `USADISK Drama Download → HLS` | **every 2h** | ✅ **Active** — `usadisk_drama_download.py` — Drama-only (tvN/KBS Joy/XtvN/웹드라마), 720p, **inline HLS conversion** during download, HLS+MP4 → S3, local HLS copy to `/data/universe-videos/hls/` | ✅ Active (new, June 2026). **Run in background mode** — 600s foreground timeout insufficient for 2GB+ files with HLS. Use `terminal(background=true, notify_on_complete=true)`. |

## Downstream: Drama Shorts Pipeline

After download, the pipeline can generate YouTube Shorts from downloaded drama videos. Two scripts handle this:

### Scripts

| Script | Path | Function |
|--------|------|----------|
| Drama Shorts Generator | `/root/scripts/drama_shorts_generator.py` | Creates 7-10s vertical shorts from source video |
| YouTube Shorts Uploader | `/root/scripts/youtube_shorts_uploader.py` | Uploads to `@kpopinmyanmar` channel |

### Generator Usage

```bash
# Pipeline mode (process latest 3 downloads from DOWNLOAD_DIR)
python3 drama_shorts_generator.py --pipeline --shorts N

# Direct file processing (recommended when S3 mount is broken)
python3 drama_shorts_generator.py /path/to/video.mp4 --title "드라마명" --episode "E4" --genre 로맨스 --shorts 3

# List existing shorts
python3 drama_shorts_generator.py --list
```

### Known Quirks

- **`pipeline_mode()` ignores `--shorts` arg**: The function hardcodes `num_shorts=2` per video (line 866) and processes at most 3 newest MP4s from DOWNLOAD_DIR (line 860). The `--shorts 3` CLI flag is only used in the direct `process_video()` path.
- **Audio mix often fails**: BGM + narration mixing consistently produces `ffmpeg` errors, then falls back to silent video. This is cosmetic — the silent short is still uploaded and YouTube adds no audible issue for viewers.
- **ffmpeg timeout on large files**: Each ffmpeg operation has an internal 600s timeout. Processing a 1.8GB/5562s file for 3 shorts takes ~900s total. Always run with generous timeout (900s) or use `background=true, notify_on_complete=true`.
- **Temp files not cleaned on interrupt**: If the generator is killed mid-run, stale work dirs accumulate in `/tmp/shorts_work/` (e.g., `/tmp/shorts_work/<run_id>/`). Clean manually: `rm -rf /tmp/shorts_work/*`.
- **Output dir**: Generated shorts go to `/var/www/shorts/short_<title>_<run_id>_N.mp4`.

### Uploader Usage

```bash
# Batch upload (auto-detects unuploaded shorts)
python3 youtube_shorts_uploader.py --batch

# Single upload
python3 youtube_shorts_uploader.py /var/www/shorts/short_xxx.mp4 --title "드라마 숏츠"
```

### Pipeline Run References

| Date | Key Issues |
|------|-----------|
| 2026-06-15-a | `log()` crash fix; JTBC 뉴스룸 partial file mis-handled; 5 sequential runs needed for 14 items; 10 DM uploads |
| 2026-06-15 | Phantom FUSE mount files; `rclone cat` workaround; 스모킹건 shorts generation + upload |
| 2026-06-14 | VFS cache write-only; S3 backend 503 (disk full); 누난 shorts generation |
| `2026-06-16` | Drama HLS timeout + S3 mount bottleneck; compound episode IDs; background mode required |
| `2026-06-17` | 9/17 processed; timeout hit before 시사교양 (8 items); pipeline state file truncated mid-write; state file corruption fix applied |

See `references/drama-shorts-pipeline-run-2026-06-15.md` and `references/drama-shorts-pipeline-run-2026-06-14.md` for full run reports.

See `references/drama-pipeline-run-2026-06-16.md` for the latest drama run details (HLS timeout, S3 mount bottleneck, compound episode ID format).

See `references/2026-06-17-pipeline-v3-run.md` for this session's pipeline run (state file corruption fix, 시사교양 timeout, 9 DM uploads).

### Torrent-Based Drama Pipeline (separate from USADISK)

In addition to the USADISK API pipeline, a **torrent-based drama downloader** exists at `/root/scripts/drama_torrent_pipeline.py` — uses EZTV API + aria2c for searching and downloading Korean drama torrents directly to S3. All downloads go to `/mnt/usadisk-s3/dramas/downloads/`. See `references/torrent-drama-pipeline.md` for full usage, API details, and known issues.

**Key difference from USADISK pipeline:** The torrent pipeline is for public torrent sources (EZTV/Nyaa), not the USADISK GraphQL API. Use it for dramas not available on USADISK or when you want specific torrent releases.

### Upload Tracking

- **Uploaded log**: `~/.youtube/uploaded_log.json` — tracks each upload by `local_file` name, `video_id`, and YouTube URL.
- **State file**: `~/ott-project/data/youtube_upload_state.json` — tracks `last_run` and total count.
- **Dedup**: `get_unuploaded_shorts()` compares `short_*.mp4` files against `uploaded_log.json` `local_file` entries.
- **Rate limit**: Batch upload inserts 30s delay between uploads (max 5 per batch run).

### S3 VFS Cache Workaround

When the remote MinIO backend is down (503 / disk full / unreachable), files written to the fuse mount via `--vfs-cache-mode writes` exist in the local VFS cache but cannot be read through the mount (the mount tries to read from the remote, not the cache).

**Workaround for reading cached files directly:**

```bash
# List cached files
find /root/.cache/rclone/vfs/rustfs/usadisk-videos/ -name "*.mp4" -type f

# Process a cached file directly (bypasses mount)
python3 /root/scripts/drama_shorts_generator.py \
  /root/.cache/rclone/vfs/rustfs/usadisk-videos/<cached_file>.mp4 \
  --title "드라마명" --shorts 3
```

The VFS cache is at `/root/.cache/rclone/vfs/rustfs/` and stores raw MP4 files. Only files that were written to the mount but not yet uploaded to S3 live here. For files already on S3 (successfully synced), the mount reads from the remote and this workaround is unnecessary — use the normal mount path.

**Warning**: The VFS cache can fill disk quickly (observed 26GB+ when S3 is down for days). Cleanup procedure:

```bash
fusermount -uz /mnt/usadisk-s3
rm -rf /root/.cache/rclone/vfs/rustfs/*
rclone mount rustfs:usadisk-videos/ /mnt/usadisk-s3 --allow-other --daemon --dir-cache-time 10m --vfs-cache-mode writes --vfs-cache-max-size 2G --vfs-cache-max-age 60m --buffer-size 64M --timeout 60s --retries 3 --low-level-retries 3
```

## Pipeline v3 Flow

1. **Auth**: Load JWT from `~/.usadisk_api_token.json`
2. **Load state**: Read `pipeline225_state.json` — skip already-processed items
3. **Scrape 5 categories** (`드라마`, `예능`, `뉴스`, `시사교양`, `웹드라마`):
   - Fetch 50 items per category via GraphQL
   - Filter: 720p only, aired in last 48h, not yet in state
   - Limit ~3-5 per category for processing
4. **For each candidate**:
   a. Check if file already on S3 mount (`/mnt/usadisk-s3/`) → copy to `/data/universe-videos/` serving dir
   b. Else: Download via `curl` with pre-signed URL → DM upload (Dailymotion API) → if DM fails, S3 backup only
   c. After DM upload or S3 backup: copy file to `/data/universe-videos/`, delete local temp file
5. **Write state**: Append processed items to `pipeline225_state.json` + update `last_run` timestamp

## Dailymotion Upload

### DM API Auth

```
POST https://api.dailymotion.com/oauth/token
  client_id=218c6f92adb957144f34
  client_secret=e1f6924c62a84c25b3a9eae8f7b5da781595b71a
  username=buldak747@gmail.com
  password=Interpia_3337
  grant_type=password
```

Returns `access_token` + `refresh_token`. Token stored in session during pipeline run; refreshes on expiry.

### Upload Flow

1. Step 1: `POST /file/upload` → get upload URL
2. Step 2: Upload file to returned URL (multipart/form-data)
3. Step 3: `POST /videos` with `url=file_url&title=...&channel=...&published=true` → get DM video ID
4. Result: `https://www.dailymotion.com/video/{dm_id}`

### Rate Limit

Dailymotion enforces an upload rate limit. When hit, error is `You reached your upload rate limit, please slow down.` The pipeline currently skips further DM uploads when this fires but continues with S3 backup. There is no automatic retry after cooldown — failed uploads remain in `dm_upload_state.json` under the `failed` key and can be retried manually.

**Cooldown duration**: The rate limit can persist much longer than the commonly cited ~1 hour. Observed to remain active for **4+ hours** between consecutive pipeline runs (e.g., persisted from 02:49 UTC through 07:03 UTC run on 2026-06-13, and finally cleared ~12.5h later by the 19:39 UTC run). The cooldown resets each time a new upload is attempted while rate-limited — so hitting it repeatedly prolongs the window. Strategy: if DM upload fails with rate limit, stop all DM uploads for that run entirely (S3-only) and skip DM upload on the next 1-2 runs to let the cooldown fully drain. Plan uploads accordingly — batch them into a single run per cooldown period, or implement a retry queue with exponential backoff that checks `Retry-After` headers.

## Known Issues

- **`output_path.exists()` mistake partial files as complete (v3.0 bug)**: Line 605 `if output_path.exists():` treats ANY file on the S3 mount as a fully downloaded-and-uploaded item, regardless of size. A 19.9 MB partial curl download of JTBC 뉴스룸 (expected ~700 MB) was accepted as complete, copied to Universe serving dir, added to state, and never retried or DM-uploaded. **Fix pending**: add minimum size guard (e.g. `st_size >= 50 * 1024 * 1024`) or verify with `rclone ls` against the remote before treating as complete.
- **`log()` crash on empty call (v3.0 bug, PATCHED 2026-06-15)**: Lines 660, 667 called `log()` without a `msg` argument, triggering `TypeError: log() missing 1 required positional argument: 'msg'` after `save_state()` completed. The crash happens AFTER state is saved, so item tracking survives — only summary logging is lost. **Fix**: Replace `log()` with `log("")`. Both locations patched in 2026-06-15 run.
- **Remote S3 endpoint (Tailscale)**: The MinIO backend at `rustfs:` is configured to `http://100.116.169.93:9000` — a **Tailscale peer** (`buldak747@`). The script's `S3_BASE_URL` references `127.0.0.1:9000` which is stale — that only works if a local Docker MinIO container is running (it is not). For health checks and debugging, always use the rclone remote directly: `rclone ls rustfs:usadisk-videos/ --timeout 10s`. The `s3_healthy()` function in scripts uses the localhost URL which will always report failure when the remote MinIO is the only active backend.
- **DOWNLOAD_DIR patching workaround**: When S3 is down (503 / disk full / unreachable), the rclone fuse mount `/mnt/usadisk-s3` becomes a bottleneck because VFS cache tries to flush every write to the dead remote. Temporarily patch `DOWNLOAD_DIR` to `/root/usadisk_downloads` (local disk), run the download pipeline, then revert. This avoids the fuse mount overhead and makes downloads 2× faster. After the run, revert the patch so the script returns to its expected state. The state file tracks what was served locally so future runs won't re-download. See `references/drama-pipeline-run-2026-06-14.md` for the complete recovery flow.
- **DM upload rate limit (recurring)**: All consecutive DM uploads fail with rate limit after the first few. Pipeline correctly falls back to S3 backup but does NOT retry DM uploads later. Mitigations: (a) space out uploads with longer delays, (b) check rate limit headers before each upload, (c) queue failed uploads for retry after cooldown period.
- **Drama HLS transcode on S3 FUSE mount is I/O-bound**: The `usadisk_drama_download.py` script runs FFmpeg with `-c copy` to convert MP4 to HLS. Both input and output are on the rclone FUSE mount (`/mnt/usadisk-s3/`), which reads at only 5-7 MB/s. A 1.28GB drama episode takes >8 minutes for HLS conversion alone (CPU at 4-6%, I/O wait ~95%). Workaround: copy MP4 to local `/tmp/`, run FFmpeg locally, then upload HLS result to S3. See `references/drama-pipeline-run-2026-06-16.md`.
- **Drama state uses compound episode IDs**: Unlike the v3 pipeline (which uses numeric `ep.get("index")` IDs), the drama download script uses compound keys like `TVN.프로그램명-에피소드번호` (e.g., `TVN.벌거벗은세계사-259`). State recovery entries must use the exact key format returned by the API — numeric IDs won't match.
- **Drama download requires background mode**: Drama episodes are 1-2GB each plus HLS conversion. The 600s foreground timeout is insufficient for even one episode. Always run via `terminal(background=true, notify_on_complete=true, timeout=3600)`. Max 2 episodes per run within practical time.
- **600s pipeline timeout**: The Hermes terminal default timeout (600s = 10 min) can kill the pipeline mid-download for large files >1GB over slow CDN connections (e.g., KBS 뉴스광장 at ~2.3GB). Pipeline runs via cron should either (a) use per-file timeouts, (b) run in background mode with notify_on_complete, or (c) increase the terminal timeout. Current workaround: run via `terminal(timeout=900)` or `background=true`.

  **Sequential-run pattern required for large batches**: With 5+ candidates and large files (700MB–2.4GB), a single 600s run can only complete 1–3 items. The script's state-agnostic design (state written only on clean completion) means partial runs lose item-tracking — but the files survive on the FUSE mount so subsequent runs find them via `output_path.exists()` and skip redownload. A batch of 9+ items typically requires 5–9 sequential foreground runs, cleaning partials between each. See `references/2026-06-15-pipeline-v3-run.md` for a concrete example.

  **Shadow file survival**: Because `curl` writes directly to the rclone mount point (`/mnt/usadisk-s3/`), even a pipeline killed mid-download often leaves the file intact on S3 if curl itself finished before the timeout fired. The next pipeline run then finds the file on S3 and skips it correctly. This makes the timeout less catastrophic than it appears — the only operations lost are the DM upload, Universe copy, and HLS trigger. To recover: manually copy from S3 mount to `/data/universe-videos/` and trigger HLS transcode.

  **⚠️ Partial files from timed-out curl also survive and are treated as complete**: The `output_path.exists()` check on the next run accepts ANY file size. A 19.9 MB partial is treated identically to a fully downloaded 800 MB file — copied to Universe, added to state, never retried. Always clean partial files between runs (see below).

  **Cleanup step between runs**: Delete the partial file that was being written when timeout hit:
  ```bash
  rm -f /mnt/usadisk-s3/MBN_뉴스센터*.mp4  # or the specific file
  ```
  Check what was being downloaded from the previous run's last visible line.

  **S3 FUSE mount I/O error on local copy**: `shutil.copy2()` from `/mnt/usadisk-s3/` to `/data/universe-videos/` (the `copy_to_local_video_dir()` function) consistently fails with `[Errno 5] Input/output error` for files on the rclone FUSE mount, especially when the remote MinIO endpoint is slow or the VFS write cache is contended. The `cp` syscall goes through the FUSE layer and fails on large reads when the remote times out. **Workaround**: use `rclone copy` directly from the remote (bypassing FUSE) for the Universe copy step: `rclone copy rustfs:usadisk-videos/<file> /data/universe-videos/`. This failure is non-critical — the file remains on S3 and can be served from there, but the Universe serving directory and HLS trigger are skipped. The pipeline should log this as a warning rather than erroring out.
- **State not crash-resilient**: `pipeline225_state.json` only writes processed entries on clean completion. If killed mid-run (timeout, crash), state reflects only the *previous* run, causing potential re-processing of already-handled items on the next execution. Consider incremental state writes per-file.
- **DM upload token expiry**: The DM upload flow occasionally gets stuck with expired tokens. Run `python3 ~/ott-project/scripts/dm_refresh_token.py` to manually refresh.
- **S3 mount lag**: rclone mount can lag behind actual S3 state. Use `rclone ls rustfs:usadisk-videos/` to force a remote check instead of relying on the mount.
- **S3 mount slow for bulk file ops**: `mv` or `cp` via the FUSE mount (`/mnt/usadisk-s3/`) is extremely slow — the mount expects network round-trips per operation. For bulk local-to-S3 transfers, use `rclone copy` directly against the remote (e.g., `rclone copy ~/usadisk_downloads/. rustfs:usadisk-videos/`) which streams directly to MinIO without FUSE overhead. The mount is fine for single-file writes from pipeline scripts, but batch migrations should bypass it.

## Pipeline v3 Script Details

### Script location

`/root/usadisk_pipeline_225_v3.py`

### Key config

```python
API_BASE = "https://api1.usadisk.com"
DOWNLOAD_DIR = "/mnt/usadisk-s3"           # rclone mount point
S3_REMOTE = "rustfs:usadisk-videos"        # MinIO bucket
S3_BASE_URL = "http://127.0.0.1:9000/usadisk-videos"
LOCAL_VIDEO_DIR = "/data/universe-videos"   # serving directory
DM_UPLOAD_ENABLED = True
```

### Per-category limits

| Category | Max per run |
|----------|:-----------:|
| 드라마 | 1 |
| 예능 | 5 |
| 뉴스 | 5 |
| 시사교양 | 5 |
| 웹드라마 | 3 |

**Note**: Script caps at 5 per category via `cat_eps[:5]` slice for all categories. The effective limit varies by category because the keyword-based search may return fewer results. 시사교양 was historically 3 but was raised to 5 (matching the slice) in the current v3 script.

## Recovery Procedures

### 1. DM token expired mid-upload

Check `dm_upload_state.json` `failed` entries. If error is `The access token has expired.`, the token needs refresh:

```bash
python3 ~/ott-project/scripts/dm_refresh_token.py
```

Then manually retry failed uploads. The pipeline's DM upload uses OAuth password grant, so a fresh token is obtained each pipeline run — this issue mainly affects the dedicated DM upload script.

### 2. State file corruption

If `pipeline225_state.json` gets out of sync:

```bash
# Backup current state
cp ~/ott-project/data/pipeline225_state.json ~/ott-project/data/pipeline225_state.json.bak

# Manually edit to remove entries that need reprocessing
# Or delete the file entirely (pipeline will start fresh)
```

### 3. State file corruption after timeout kill

When the pipeline is killed mid-run (600s Hermes terminal timeout), `pipeline225_state.json` can be left **truncated** — the JSON ends mid-statement with an incomplete entry because `save_state()` was interrupted mid-write. The next pipeline run will fail to parse the state file and may either crash or re-process all prior items.

**Recovery:**

```bash
# Check if state file is valid JSON
python3 -c "import json; json.load(open('~/ott-project/data/pipeline225_state.json'))"

# Fix truncated file — find the last complete entry and close the JSON
python3 << 'EOF'
import json, os

state_file = os.path.expanduser("~/ott-project/data/pipeline225_state.json")
with open(state_file, 'r') as f:
    content = f.read()

# Find last complete entry boundary and close properly
lines = content.split('\n')
# Remove the last broken line, close the JSON
fixed = '\n'.join(lines[:-1]) + '\n  }\n}\n'
with open(state_file, 'w') as f:
    f.write(fixed)
print("Fixed truncated pipeline state file")
EOF
```

**Reliable source-of-truth for completed uploads:** When pipeline state is corrupt, Dailymotion upload state at `~/.hermes/data/dm_upload_state.json` is **always intact** because each DM upload is recorded atomically before proceeding. Use it to count what was actually successfully uploaded:

```bash
python3 -c "
import json
with open('$HOME/.hermes/data/dm_upload_state.json') as f:
    dm = json.load(f)
today = [k for k, v in dm.get('processed',{}).items() if v.get('registered_at','').startswith('2026-06-17')]
print(f'Today DM uploads: {len(today)}')
"
```

### 4. Rclone mount not responding

```bash
# Check mount status
mount | grep usadisk-s3

# Re-mount if needed
fusermount -uz /mnt/usadisk-s3
rclone mount rustfs:usadisk-videos/ /mnt/usadisk-s3 --allow-other --daemon ...
```

## Troubleshooting

| Symptom | Likely Cause | Fix |
|---------|-------------|-----|
| `401 Unauthorized` on GraphQL | JWT expired | Re-login at tv.usadisk.com, save new token |
| `The url parameter is not reachable` | CDN pre-signed URL expired | Re-fetch episode detail to get fresh URL |
| DM upload shows `access token expired` | OAuth token stale | Pipeline auto-refreshes on password grant; check `dm_refresh_token.py` |
| `You reached your upload rate limit` | DM rate limit hit | Wait several hours for cooldown (observed 4h+), retry via DM upload script |
| Pipeline times out at 600s | Large file download >10 min | Run with `terminal(timeout=900)` or split download into background task |
| Pipeline re-processes already-done items | State not written before crash | Incremental state write fix needed in v3.1 |
| `[Errno 5] Input/output error` on `copy_to_local_video_dir()` | rclone FUSE mount slow/timing out on `shutil.copy2` | Use `rclone copy` directly from remote instead of FUSE cp |
| Pipeline finds 14+ candidates but only processes 3 per run | Large-file curl downloads consume entire 600s budget | Increase terminal timeout or run with `background=true, notify_on_complete=true` |
| Space low on `/` | Leftover `.mp4` in `~/usadisk_downloads/` (v2 pre-fix) | `rm ~/usadisk_downloads/*.mp4` (if S3 confirmed — v2 DOWNLOAD_DIR fixed Jun 14, no longer saves locally) |
| **S3 mount shows phantom files** — `ls /mnt/usadisk-s3/` lists MP4s but read/ffprobe gives `Input/output error` and `rclone ls` confirms they don't exist on the remote | rclone FUSE VFS directory cache is stale — the mount cached a directory listing that's out of sync with the actual S3 bucket. Files may have been deleted, never uploaded, or the remote listing changed. | Use `rclone ls rustfs:usadisk-videos/ --include "*.mp4"` to get the **true** file list. For processing, copy real files locally via `rclone cat <remote>:<file> > /tmp/input/<file>` and run the shorts generator against the local copy. Phantom files don't need explicit cleanup — they vanish on remount. |

## DM Account Management

### Create New DM Account

1. Generate disposable email via Mailgun: `dmXYZ@yourdomain.com`
2. Sign up at `https://www.dailymotion.com/signup`
3. Mailgun forwards verification to webhook → saved to `/var/log/mailgun-emails/`
4. Check email file for 6-digit verification code
5. Enter code on DM signup page to verify

### Email Watcher

Cron job (`every 1m`, `no_agent=True`) polls `/var/log/mailgun-emails/` for new DM verification emails. Script: `~/.hermes/scripts/dm_email_watcher.py`

## DM Token Management

### Token Expiry Detection

Check `dm_upload_state.json` → `failed` entries with `last_error: 'The access token has expired.'`

### Refresh

```bash
python3 ~/ott-project/scripts/dm_refresh_token.py
```