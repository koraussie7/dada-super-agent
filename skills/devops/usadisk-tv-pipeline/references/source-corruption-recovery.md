# Source Corruption Recovery — USADISK Partial-Download Salvage

## Symptom

A downloaded MP4 has the **expected file size** and **valid ffprobe metadata** (duration, codec info, bitrate), but FFmpeg errors during HLS transcode with:

```
[NULL @ ...] Invalid NAL unit size (12564 > 8757).
[NULL @ ...] missing picture in access unit with size 8767
[mov,mp4,m4a,3gp,3g2,mj2 @ ...] corrupt input packet in stream 0
[mov,mp4,m4a,3gp,3g2,mj2 @ ...] stream 1, offset 0x516dcedf: partial file
[mpegts @ ...] Error applying bitstream filters to an output packet for stream #0: Invalid data found when processing input
[out#0/hls @ ...] Error writing trailer: Invalid data found when processing input
Conversion failed!
```

## Root Cause

The USADISK CDN (MinIO pre-signed URLs) can serve **partially-written files** when:
- The source file on the CDN was being uploaded when we requested it
- The CDN node returned zero-padded or truncated data at the tail
- Connection was interrupted during our download and `requests.iter_content()` or `curl --max-time` stops, leaving a partial file

The MP4 container's `moov` box (metadata at end) writes correctly for the duration the CDN had buffered, but the actual `mdat` box (video data) only contains valid H.264 NAL units up to a certain point — everything after is corrupt (zero bytes, truncated NAL units, or data from a different write).

## Detection

```bash
# Step 1: FFprobe shows expected duration (misleading!)
ffprobe -v quiet -show_entries format=duration -of default=noprint_wrappers=1 file.mp4
# → 4724.928000 (78.7 min) ← but file is only partially valid

# Step 2: FFmpeg decode check reveals corruption point
ffmpeg -v error -i file.mp4 -f null - 2>&1 | tail -10
# → "corrupt input packet in stream 0" at some offset
# → "partial file" error

# Step 3: Compare actual playable duration vs metadata duration
# In this session: metadata showed 78.7 min, but valid data only ~60 min
```

## Salvage Procedure

Even though FFmpeg reports `Conversion failed!`, the HLS segments created up to the corruption point are **playable**. The `-c copy` stream-copy muxer writes segments incrementally — corruption at the tail doesn't invalidate earlier segments.

```bash
# 1. Attempt HLS transcode normally (stream copy, NOT re-encode)
ffmpeg -y -i corrupt.mp4 \
  -c copy \
  -start_number 0 \
  -hls_time 10 \
  -hls_playlist_type vod \
  -hls_segment_filename "hls_out/seg-%03d.ts" \
  -hls_list_size 0 \
  -max_muxing_queue_size 1024 \
  "hls_out/playlist.m3u8" 2>&1

# 2. FFmpeg will error at the corruption point, BUT check the output:
ls hls_out/seg-*.ts | wc -l
# → 360 segments (in this case, ~60 min at 10s/segment)

# 3. Verify the last 1-2 segments — they may be tiny/fragmented:
ls -lah hls_out/seg-359.ts
# → 86K (vs normal 4-5MB) — this segment is corrupt

# 4. Check the playlist — it was written with ENDLIST despite the error:
tail -5 hls_out/playlist.m3u8
# → seg-359.ts has duration 0.2s (fragmented)
# → #EXT-X-ENDLIST is present

# 5. (Optional) Remove the corrupted last segment from the playlist:
head -n -4 hls_out/playlist.m3u8 > fixed.m3u8
echo "#EXT-X-ENDLIST" >> fixed.m3u8
mv fixed.m3u8 hls_out/playlist.m3u8
```

**Important acceptance**: The recovered video will be shorter than the metadata duration (~60 min of 78 min in this case). This is acceptable — it's better than having nothing, and the missing segment is all corrupt/unplayable data anyway.

## Prevention

- After any timed-out download (exit code 124, curl `--max-time` expiry), **always delete the partial file** before re-running:
  ```bash
  rm -f ~/usadisk_downloads/*.mp4
  ```
- If the file is large (>1GB) and the download completed *to file size* but the cron timed out on a subsequent step, verify the source with `ffmpeg -v error -i file.mp4 -f null - 2>&1 | grep -c "Error\|corrupt\|Invalid"` before committing to HLS transcode.
- Use `curl --max-time` with a generous margin (>2500s for >1.5GB files at 700KB/s) and always `rm` partial files on non-zero exit.

## Example from 2026-06-08 Run

| File | Metadata Duration | Salvaged Duration | Segments | Note |
|------|------------------|-------------------|----------|------|
| 꽃보다_청춘_리미티드_에디션_E6_720p.mp4 | 78.7 min (4725s) | ~60 min (3600s) | 360 × 10s | Last segment (seg-359) was 86KB / 0.2s |
| 개그콘서트_E126_720p.mp4 | 82 min (4930s) | 0 | 0 | Source too corrupt — no usable data |
