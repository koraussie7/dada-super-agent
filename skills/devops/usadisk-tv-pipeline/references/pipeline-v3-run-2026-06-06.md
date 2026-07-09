# Pipeline v3 Run — 2026-06-06 02:30 UTC

## Summary

```
Started:      2026-06-06 02:30:11 UTC
Timeout:      600s (cron foreground) — exceeded
```
7 candidate → 2 processed → 2 S3 ✅ → 0 DM ✅ → 15 deferred

## Candidate Discovery (48h window: 2026-06-04 ~ 2026-06-06)

| Category   | Total | New 720p | Limit | Outcome            |
|------------|-------|----------|-------|--------------------|
| 드라마     | 50    | 2        | 5     | 1 S3 ✅, 1 skipped |
| 예능       | 50    | 5        | 5     | 1 S3 ✅, 4 deferred|
| 뉴스       | 50    | 36       | 5     | All deferred       |
| 시사교양   | 50    | 7        | 5     | All deferred       |
| 웹드라마   | 50    | 0        | 5     | N/A                |
| **Total**  | 250   | **17**   | 25    | **2 processed**    |

## What Happened

### 드라마 (1 of 2 processed)
- **[tvN] 구기동 프렌즈 E9** — 2,047 MB download started at 0.2 MB/s, ramped to ~3.0 MB/s over 60s. Completed → DM upload (rate limited ❌) → S3 upload via rclone ✅. State: in S3 (2.1 GB), not in DM, not in serving dir.

### 예능 (1 of 5 processed)
- **이십세기 힛-트쏭 E316** — 1,351 MB download completed (cold start: 0.5 MB/s → 9.8 MB/s). DM upload failed with `"You reached your upload rate limit"`. S3 upload started but 600s timeout hit before completion.

### Remaining (15 items)
- 뉴스 (36 new, limited to 5), 시사교양 (7 new), 웹드라마 (0) — never reached due to sequential processing + timeout.

## Download Cold Start Profile (0.2 → 10 MB/s ramp)

Observed from progress bars:

| Elapsed | Speed   | Progress |
|---------|---------|----------|
| 0-10s   | 0.2-0.5 MB/s | 0%      |
| 10-30s  | 0.5-1.0 MB/s | <0.1%  |
| 30-50s  | 1.0-2.0 MB/s | 0.1%   |
| 50-70s  | 2.0-5.0 MB/s | ~1%    |
| 70s+    | 5.0-10 MB/s  | steady |

Each file starts at low speed regardless of size. The ramp is per-connection (each new download starts cold again).

## DM Upload Status

- **Direct multipart upload** (in v3 pipeline): ❌ Rate limited — `"You reached your upload rate limit, please slow down."`
- This is consistent with all recent runs — the primary DM account hits quota quickly.
- **External URL method** (dm_upload_v3.py, separate cron every 2h): Should succeed — uses universe.privseai.com URL, not counted against the same rate limit.

## Recovery Performed

```
# Check S3 for files that may have survived
rclone ls rustfs:usadisk-videos/ | grep -E "구기동|이십세기"

# Upload orphaned local file
rclone copy ~/usadisk_downloads/이십세기_힛-트쏭_E316_720p.mp4 rustfs:usadisk-videos/

# Clean up temp files (2 files: 1 current run orphan + 1 leftover from Jun 5)
rm -f ~/usadisk_downloads/이십세기_힛-트쏭_E316_720p.mp4
rm -f ~/usadisk_downloads/MBN_뉴스와이드_E1704_720p.mp4   # orphan from previous run
```

## Current S3 State After Recovery

| File | Size | S3 | Serving Dir | DM |
|------|------|----|-------------|----|
| 구기동_프렌즈_E9_720p.mp4  | 2.0 GB | ✅ | ❌ | ❌ |
| 이십세기_힛-트쏭_E316_720p.mp4 | 1.4 GB | ✅ | ❌ | ❌ |

Both files need:
1. Copy to `/data/universe-videos/` for Caddy serving
2. HLS transcode via `hls_transcode.py` background worker
3. DM registration via `dm_upload_v3.py` external URL cron (runs every 2h)

## Lessons

1. **DM direct upload is consistently rate-limited** — the v3 pipeline should skip DM upload and let the external URL cron handle it. Saves ~5-10s per file inside the 600s window.
2. **Download cold start is predictable** — factor in 60s of ramp time per file for capacity planning.
3. **Post-timeout recovery is reliable** — rclone copy over local network takes ~1.5 min for 1.4GB to rustfs.
4. **State file is stale** — pipeline225_state.json still shows last_run as 2026-06-05. Timed-out runs never update it.
