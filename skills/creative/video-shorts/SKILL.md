---
name: video-shorts
description: Create vertical 9:16 shorts from source videos with ffmpeg — trim, speed, scale, concat, overlay.
platforms: [linux, macos]
tags: [ffmpeg, video-editing, shorts, vertical]
---

# Video Shorts (ffmpeg)

Create platform-ready short-form vertical videos (9:16, 1080×1920) from any source footage — trimming to key moments, speeding up for pacing, scaling to vertical, adding overlays, and concatenating segments.

## When to use

- User shares a video URL or local path and asks "make shorts from this"
- Need to extract highlights from a longer video
- Repurpose horizontal content for TikTok/Shorts/Reels/Loops
- Batch process multiple clips into a single short

## Workflow

### 1. Probe source video

Always start with `ffprobe` to know dimensions, duration, codec, rotation:

```bash
ffprobe -v error -show_entries stream=width,height,duration,codec_name:format=duration -of json "input.mp4"
```

### 2. Decide the approach

| Scenario | Approach |
|----------|----------|
| Source is much wider than 9:16 (e.g., 1920×1080 landscape) | **Crop from center** to 9:16 (no black bars, loses edges) |
| Source is slightly wider than 9:16 | Scale to vertical with background padding |
| Source is already vertical | Crop/scale to 1080×1920 |
| Multiple clips to combine | Speed up each segment, concat |
| Need intro/outro cards | Add blank frames or image overlays |

#### Crop from Center (for wide horizontal sources)

When the source is much wider than 9:16 (e.g., 1920×1080 landscape), cropping from center removes the black padding bars and uses the full vertical space. This loses the left/right edges of frame but looks cleaner than padded letterbox.

```bash
# Auto-crop to 9:16 from the center
ffmpeg -i input.mp4 -vf "crop=ih*9/16:ih" -t 10 cropped.mp4
```

**When to use:** Wide landscape source, no critical content near edges, want full-screen vertical without black bars.

### 3. Core filtering

For a single segment → vertical short:

```bash
ffmpeg -i "$INPUT" \
  -ss "$START" -to "$END" \
  -vf "scale=1080:1920:force_original_aspect_ratio=1,pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=#0a0a1a,setsar=1" \
  -af "atempo=$SPEED" \
  -c:v libx264 -preset fast -crf 23 \
  -c:a aac -b:a 128k \
  -pix_fmt yuv420p \
  "$OUTPUT"
```

### 4. Multi-segment → concatenated short

For multiple key moments combined into one short:

```bash
# Step 1: Process each segment
for i in "${!STARTS[@]}"; do
  ffmpeg -i "$INPUT" \
    -ss "${STARTS[$i]}" -to "${ENDS[$i]}" \
    -vf "scale=1080:1920:force_original_aspect_ratio=1,pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=#0a0a1a,setsar=1,setpts=${SPEED_PTS}*PTS" \
    -af "atempo=$SPEED" \
    -c:v libx264 -preset fast -crf 23 \
    -c:a aac -b:a 128k \
    -pix_fmt yuv420p \
    "/tmp/seg_$i.mp4"
done

# Step 2: Create concat file
for f in /tmp/seg_*.mp4; do echo "file '$f'" >> /tmp/concat_list.txt; done

# Step 3: Concatenate
ffmpeg -f concat -safe 0 -i /tmp/concat_list.txt \
  -c copy "$OUTPUT"
```

### 5. Audio handling

- **Keep original audio with speed**: `atempo=$SPEED` (range: 0.5–2.0, for >2.0 chain two filters)
- **Replace with background music**: drop `-af atempo` and add music via `-i bgm.mp3 -shortest -map 1:a?`
- **Silence**: drop the `-af` flag entirely

### 6. Output specs for platforms

| Platform | Resolution | Max Length | Codec |
|----------|-----------|------------|-------|
| Loops / TikTok / Reels | 1080×1920 | 60s | H.264 + AAC |
| YouTube Shorts | 1080×1920 | 60s | H.264 + AAC |
| General | 1080×1920 | any | H.264 + AAC |

## Additional Techniques

### Detailed Pipeline (Step-by-Step)

For full control over each stage, work through these individual steps instead of the combined filter chain:

#### 1. Download source video
```bash
curl -so /tmp/source.mp4 "https://example.com/video.mp4"
# Or with yt-dlp:
# yt-dlp -o /tmp/source.mp4 "https://youtube.com/watch?v=..."
```

#### 2. Inspect with ffprobe
```bash
ffprobe -v error -show_entries stream=width,height,duration,codec_name,bit_rate:format=duration -of json /tmp/source.mp4
```

#### 3. Crop to 9:16 (if horizontal source)
Crop the center portion from a horizontal source:
```bash
ffmpeg -i /tmp/source.mp4 -vf "crop=ih*9/16:ih" /tmp/cropped.mp4
```

#### 4. Speed up with audio sync
```bash
ffmpeg -i /tmp/cropped.mp4 -filter_complex \
  "[0:v]setpts=0.5*PTS[v];[0:a]atempo=2.0[a]" \
  -map "[v]" -map "[a]" /tmp/spedup.mp4
```

#### 5. Trim to short length
```bash
# Take first N seconds
ffmpeg -i /tmp/spedup.mp4 -t 30 /tmp/trimmed.mp4

# Or trim specific range
ffmpeg -i /tmp/spedup.mp4 -ss 5 -to 25 -c copy /tmp/trimmed.mp4
```

