# Pipeline v3 Run — 2026-06-15

## Overview

| Field | Value |
|-------|-------|
| Run time | 00:49–02:24 UTC (5 sequential foreground runs) |
| Candidates found | 9 (드라마 1, 예능 2, 뉴스 5, 시사교양 1) |
| Plus second batch | 5 (뉴스 5 additional — 채널A + America) |
| Total processed | 14 |
| DM uploaded | 10 |
| Failed | 1 (JTBC 뉴스룸) |
| Disk free | 29.5 GB |

## DM Uploads (new)

| # | Video | DM URL |
|---|-------|--------|
| 1 | AI 드라마 - 부활수업 E11 | xafq9aa |
| 2 | 개그콘서트 E127 | xafq9ky |
| 3 | 미운 우리 새끼 E499 | xafqc4i |
| 4 | KBS 뉴스 9 | xafqdlu |
| 5 | SBS 8 뉴스 | xafqdze |
| 6 | MBC 뉴스데스크 | xafqf4e |
| 7 | MBN 뉴스센터 | xafqgsy |
| 8 | 채널A 뉴스A | xafqj46 |
| 9 | America 뉴스9[미동부] | xafqkzq |
| 10 | America 워싱턴 뉴스투데이 | xafqmjy |

## Bugs Found & Fixed

### 1. `log()` crash at end of `main()`

Line 658–660: `log()` (no args) raises `TypeError: log() missing 1 required positional argument: 'msg'`.
The script calls `log()` twice in the summary section (after "Total state:" line and after "Disk free:" line).
These were intended as blank-line prints.

**Fix**: Replace `log()` with `log("")` at both locations.
- Line 660: `log()` → `log("")`
- Line 667: `log()` → `log("")`

This crash happens AFTER `save_state()` at line 649, so the state file IS written successfully even when the crash occurs. Only the summary logging is lost.

### 2. Partial files mistaken as complete via `output_path.exists()`

Line 605: `if output_path.exists():` treats any file on the S3 mount, regardless of size, as a fully downloaded + uploaded item.

**Example**: JTBC 뉴스룸 was only 19.9 MB (a partial curl download killed by timeout) but was marked "uploaded (existing)" because the file existed on the mount at the time of the next pipeline run. Expected size: ~700 MB.

**Consequence**: The partial file is copied to `/data/universe-videos/` and served from there, and the entry is added to the state so it won't be retried. No DM upload was attempted because the pipeline skipped the download+upload block.

**Suggested fix**: Add a minimum size check:
```python
MIN_EXPECTED_SIZE_MB = 50
if output_path.exists() and output_path.stat().st_size >= MIN_EXPECTED_SIZE_MB * 1024 * 1024:
```
Or compute expected size from the CDN file metadata.

## Sequential-Run Pattern Required

The 600s Hermes terminal timeout is insufficient for a full pipeline run when large files are present. This run required **5 sequential foreground runs** to complete all candidates:

| Run | Start | Items completed | Timeout at |
|-----|-------|----------------|------------|
| 1 | 00:49 | AI 드라마(188MB), 개그콘서트(1.7GB) | 미운 우리 새끼 download |
| 2 | 01:03 | 미운 우리 새끼(2.4GB) + DM | KBS 뉴스 9 download |
| 3 | 01:14 | KBS 뉴스 9(800MB), SBS 8 뉴스(823MB) | MBC 뉴스데스크 download |
| 4 | 01:27 | MBC 뉴스데스크(722MB) + DM | MBN 뉴스센터 download |
| 5 | 01:37 | MBN 뉴스센터(778MB) + DM, JTBC(partial) | JTBC download |
| 6 | 01:47 | All remaining verified (JTBC partial caught at 19MB) | Done |
| 7 | 01:56 | 채널A 뉴스A(742MB) + DM | 뉴스 TOP10 |
| 8 | 02:06 | 뉴스 TOP10, America 뉴스9(386MB)+DM | 뉴스 투나잇 DM upload |
| 9 | 02:16 | 뉴스 투나잇(already on S3), 워싱턴 뉴스투데이(261MB)+DM | Done |

**Cleanup step between runs**: Delete the partial file that was being written when the timeout hit, so the next run re-downloads it cleanly. E.g.:
```bash
rm -f /mnt/usadisk-s3/MBN_뉴스센터*.mp4
```

**Why partial files survive**: `curl` writes directly to the FUSE mount, so even a killed pipeline often leaves a partial file on disk. The next pipeline run's `check_s3_exists()` may return True for it (if rclone's VFS cache sees it), or `output_path.exists()` will be True — both bypass the download step.

## Missing DM Uploads

After all runs, 2 files on S3 never got DM uploads:
1. **채널A 뉴스 TOP10** (599MB on S3) — ran as "Already on S3 mount" without DM pass
2. **America 뉴스 투나잇** (515MB on S3) — DM upload timed out (600s) during the request

The state file marks these as "uploaded (existing)" or "downloaded" without DM status. DM state (`~/.hermes/data/dm_upload_state.json`) has no entries for these two files from this date.

## Script Bugs Requiring Fixes in v3.1

1. `output_path.exists()` needs min-size guard (or rclone ls verification)
2. `log()` empty calls crash summary output
3. State should be written incrementally per-item, not only at clean completion
4. DM upload should be attempted independently of download flow (separate retry pass for S3-only files that lack DM status)
