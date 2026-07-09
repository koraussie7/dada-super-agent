# DB→Video Slideshow Pipeline

Create YouTube Shorts / TikTok vertical videos directly from structured SQLite data. Uses PIL for frame generation, TTS for narration, and ffmpeg for composition.

## When to Use

- You have structured data (places, restaurants, tips) in a SQLite DB
- You want automated short-form video content without filming
- Target: YouTube Shorts, TikTok, Instagram Reels (9:16 vertical)

## Pipeline Steps

```
DB Row → Frame Images (PIL) → TTS Audio → ffmpeg Combine → MP4
```

## Frame Template (vertical 1080×1920)

### Font Setup

Korean text rendering requires a Korean-supporting TTF font:

```python
FONT_PATHS = [
    '/usr/share/fonts/truetype/nanum/NanumGothic.ttf',
    '/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf',
    '/usr/share/fonts/truetype/noto/NotoSansKR-Regular.otf',
    '/usr/share/fonts/truetype/noto/NotoSansKR-Bold.otf',
]
```

Always add a **text shadow** (draw same text at x+2, y+2 in black) for readability on photo backgrounds.

### 4-Frame Layout

| # | Style | Content | Duration |
|---|-------|---------|----------|
| 1 | Solid dark bg | Emoji + Category + Name (bold) + Rating | 3s |
| 2 | Photo bg | Name + ⭐Rating + 💵Price + Address + Hours + Description | 4s |
| 3 | Solid dark bg | 💡 Tip text + Channel URL | 3s |
| 4 | Photo bg (opt) | Closing CTA | 3s |

### Gradient Overlay

When using photo backgrounds, draw a dark gradient at the bottom for text readability:

```python
for y in range(h - 300, h):
    alpha = int(180 * (1 - (y - (h - 300)) / 300))
    draw.rectangle([0, y, w, y], fill=(0, 0, 0))
```

## TTS Narration Script Generation

Compose from DB fields. Keep under 200 characters for 10-12s duration:

```python
parts = [
    f"다낭 {cat_name} {name}입니다.",
    f"{'주소는 ' + addr + '입니다. ' if addr else ''}",
    f"{'영업시간은 ' + hours + '입니다. ' if hours else ''}",
    f"{'평점은 ' + str(rating) + '점입니다. ' if rating else ''}",
    f"{desc + '. ' if desc else ''}",
    f"{tips + '. ' if tips else ''}",
    f"더 많은 정보는 [URL] 에서 확인하세요.",
]
narration = ''.join(parts)
```

**Duration rule of thumb:** ~10.3 chars/second = ~100 chars for 10s target with Korean TTS.

### TTS → MP3 Conversion

```bash
# After generating with text_to_speech tool:
ffmpeg -i narration.ogg -c:a libmp3lame -b:a 64k narration.mp3

# Check length:
ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 narration.mp3
```

## ffmpeg Composition

### 1. Create concat file with frame durations

```
file 'frame_000.png'
duration 3
file 'frame_001.png'
duration 4
file 'frame_002.png'
duration 3
file 'frame_003.png'
duration 3
```

The last frame needs a repeat entry (ffmpeg concat demuxer quirk):
```
file 'frame_003.png'
```

### 2. Build video track

```bash
ffmpeg -y -loglevel error -f concat -safe 0 -i frames_concat.txt \
  -vf "fps=30,format=yuv420p" \
  -c:v libx264 -preset medium -crf 23 \
  -pix_fmt yuv420p temp_video.mp4
```

### 3. Add narration audio

```bash
ffmpeg -y -loglevel error \
  -i temp_video.mp4 -i narration.mp3 \
  -c:v copy -c:a aac -b:a 64k \
  -shortest -map 0:v:0 -map 1:a:0 \
  output/danang_final.mp4
```

-Set `-shortest` to trim video to match narration duration.
-Always use `-map 0:v:0 -map 1:a:0` to explicitly select streams (avoids ffmpeg guessing wrong).

## Output Specs

| Property | Value |
|----------|-------|
| Resolution | 1080×1920 (vertical) |
| FPS | 30 |
| Codec | H.264 (libx264) |
| Audio | AAC 64kbps |
| Duration | 9-14s (optimal for Shorts) |
| Size | ~800KB-2MB per video |

## Integration with Pipeline

Place generated MP4 files in the watch directory (`/root/danang-videos/`). The watcher script (see `scripts/watch_and_upload.py`) picks them up and uploads automatically via cron.

## Pitfalls

1. **Emoji in PIL** — PIL's FreeType does not render emoji. Use ASCII alternatives: `★` not `⭐`, `[$$$]` not `💰 $$$`. Strip emoji from badge text and info strings.

2. **Narration duration mismatch** — if narration is shorter than frame sequence, `-shortest` clips the video. If longer, the video loops the last frame. Always match durations within 1-2s.

3. **Missing Korean font** — Without a Korean TTF, `textbbox()` measurements are wrong and text renders as boxes. Always install `fonts-nanum` or `fonts-noto-cjk`:
   ```bash
   apt-get install -y fonts-nanum fonts-noto-cjk
   ```

4. **Concat demuxer last-frame quirk** — The ffmpeg concat demuxer requires the last frame entry TWICE (once with duration, once without). Omitting the trailing entry drops the last frame.

5. **File naming for auto-matching** — The watcher uses filename keyword matching against DB entries. For reliable matching, encode place ID: `place_01_miquang.mp4`. Simple Korean filenames often get mangled in transit.
