# HLS Segment Fallback: When S3 FUSE Mount Blocks FFprobe

When the S3 FUSE mount (rclone / s3fs) returns `Input/output error` on ffprobe,
the `--pipeline` mode skips all files with `⏩ Video too short (0s < 20s), skipping`.
Use this fallback when HLS (`.ts` segment) content exists in the bucket but direct MP4 access fails.

## Detection

```bash
# Check if a specific file is accessible
ffprobe -v error -show_entries format=duration \
  -of default=noprint_wrappers=1:nokey=1 /mnt/usadisk-s3/some_video.mp4
# → Input/output error — mount can't seek

# Check mount health generally
mountpoint /mnt/usadisk-s3
# → /mnt/usadisk-s3 is a mountpoint  (mount itself is up; per-file reads fail due to FUSE latency)
```

## Workflow (used in this session)

```mermaid
flowchart LR
    A[Check rclone ls for HLS dirs] --> B[rclone copy HLS segments locally]
    B --> C[FFmpeg concat to MP4]
    C --> D[Run generator directly, not --pipeline]
```

### Step 1: Find HLS content in the bucket

HLS segments live under `hls/<drama_name>_E<NN>/` subdirectories:

```bash
rclone lsl rustfs:usadisk-videos/hls/ 2>&1 | head -10
```

Each directory contains a `playlist.m3u8` and 30-80 `.ts` segments, each ~2-5 MB.

### Step 2: Copy segments locally (not through FUSE mount)

Use `rclone copy` (which bypasses the FUSE layer entirely):

```bash
mkdir -p /tmp/drama_source
rclone copy rustfs:usadisk-videos/hls/AI_드라마_-_부활수업_E11/ \
  /tmp/drama_source/부활수업_E11/
```

**Why not `cp` from the FUSE mount?** Same I/O error — the mount itself can't seek.
`rclone copy` uses the underlying S3 API directly and always works.

### Step 3: Verify the playlist and concatenate

Check the playlist for segment count and estimated duration:

```bash
cat playlist.m3u8
# Count segments: grep -c "^seg-" playlist.m3u8
# Estimate: last #EXTINF value + trailing segment
```

Merge with FFmpeg concat demuxer (stream-copy, no re-encode — fast):

```bash
cd /tmp/drama_source/부활수업_E11
ffmpeg -y -f concat -safe 0 \
  -i <(for f in seg-*.ts; do echo "file '$PWD/$f'"; done) \
  -c copy /tmp/drama_source/부활수업_E11_merged.mp4
```

- `-c copy` = stream copy (no re-encode, sub-second on modern hardware)
- Total: ~180-200 MB for a 9-minute 720p drama segment set

### Step 4: Run the generator directly (not via --pipeline)

```bash
python3 /root/scripts/drama_shorts_generator.py \
  /tmp/drama_source/부활수업_E11_merged.mp4 \
  --title "부활수업" --channel "AI 드라마" \
  --episode "E11" --genre 스릴러 --shorts 3
```

The `--pipeline` mode ignores `--shorts` (hardcoded to 2) and is the broken path anyway.
Calling `process_video()` directly via the positional video argument gives full control.

### Step 5: Cleanup

```bash
rm -rf /tmp/drama_source/부활수업_E11 /tmp/drama_source/부활수업_E11_merged.mp4
```

## When This Doesn't Apply

- No HLS dirs in the bucket → try extracting a segment from the full MP4 on S3 via `rclone cat`
- Full MP4s exist and are accessible → use `--pipeline` or direct `process_video()` normally
- Just one video needed, and it's small enough → `rclone copy` the full MP4 (if < 500 MB and disk space allows)

## Pitfall: Stale HLS playlists

If the HLS playlist references segments that were rotated out (live streams),
the concat step fails with `Non-monotonous DTS` or missing segment errors.
Check that all referenced segments exist before concatenating:

```bash
while IFS= read -r line; do
  [[ "$line" == seg-*.ts ]] && [[ ! -f "$line" ]] && echo "MISSING: $line"
done < playlist.m3u8
```
