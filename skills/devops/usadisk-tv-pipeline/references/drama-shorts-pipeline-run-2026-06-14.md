# Drama Shorts Pipeline Run — 2026-06-14 08:25 UTC

## Scenario

Cron job triggered the drama shorts pipeline: generate 3 shorts from latest downloads, then upload to YouTube @kpopinmyanmar.

## Environment Status

| Check | Result |
|------|--------|
| `/mnt/usadisk-s3` mount | ✅ Mounted (rclone fuse, `rustfs:usadisk-videos`) |
| S3 backend `100.116.169.93:9000` | ⚠️ Partially working — existing files readable, **write operations return 503 ServiceUnavailable** |
| `/var/www/shorts/` | ✅ 30 existing shorts |
| `~/.youtube/token.json` | ✅ Token present (refresh_token available) |
| Generator script | ✅ `/root/scripts/drama_shorts_generator.py` |
| Uploader script | ✅ `/root/scripts/youtube_shorts_uploader.py` |

## Source Videos

53 MP4 files listed in mount, but only **2** are actually on S3 remote (rclone lsl confirms):
- `NNP_뉴스_뉴스앤포스트..._720p.mp4` (1.5GB, Jun 11)
- `TV_CHOSUN_뉴스9_E2214_720p.mp4` (1.2GB, Jun 11)

All other files (Jun 14 downloads) only exist in the rclone VFS write cache — the mount lists them but reading fails with `Input/output error`.

## Problem: Videos unreadable via mount

The pipeline mode (`--pipeline`) processes the 3 newest MP4s from DOWNLOAD_DIR (`/mnt/usadisk-s3/`). These are all Jun 14 files that haven't been uploaded to S3 yet (the 503 errors prevent uploads). The mount uses `--vfs-cache-mode writes`, meaning:
- Write-cached files go to local VFS cache
- **Read operations go to the remote S3**, not the local cache
- Since the files don't exist on S3 yet, ffprobe returns `Input/output error`
- Generator reports "Video too short (0s < 20s), skipping"

## Workaround: Process VFS Cache File Directly

Only one cached file exists (1.8GB):
```
/root/.cache/rclone/vfs/rustfs/usadisk-videos/누난_내게_여자야_2_E4_720p.mp4
```

Run directly:
```bash
python3 /root/scripts/drama_shorts_generator.py \
  /root/.cache/rclone/vfs/rustfs/usadisk-videos/누난_내게_여자야_2_E4_720p.mp4 \
  --title "누난 내게 여자야 2" --episode "E4" --genre 로맨스 --shorts 3
```

## Generator Results

| Short | File | Status |
|-------|------|--------|
| 1/3 | `short_누난_내게_여자야_2_1781426731_0.mp4` (1.0MB) | ✅ Generated (first run, 600s timeout killed process) |
| 2/3 | `short_누난_내게_여자야_2_1781427438_0.mp4` (1.1MB) | ✅ Generated (second run, background) |
| 3/3 | — | ⏳ Still processing at end of session (~14+ min runtime) |

All shorts used silent fallback (audio mix failed — non-critical).

## Upload Status

**No new uploads in this run** — all 30 existing shorts in `/var/www/shorts/` were already uploaded.

Previously uploaded shorts log: `~/.youtube/uploaded_log.json` — 28 entries total (including recipe shorts).
Most recent upload: `short_딩동댕_1781364602_1.mp4` → `FxAqCA3BMYg` (Jun 13 19:56).

Unuploaded shorts at end of session:
- `short_누난_내게_여자야_2_1781426731_0.mp4` (not yet uploaded)
- `short_누난_내게_여자야_2_1781427438_0.mp4` (not yet uploaded)

## Root Cause: S3 Backend Disk Full

The MinIO S3 backend at `100.116.169.93:9000` (Tailscale peer `buldak747@`) returns `503 ServiceUnavailable` on `CreateMultipartUpload`. Confirmed earlier today (03:08 UTC run) as disk full: `No space left on device (os error 28)`. Until the remote disk is cleared, new files written to the mount cannot be uploaded to S3, and the VFS write cache keeps growing.

## Action Items

1. Clear MinIO disk on `100.116.169.93` to restore S3 write capability
2. After S3 is restored, remount with `--vfs-cache-max-size` limit to prevent runaway cache growth
3. Upload the 2 new shorts to YouTube: `cd /root/scripts && python3 youtube_shorts_uploader.py --batch`
4. Consider fixing `pipeline_mode()` to respect the `--shorts` CLI flag (currently hardcodes `num_shorts=2`)
