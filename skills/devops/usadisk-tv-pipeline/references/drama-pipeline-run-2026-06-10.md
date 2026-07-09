# USADISK Drama Pipeline Run — 2026-06-10 00:57 UTC

## Scenario

Cron job triggered `usadisk_drama_download.py`. Two new drama candidates found. First episode timed out at 600s foreground limit during HLS transcode. Manual recovery and background processing for both episodes.

## Candidates Found: 2 new

| # | Channel | Program | Episode | MP4 Size | HLS Segments | Duration |
|---|---------|---------|---------|----------|-------------|----------|
| 1 | tvN | 킬잇 : 스타일 크리에이터 대전쟁 | **E5** | 2,180 MB | 604 segs | 100.5 min |
| 2 | tvN | 취사병 전설이 되다 | **E10** | 1,186 MB | 322 segs | ~53 min |

## Timeline

| Time (UTC) | Event |
|------------|-------|
| 00:57:23 | Script started (foreground, 600s timeout) |
| ~00:58 | 킬잇 E5 download complete (2.18 GB) |
| ~00:58 | HLS transcode starts; killed at 458/604 segs (76%) when 600s hits |
| 01:07 | Manual cleanup: removed partial HLS dir |
| 01:09 | Manual `ffmpeg -c copy` background transcode: 604 segs in ~24s ☑️ |
| 01:09 | HLS deployed to serving dir `/data/universe-videos/hls/` |
| 01:10 | S3 upload attempted → rclone hangs (rustfs completely offline) |
| 01:10 | State updated: 킬잇 E5 marked "HLS served locally (S3 slow/unreachable)" |
| 01:11 | Script re-run in background (3600s timeout) |
| 01:11 | 취사병 E10 download + HLS transcode completed quickly |
| 01:11 | S3 upload hangs again → killed |
| 01:14 | 취사병 E10 HLS deployed to serving dir |
| 01:15 | Both MP4s deleted, both HLS dirs cleaned from downloads |
| 01:15 | State updated: 취사병 E10 marked "HLS served locally (S3 rustfs offline)" |

## Key Observations

### 1. Partial HLS with #EXT-X-ENDLIST at 76%
FFmpeg was killed at 458/604 segments (~76%). Despite being far from completion, the partial `playlist.m3u8` had `#EXT-X-ENDLIST`:
```
#EXTINF:0.166833,
seg-456.ts
#EXT-X-ENDLIST
```
Re-running the script would detect `playlist.exists() == True` and **skip transcode** — uploading a truncated 76-min file as if it were a complete 100.5-min episode.

**MP4 source duration:** 6033.36s (100.5 min)
**Partial HLS duration:** 4564.97s (76.1 min) — missing 24.4 min

**Fix:** Manual `rm hls_dir/playlist.m3u8` before re-run.

### 2. FFmpeg `-c copy` speed
Full 604-segment transcode completed in ~24 seconds (267× realtime). This is because `-c copy` is a stream copy — no codec re-encoding, just container re-muxing.

### 3. S3 Mode F: Container completely absent
`docker ps` → no rustfs container. `ss -tlnp | grep 9000` → no listener. `curl http://127.0.0.1:9000` → HTTP 000. Previous S3 failure modes (A–E) involved a running/reachable container; Mode F is the container being gone entirely.

Not related to Docker daemon hanging — `docker info` and `docker ps` both worked immediately; the container simply didn't exist.

### 4. Background execution pattern for long pipelines
Used successfully:
```bash
# Script runs in background with 3600s timeout
cd /root && python3 /root/usadisk_drama_download.py
# Monitor via process(action='poll') and process(action='log')
# Wait was clamped to 60s per call
```

### 5. Cleanup freed ~6.9 GB
Two MP4s (2.18 GB + 1.16 GB) + two HLS dirs (2.3 GB + 1.2 GB) = ~6.9 GB. Disk went from ~97% to 95% (14 GB free).

## State Updates

Total processed entries: 9 → 11

| Entry ID | Program | Status |
|----------|---------|--------|
| `TVN.킬잇스타일크리에이터대전쟁-05` | 킬잇 : 스타일 크리에이터 대전쟁 | HLS served locally (S3 slow/unreachable, ~300KB/s) |
| `TVN.취사병전설이되다-10` | 취사병 전설이 되다 E10 | HLS served locally (S3 rustfs offline) |

## Local Serving Dir

Additional HLS directories deployed:
- `/data/universe-videos/hls/킬잇__스타일_크리에이터_대전쟁_E5/`
- `/data/universe-videos/hls/취사병_전설이_되다_E10/`