#### 6. Add text overlay
```bash
ffmpeg -i /tmp/trimmed.mp4 -vf \
  "drawtext=text='#shorts':fontsize=48:fontcolor=white:x=(w-text_w)/2:y=h-100:box=1:boxcolor=black@0.5:boxborderw=10" \
  /tmp/overlay.mp4
```

**Common text styles:**
- **Title** — center, large: `x=(w-text_w)/2:y=h/3:fontsize=64`
- **Hashtag** — bottom center: `x=(w-text_w)/2:y=h-80:fontsize=40`
- **Watermark** — top-right: `x=w-text_w-20:y=20:fontsize=28:box=0`

**Pitfall**: `drawtext` requires a font file. On headless servers, specify explicitly: `fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf`

#### 7. Concatenate multiple clips
```bash
echo "file /tmp/clip1.mp4
file /tmp/clip2.mp4" > /tmp/concat.txt
ffmpeg -f concat -safe 0 -i /tmp/concat.txt -c copy /tmp/combined.mp4
```

For crossfade between clips:
```bash
ffmpeg -i /tmp/clip1.mp4 -i /tmp/clip2.mp4 -filter_complex \
  "[0:v][0:a][1:v][1:a]xfade=transition=fade:duration=0.5:offset=5[vout][aout]" \
  -map "[vout]" -map "[aout]" /tmp/crossfade.mp4
```

**Pitfall**: `-c copy` only works if all clips have identical codec/resolution. Otherwise re-encode with `-c:v libx264 -c:a aac`.

#### 8. Final export
```bash
ffmpeg -i /tmp/overlay.mp4 \
  -c:v libx264 -preset fast -crf 23 -c:a aac -b:a 128k \
  -pix_fmt yuv420p \
  /tmp/short_final.mp4
```

### Complete One-Shot Pipeline

Combine all steps in a single ffmpeg call to avoid intermediate files:

```bash
ffmpeg -i /tmp/source.mp4 -filter_complex \
  "[0:v]crop=ih*9/16:ih,setpts=0.5*PTS[v]; \
   [0:a]atempo=2.0[a]" \
  -map "[v]" -map "[a]" \
  -t 30 \
  -c:v libx264 -preset fast -crf 23 -c:a aac -b:a 128k \
  -pix_fmt yuv420p \
  /tmp/short_final.mp4
```

### HLS Video Source Download (for streaming sources)

When the source video is served via HLS (e.g., missav.ws/surrit.com CDN), download segments directly:

See `references/hls-surrit-download.md` for extracting UUIDs from page HTML, fetching variant playlists, downloading TS-in-disguise segments (`.jpeg` extension), and concatenating them.

### Session Examples

See `references/jav-short-creation.md` for a worked example: creating a 26-second vertical compilation short from a 51-second JAV video, including ranking segments, intro/outro cards, and concat workflow.

## Verification

After creating the short, always verify:

```bash
ffprobe -v error -show_entries stream=width,height,duration,codec_name -of csv "output.mp4"
```

Check:
- ✅ Resolution is 1080×1920 (or 1920×1080 for horizontal)
- ✅ Duration matches expectation (within tolerance)
- ✅ Has audio stream when needed
- ✅ Visual quality is acceptable (check via `ffmpeg -i output.mp4 -frames:v 1 -f image2pipe -` to pipe a frame to vision_analyze)

## References and Templates

- `scripts/make-short.sh` — full multi-segment short creation script (copy and modify per task)
- `references/ffmpeg-filters.md` — common ffmpeg filter chains for video processing
- `references/hls-surrit-download.md` — HLS segment download from surrit.com CDN (missav.ws backend), with UUID extraction and TS-in-disguise handling
- `references/jav-short-creation.md` — worked example: 26s vertical compilation short with ranking segments, intro/outro cards, and concat workflow

## Pitfalls

- **atempo > 2.0**: ffmpeg's atempo filter only supports 0.5–2.0. For 3×+ speed, chain: `atempo=2.0,atempo=1.5`
- **Concat with different codecs**: If segments don't match, use `-c:v libx264 -c:a aac` for re-encode instead of `-c copy`
- **setpts**: When speeding up, `setpts` must match `atempo` inverse (e.g. atempo=2.0 → setpts=0.5*PTS)
- **Font path for drawtext**: On headless servers, `drawtext` needs an explicit `fontfile` argument. Default Debian: `/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf`. Without it, overlay text silently fails.
- **Crop vs Scale**: Crop removes edges (for horizontal→vertical conversion). Scale changes resolution. Don't confuse them — `crop=ih*9/16:ih` centers the crop; `scale=1080:1920:...` fits within dimensions.
- **Background padding color**: Use `#0a0a1a` (dark) for modern look, `#000000` for true black
- **File size**: High-CRF videos (23+) are fine for shorts. Lower CRF (18) only if source quality matters
- **Audio sync**: `-c copy` in concat preserves sync. Re-encode can drift on long segments — use `-async 1` if needed
- **Rounded corners**: Not needed — most platforms apply their own overlay
- **Pixel format**: Always add `-pix_fmt yuv420p` for maximum player compatibility.
- **Concat compatibility**: `-c copy` only works when all segments have identical codec and resolution. Otherwise use re-encode with `-c:v libx264 -c:a aac`.
- **Encoding speed**: `preset=fast` vs `veryfast` trades quality for speed. `ultrafast` for quick drafts, `medium` for final output.
