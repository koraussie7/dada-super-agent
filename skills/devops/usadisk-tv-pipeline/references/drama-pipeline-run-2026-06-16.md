# Drama Pipeline Run — 2026-06-16

## Overview

Scheduled cron job at 01:47 UTC. Drama download script (`usadisk_drama_download.py`) found 5 candidates, 4 new. Processing hit the 600s terminal timeout twice.

## Candidates Found

| Episode ID | Channel | Program | Size |
|---|---|---|---|
| `TVN.벌거벗은세계사-259` | tvN | 벌거벗은 세계사 E259 | 2033 MB |
| `XTVN.프리한19-524` | XtvN | 프리한19 E524 | 1274 MB |
| `TVN.취사병전설이되다-11` | tvN | 취사병 전설이 되다 E11 | 1225 MB |
| `KBSJOY.무엇이든물어보살-369` | KBS Joy | 무엇이든 물어보살 E369 | ~368 MB |
| `EBS.AI드라마-부활수업-맹자나는왜정계를떠나려고하나-11` | EBS | AI 드라마 - 부활수업 E11 | already in state (skipped) |

**Note**: Episode IDs use a compound key format: `CHANNEL.PROGRAM-episodeNumber` (e.g., `TVN.벌거벗은세계사-259`). This differs from the v3 pipeline which uses numeric IDs only.

## Run 1 (foreground, timed out at 600s)

### What happened
- 벌거벗은 세계사 E259: Downloaded 2033 MB MP4 → HLS transcode completed (323 segments, playlist.m3u8 with `#EXT-X-ENDLIST`)
- Script was killed by 600s timeout before it could:
  - Copy HLS to local serving dir (`/data/universe-videos/hls/`)
  - Generate shorts
  - Update state file
  - Process remaining 3 episodes

### Recovery
1. **HLS verification**: Playlist was verified complete (contains `#EXT-X-ENDLIST` after 323 entries)
2. **Manual copy**: `cp -r /mnt/usadisk-s3/hls/벌거벗은_세계사_E259/ /data/universe-videos/hls/벌거벗은_세계사_E259/` (1.2GB, took >60s)
3. **State update**: Added entry to `drama_state.json`:
   ```json
   "TVN.벌거벗은세계사-259": {
     "program": "벌거벗은 세계사",
     "channel": "tvN",
     "episode": "259",
     "status": "HLS served locally (script timed out, HLS complete)",
     "timestamp": "2026-06-16T01:57:00+00:00"
   }
   ```

## Run 2 (background, notify_on_complete, 1800s timeout)

### What happened
- 프리한19 E524: ✅ Full pipeline complete — downloaded, HLS'd (358 segments, playlist OK), copied to local serving dir
- 취사병 전설이 되다 E11: ✅ MP4 downloaded to S3 mount. HLS transcode **in progress** when polled — FFmpeg reading 1.28GB from FUSE mount at 4-6% CPU (I/O bound, ~8 min so far, 331 segments)
- 무엇이든 물어보살 E369: Not yet started (waits on 취사병 HLS)
- Still running when report was generated (~24 min uptime)

## Key Bottleneck: S3 FUSE Mount HLS Transcode

The `transcode_to_hls()` function in `usadisk_drama_download.py` runs:
```
ffmpeg -y -i /mnt/usadisk-s3/<mp4> -c copy -hls_time 10 -hls_playlist_type vod -hls_segment_filename ... -progress pipe:1 <playlist>
```

**Problem**: Both input (MP4) and output (HLS segments) are on the rclone FUSE mount (`/mnt/usadisk-s3/`). The mount reads at only 5-7 MB/s, so:
- 1.28GB MP4: ~3-4 min just to stream-read through the file for `-c copy` segmenting
- Writing segments back to the same mount adds further latency
- FFmpeg uses only 4-6% CPU (almost entirely I/O wait)
- The `transcode_to_hls()` function blocks the main script while reading FFmpeg stdout for progress (`out_time_us=` lines)

**Mitigation**: Copy MP4 to local `/tmp/` first, run HLS there, then upload the result to S3. This would make HLS conversion nearly instant (stream copy is local-disk-speed).

**Current status**: The script processes files in-place on the S3 mount. This is fine for small files (<500MB) but slow for drama-length episodes (1-2GB).

## Script Architecture Notes

### State Management
- State file: `~/ott-project/data/drama_state.json`
- State format uses compound episode IDs (ep.iso("index") from API) NOT numeric file IDs
- State is written ONCE at the end of `main()` — NOT crash-resilient
- On timeout: files survive on FUSE mount but state is lost → next run re-downloads unless manually added

### HLS Exists Check
- `check_s3_exists()` uses `rclone ls rustfs:usadisk-videos/hls/<dir>/playlist.m3u8` before downloading
- `transcode_to_hls()` checks `if playlist.exists()` (local to FUSE mount) before re-transcoding
- Together these skip already-completed HLS on re-run

### HLS Transcode Stdout Reading
The function reads FFmpeg's stdout line-by-line via `for line in proc.stdout:`. This blocks the script until FFmpeg exits and the pipe is exhausted. The progress output uses `out_time_us=` format from FFmpeg's `-progress pipe:1`.

### Shorts Generation
After HLS completion, the script calls `drama_shorts_generator.py` with `--shorts 2 --narration`. This can add 3-5 min per episode (especially if BGM+narration mixing fails and falls back).

## Recommendations
1. **Copy MP4 to local temp before HLS**: `cp /mnt/usadisk-s3/<file> /tmp/` then run FFmpeg locally, then copy segments back to S3 mount. This avoids FUSE I/O bottleneck.
2. **Increase default timeout**: The 600s max foreground timeout is insufficient for 2GB files + HLS. Use `background=true, notify_on_complete=true` for drama runs.
3. **Incremental state writes**: Write each episode's state immediately after its pipeline completes (not at end).
4. **Max 2 per run**: Drama episodes are 1-2GB each. With HLS conversion, max 2 per run within reasonable time.
