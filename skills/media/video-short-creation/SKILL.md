---
name: video-short-creation
description: Create vertical 9:16 shorts from source videos using ffmpeg — crop, speed, trim, overlay text, concatenate clips, and produce platform-ready shorts (Loops, YouTube Shorts, TikTok).
platforms: [linux]
tags: [ffmpeg, shorts, video-editing, 9:16, vertical, loops, tiktok]
---

# Video Short Creation

Create short-form vertical videos (9:16, 1080×1920) from source footage using ffmpeg. Designed for short-video platforms: **Loops, YouTube Shorts, TikTok**.

## Core Pipeline

1. **Download source video** — curl/wget from URL, or use local file
2. **Inspect source** — ffprobe for duration, resolution, codec
3. **Crop to 9:16** — extract the center portrait section from horizontal footage
4. **Speed up** — increase tempo while keeping audio synced
5. **Trim** — cut to desired short length (15–60s)
6. **Overlay text** — add titles, watermarks, hashtags
7. **Concatenate clips** — join multiple scenes with crossfade
8. **Export** — h.264 .mp4 at target resolution

## Prerequisites

```bash
which ffmpeg ffprobe  # must be installed
apt install ffmpeg     # if missing
```

## Workflow Steps

### 1. Download source video

```bash
curl -so /tmp/source.mp4 "https://example.com/video.mp4"
# Or if yt-dlp is available:
# yt-dlp -o /tmp/source.mp4 "https://example.com/watch?v=..."
```

### 2. Inspect the video

```bash
ffprobe -v error -show_entries format=duration,size,bit_rate \
  -of default=noprint_wrappers=1 /tmp/source.mp4

ffprobe -v error -select_streams v:0 -show_entries stream=width,height,duration,codec_name \
  -of default=noprint_wrappers=1 /tmp/source.mp4
```

### 3. Crop horizontal → vertical 9:16

For a horizontal source (e.g. 1920×1080), crop the center to 9:16 (1080×1920):

```bash
# Auto-detect crop region (optional)
ffmpeg -i /tmp/source.mp4 -vf "crop=ih*9/16:ih" -t 10 /tmp/cropped.mp4

# Or explicit: crop width=9/16*height, height=source height
ffmpeg -i /tmp/source.mp4 -vf "crop=1080:1920" -t 10 /tmp/cropped.mp4
```

**Pitfall**: If source is wider than 9:16, `crop=ih*9/16:ih` crops the center. For portrait sources (e.g. 1080×1920 already), no crop needed — skip this.

### 4. Speed up with audio sync

To make the short punchy, speed up with `setpts` (video) and `atempo` (audio):

```bash
# 2x speed
ffmpeg -i /tmp/cropped.mp4 -filter_complex \
  "[0:v]setpts=0.5*PTS[v];[0:a]atempo=2.0[a]" \
  -map "[v]" -map "[a]" /tmp/spedup.mp4
```

| Speed | setpts | atempo |
|-------|--------|--------|
| 1.5×  | 0.667*PTS | 1.5 |
| 2×    | 0.5*PTS   | 2.0 |
| 3×    | 0.333*PTS | 3.0 (max safe) |

**Pitfall**: `atempo` maxes at 3.0. For >3×, chain: `atempo=3.0,atempo=2.0` for 6×.

### 5. Trim to short length

```bash
# Take the first N seconds of the sped-up clip
ffmpeg -i /tmp/spedup.mp4 -t 30 /tmp/trimmed.mp4

# Or trim a specific segment: from 5s to 25s
ffmpeg -i /tmp/spedup.mp4 -ss 5 -to 25 -c copy /tmp/trimmed.mp4
```

### 6. Add text overlay

Use `drawtext` for titles, watermarks, or hashtags:

```bash
ffmpeg -i /tmp/trimmed.mp4 -vf \
  "drawtext=text='#shorts':fontsize=48:fontcolor=white:x=(w-text_w)/2:y=h-100:box=1:boxcolor=black@0.5:boxborderw=10" \
  /tmp/overlay.mp4
```

Common text styles:
- **Title** — center, large, bold: `x=(w-text_w)/2:y=h/3:fontsize=64`
- **Hashtag** — bottom center: `x=(w-text_w)/2:y=h-80:fontsize=40`
- **Watermark** — top-right: `x=w-text_w-20:y=20:fontsize=28:box=0`

**Pitfall**: `drawtext` requires a font file. If font not found, specify explicitly:
`fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf`

### 7. Concatenate multiple clips

Join several video segments with optional crossfade:

```bash
# Simple concatenation (same codec/res)
echo "file /tmp/clip1.mp4
file /tmp/clip2.mp4" > /tmp/concat.txt
ffmpeg -f concat -safe 0 -i /tmp/concat.txt -c copy /tmp/combined.mp4

# Crossfade between clips (re-encode, more complex)
ffmpeg -i /tmp/clip1.mp4 -i /tmp/clip2.mp4 -filter_complex \
  "[0:v][0:a][1:v][1:a]xfade=transition=fade:duration=0.5:offset=5[vout][aout]" \
  -map "[vout]" -map "[aout]" /tmp/crossfade.mp4
```

### 8. Final export

Ensure h.264 encoding at target 1080×1920 for platform compatibility:

```bash
ffmpeg -i /tmp/overlay.mp4 -vf "scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2:black" \
  -c:v libx264 -preset fast -crf 23 -c:a aac -b:a 128k \
  /tmp/short_final.mp4
```

## Complete Pipeline (One-Shot)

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

## Verification

```bash
# Check final short
ffprobe -v error -show_entries stream=width,height,codec_name,duration \
  -of default=noprint_wrappers=1 /tmp/short_final.mp4

# File size
ls -lh /tmp/short_final.mp4

# Visual check — play with ffplay if available
# ffplay /tmp/short_final.mp4
```

## Pitfalls

- **crop vs scale**: Crop removes edges (for horizontal→vertical conversion). Scale changes resolution. Don't confuse them.
- **atempo cap**: Audio pitch shift caps at 3.0. Chain `atempo=3.0,atempo=2.0` for 6×.
- **Font path**: `drawtext` needs an explicit `fontfile` on headless servers. Default Debian: `/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf`
- **Concat compatibility**: `-c copy` only works if all clips have identical codec/resolution. Otherwise use re-encode.
- **Encoding time**: x264 `preset=fast` vs `preset=veryfast` trade quality for speed. `preset=ultrafast` for quick drafts.
- **Pixel format**: Always add `-pix_fmt yuv420p` for maximum player compatibility.

## Reference files

- `references/jav-short-creation.md` — Session example: creating a JAV compilation short from missav.ws video
- `references/hls-surrit-download.md` — HLS segment download from surrit.com CDN (missav.ws backend), with UUID extraction, quality selection, and TS-in-disguise segment handling
