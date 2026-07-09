# Pipeline v3 Run — 2026-06-13

## Summary

- **Start**: 2026-06-13 02:49 UTC
- **End**: Killed by 600s timeout at ~2026-06-13 02:59 UTC
- **State before run**: 17 already processed in `pipeline225_state.json`
- **last_run in state**: 2026-06-11 (previous run did NOT update state due to interruption)

## Candidates Found

| Category | Total scraped | New 720p |
|----------|:------------:|:--------:|
| 드라마 | 50 | 1 |
| 예능 | 50 | 8 |
| 뉴스 | 50 | 41 |
| 시사교양 | 50 | 6 |
| 웹드라마 | 50 | 0 |
| **Total** | **250** | **16** |

## Processing Results

### 드라마 (1)
| Episode | Result |
|---------|--------|
| 웰컴투 불로촌 Ep.104 (tvN) | ✅ Already on S3 → Universe copy |

### 예능 (5 of 8 processed)
| Episode | Download | DM Upload | S3 Backup | Notes |
|---------|:--------:|:--------:|:--------:|-------|
| 놓친 예능 따라잡기 Ep.271 (KBS2) | ✅ Skipped | — | ✅ Already in S3 | |
| SBS 뉴스토리 Ep.566 | ✅ 625MB | ❌ Rate limit | ✅ Universe | |
| 지적인 잡담 Ep.13 | ✅ 1051MB | ❌ Rate limit | ✅ Universe | |
| 모닝와이드 | ✅ 1051MB | ❌ Rate limit | ✅ Universe | |
| 모닝와이드 (2nd) | ✅ Already S3 | — | ✅ Universe | |

### 뉴스 (2 of 41 processed before timeout)
| Episode | Result | Notes |
|---------|--------|-------|
| SBS 뉴스토리 Ep.566 | ✅ Already S3 → Universe | |
| KBS 뉴스광장 | ⏳ Interrupted at timeout | File **does** exist on S3 mount |

### 시사교양 (6) — NOT REACHED
### 웹드라마 (0) — NOT REACHED

## Key Issues Observed

1. **DM rate limit hit after 0 uploads**: All 3 DM upload attempts failed immediately with `You reached your upload rate limit, please slow down.` — the rate limit was still active from a previous run. No successful DM uploads this run.
2. **600s timeout**: The `KBS 뉴스광장` download (~2.3GB file) was still in progress when the 600s Hermes terminal timeout killed the process. This file already existed on the S3 mount, so it would have been skipped if the pipeline had checked S3 before download.
3. **State not updated**: The pipeline wrote NO new entries to `pipeline225_state.json` because it was killed before the state save at the end of processing. Next run will re-discover the same items.
4. **Downloads dir accumulation**: 33 MP4 files remain in `/root/usadisk_downloads/` from previous runs (files from failed DM uploads that didn't get cleaned up).
5. **Disk at 87%**: 200G used of 232G total, 32G remaining — cleanup needed.

## File Locations

- Pipeline script: `/root/usadisk_pipeline_225_v3.py`
- Pipeline state: `~/ott-project/data/pipeline225_state.json` (17 entries, last updated June 11)
- DM upload state: `~/.hermes/data/dm_upload_state.json` (52 processed, 79 failed historical)
- Universe serving dir: `/data/universe-videos/` (6 new files added this run)
- S3 mount: `/mnt/usadisk-s3/`
- Downloads: `/root/usadisk_downloads/` (33 stale .mp4 files, ~? GB)
