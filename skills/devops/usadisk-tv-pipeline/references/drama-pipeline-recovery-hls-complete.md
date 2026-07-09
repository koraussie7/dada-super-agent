# Drama Pipeline Recovery — HLS Complete, Script Killed by Timeout

## Scenario

The drama pipeline (`usadisk_drama_download.py`) downloads a large episode → FFmpeg HLS transcode completes successfully (483+ segments, proper `#EXT-X-ENDLIST` in `playlist.m3u8`) → **then the 600s cron timeout kills the script** before it can proceed to:

- Copy HLS to local serving dir (`/data/universe-videos/hls/`)
- Generate shorts (`drama_shorts_generator.py`)
- Update `drama_state.json` (state file at `~/ott-project/data/drama_state.json`)

**Note: File paths have changed.** The current script uses the S3 FUSE mount `/mnt/usadisk-s3/` as DOWNLOAD_DIR, **not** `~/usadisk_downloads/`. Files are intentionally kept on the mount — no local cleanup needed.

## Detection

Check what completed:

```bash
# 1. Did HLS finish? Look for ENDLIST in playlist
tail -3 /mnt/usadisk-s3/hls/*/playlist.m3u8 2>/dev/null
# → `#EXT-X-ENDLIST` = HLS is complete. Count lines: wc -l playlist.m3u8

# 2. How many segments?
ls /mnt/usadisk-s3/hls/*/*.ts 2>/dev/null | wc -l
# Expected: ~480-600 for a full 85min episode at 10s segments

# 3. Is MP4 still on the mount?
ls -lh /mnt/usadisk-s3/*.mp4 2>/dev/null
# → Should exist if download completed (~1-2GB)

# 4. Is it in the serving dir already?
ls /data/universe-videos/hls/*/playlist.m3u8 2>/dev/null
# → Likely NOT — this step runs after HLS
```

## Recovery Steps (current script, paths use /mnt/usadisk-s3/)

### 1. Copy HLS to local serving dir

```bash
HLS_DIR=$(basename /mnt/usadisk-s3/hls/*/)
cp -r "/mnt/usadisk-s3/hls/$HLS_DIR" "/data/universe-videos/hls/$HLS_DIR"
# Verify:
ls "/data/universe-videos/hls/$HLS_DIR/" | head -5
echo "Segments: $(ls /data/universe-videos/hls/$HLS_DIR/*.ts 2>/dev/null | wc -l)"
echo "Playlist lines: $(wc -l < /data/universe-videos/hls/$HLS_DIR/playlist.m3u8)"
```

### 2. Generate shorts manually (if the timeout killed the script before this step)

The script calls `drama_shorts_generator.py` as a subprocess. To recover:

```bash
# Extract title/channel/episode info from the MP4 filename
# Filename pattern: {safe_title}_E{epnum}_720p.mp4 (e.g., 킬잇__스타일_크리에이터_대전쟁_E6_720p.mp4)
MP4_FILE=$(ls /mnt/usadisk-s3/*.mp4 2>/dev/null | head -1)
TITLE="프로그램명"   # Replace with actual program title
CHANNEL="tvN"        # Replace with actual channel
EPNUM="6"            # Replace with actual episode number

python3 ~/scripts/drama_shorts_generator.py "$MP4_FILE" \
  --title "$TITLE" \
  --channel "$CHANNEL" \
  --episode "$EPNUM" \
  --shorts 2 \
  --narration
```

The generator will produce 2 shorts in `/var/www/shorts/`. Note: audio mix often fails (BGM+narration) and falls back to silent video — this is expected/cosmetic.

### 3. Pre-seed drama_state.json to prevent re-download on next run

The critical insight: **do NOT clean up the MP4/HLS files and re-run the script**. Instead, add the completed episode to state so the next cron run skips it and finds any remaining candidates.

First, determine the episode ID. The drama state uses **compound episode IDs** from the API (e.g., `TVN.킬잇:스타일크리에이터대전쟁-06`), NOT numeric IDs. Check the format by looking at existing entries in the state file:

```bash
grep -o '"TVN\\.[^"]*"' ~/ott-project/data/drama_state.json | tail -5
```

Then add an entry like:

```json
"TVN.프로그램명-EPNUM": {
  "program": "프로그램명",
  "channel": "tvN",
  "episode": "EPNUM",
  "status": "completed",
  "timestamp": "2026-06-17T04:28:00+00:00"
}
```

Patch the state file at `/root/ott-project/data/drama_state.json`:

```bash
python3 -c "
import json
from pathlib import Path
state_path = Path.home() / 'ott-project/data/drama_state.json'
state = json.loads(state_path.read_text())
processed = state['processed']
# Use the exact compound ID from the API
ep_id = 'TVN.프로그램명-EPNUM'
processed[ep_id] = {
    'program': '프로그램명',
    'channel': 'tvN',
    'episode': 'EPNUM',
    'status': 'completed',
    'timestamp': '2026-06-17T04:28:00+00:00'   # use actual completion time
}
state['processed'] = processed
state_path.write_text(json.dumps(state, indent=2, ensure_ascii=False))
print(f'State updated. Total: {len(processed)}')
"
```

### 4. Re-run the script to discover remaining candidates

After pre-seeding state, run the script again. It will:

- Skip the just-completed episode (it's now in state)
- Find any **other** unprocessed episodes from the search period
- Process them normally

This avoids re-downloading 2.2GB+ and wastes no bandwidth. Run in background mode with a generous timeout:

```bash
# Background: script handles download + HLS + shorts + state for remaining episodes
python3 /root/usadisk_drama_download.py 2>&1
```

**Download speed variability**: The first download attempt (in foreground) may be very slow (0.2 MB/s) while a subsequent attempt (background) reaches 12-36 MB/s. This appears to be a USADISK CDN rate-limiting or connection-warmup effect. If the first attempt is slow, kill it and retry — the second attempt is typically much faster.

### 5. Skip cleanup (files stay on S3 mount)

The current script keeps files on the S3 FUSE mount at `/mnt/usadisk-s3/`. No cleanup needed — the MP4 and HLS remain accessible.

### 6. (Legacy) Clean up any running background S3 uploads

```bash
pkill -f "rclone.*usadisk" 2>/dev/null
```

## State Entry Key Pattern

Use the convention `CHANNEL.PROGRAM-episodeNumber` (matching API compound IDs as returned by `ep.get("index")`):
- The API returns keys like `TVN.킬잇:스타일크리에이터대전쟁-06` — use the exact string from the API
- Spaces, colons, and special chars are preserved as the API returns them
- Check `drama_state.json` existing entries for the current convention in use
- **Do NOT guess** — verify the key by running a small API query or checking the script output header

## Root Cause

The 600s cron timeout (`terminal(timeout=600)`) is too short for large episodes:
- Download 2.2GB: ~180s (at 12 MB/s) or much longer at slow CDN speeds
- FFmpeg HLS transcode (483+ segments at `-c copy`): ~30s-300s depending on FUSE I/O
- Total: often >600s, leaving zero budget for serving-dir copy, shorts, and state save

**Fix for future**: Run the drama pipeline in background mode with longer timeout:
```bash
python3 /root/usadisk_drama_download.py 2>&1  # via terminal(background=true, notify_on_complete=true, timeout=3600)
```

Or increase the cron timeout from 600s to 1800s in the cron job definition.
