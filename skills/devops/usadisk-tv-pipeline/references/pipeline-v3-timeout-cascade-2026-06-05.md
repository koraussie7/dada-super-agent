# Pipeline v3 Timeout Cascade — 2026-06-05 13:53 UTC

## Run Summary

```
USADISK 225 Auto Pipeline v3 — S3 Auto Upload
Started: 2026-06-05 13:53:11
Timeout:  600s (cron foreground limit)
```

## Candidate Discovery

| Category | Total Found | New 720p | Limit | Outcome |
|----------|------------|----------|-------|---------|
| 드라마   | 50         | 1        | 5     | ✅ Already in S3 (skip) |
| 예능     | 50         | 5        | 5     | ✅ All in S3 (skip) |
| 뉴스     | 50         | 35       | 5     | ⚠️ 3 skip → 1 downloaded → 1 timed out |
| 시사교양 | 50         | 9        | 5     | ❌ Never reached |
| 웹드라마 | 50         | 0        | 5     | N/A |
| **Total**| **250**    | **50**   | **25**| |

## What Happened

1. **9 items skipped** — Already in S3 (1 드라마 + 5 예능 + 3 뉴스)
2. **1 download completed** — `워싱턴 뉴스투데이[미주 한인뉴스]` → `NNP_뉴스_뉴스앤포스트_미주_한인뉴스_1780570799_720p.mp4` (282MB)
   - Download speed: ~0.5 MB/s → took ~10 min
   - File persisted in `/mnt/usadisk-s3/` (the S3 mount, via symlink ~/usadisk_downloads/)
   - DM upload status: **unknown** — timeout likely hit before or during `upload_to_dm()` multipart POST
   - `save_dm_state()` did NOT run — no DM entry in DM state file
   - S3 backup: ✅ file is in the mount = in S3
   - `copy_to_local_video_dir()` did NOT run — file not in `/data/universe-videos/`
3. **1 download in progress** — Started a 1099MB download at 0.5 MB/s; reached ~280MB (25%) when 600s timeout hit
4. **5 items never reached** — 시사교양 category was queued after 뉴스 in sequential processing order

## Files on Disk After Run

| Path | Size | Modified | Notes |
|------|------|----------|-------|
| `/mnt/usadisk-s3/NNP_뉴스_뉴스앤포스트_미주_한인뉴스_1780570799_720p.mp4` | 282 MB | 14:03 | Completed download, in S3 mount |
| `/mnt/usadisk-s3/` (no partial second file) | — | — | Second download wrote through rclone mount; partial file not visible (handle not closed on timeout) |
| `/data/universe-videos/` (no new file) | — | — | Copy never happened |

## Implications

- **State file NOT updated** (`~/ott-project/data/pipeline225_state.json` still has 6 entries from 03:43 run)
- **DM state file NOT updated** — first file not in `~/.hermes/data/dm_upload_state.json`
- **Serving dir NOT populated** — file in S3 but not accessible via `universe.privseai.com/s3/videos/` proxy
- **HLS transcode NOT triggered** — `copy_to_local_video_dir()` triggers `hls_transcode.py` in background; neither ran
- **On re-run**: the 282MB file will be skipped via `check_s3_exists()`, but 시사교양 items may still be hit-and-miss if another large download blocks them
- **Disk**: 83% full (41GB free on 232GB) — no immediate pressure

## Root Cause

Three factors combined:

1. **Slow USADISK CDN** — 0.5 MB/s download speed from USADISK's MinIO pre-signed URLs
2. **600s hard timeout** — Cron foreground mode caps at 600s; even a single 266MB download at 0.5 MB/s takes ~530s, leaving ~70s for DM upload + S3 backup + copy to serving dir
3. **Sequential processing** — Each category blocks the next; a single slow item starves all later categories

## Recovery Steps (Post-Run)

```bash
# 1. Check what survived in S3
rclone ls rustfs:usadisk-videos/ | grep -i "뉴스앤포스트\|워싱턴"

# 2. If DM upload failed, use the fallback DM cron (external URL method)
#    The dm_upload_v3.py runs every 2h and registers S3 files to DM via URL
#    (No local download required — DM fetches from universe.privseai.com)

# 3. Manually copy to serving dir if file isn't there
cp /mnt/usadisk-s3/NNP_뉴스_뉴스앤포스트_미주_한인뉴스_1780570799_720p.mp4 /data/universe-videos/
# Then trigger HLS transcode:
cd /root && python3 ~/scripts/hls_transcode.py 2>&1 &

# 4. Clean partial artifacts from timed-out download
rm -f ~/usadisk_downloads/*.mp4  # only if all completed files are confirmed in S3
```

## Prevention

Run the pipeline in background mode when cache is cold or download speeds are slow:

```bash
cd /root && nohup python3 usadisk_pipeline_225_v3.py > /tmp/pipeline_run_$(date +%Y%m%d_%H%M).log 2>&1 &
```

- `nohup` survives shell exit
- Log at `/tmp/pipeline_run_*.log` for post-run inspection
- No 600s wall clock limit
