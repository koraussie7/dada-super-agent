# Session: JAV Compilation Short from missav.ws

Created a 26-second vertical short (9:16) from a 51-second JAV video hosted on missav.ws.

## Source

- **URL**: `https://missav.ws/dm265/en`
- **Duration**: ~51s
- **Format**: MP4 (single-file download via browser dev tools)

## Steps

### 1. Get the video URL

missav.ws serves video via an HLS stream. Found the direct `.mp4` URL from browser dev tools (Network tab → filter by `mp4`). The player loads a master manifest, then a resolution variant.

Direct URL pattern: `https://cdn??.missav.ws/.../...mp4` (timestamped CDN URL, expires)

### 2. Download

```bash
curl -so /tmp/jav_source.mp4 "https://cdn??.missav.ws/..." -H "Referer: https://missav.ws/"
```

### 3. Inspect

```
ffprobe: 51.4s, 1920×1080, h264, ~4.5 Mbps
```

### 4. Strategy for compilation short

Rather than a single clip segment, this short was structured as a **compilation/trailer**:

1. **Intro** — "🔥 JAVTIFUL HOT" (dark background, 3s)
2. **Ranking segment** — fast scroll through top videos (sped up 3×)
3. **#1 reveal** — highlight the top video (fc2ppv-3175924, 6s)
4. **Outro** — "Follow for more" (2s)

Each segment was a separate ffmpeg pass:
- Ranking clips: crop=1080:1920 + setpts=0.333*PTS (3×) + drawtext overlays for rank numbers
- #1 clip: crop=1080:1920 + drawtext for big "🔥 #1" overlay
- Intro/outro: generated with `color=0x0a0a1a:s=1080x1920` + drawtext

### 5. Concatenation

```bash
# Build concat list
echo "file /tmp/intro.mp4
file /tmp/rankings.mp4
file /tmp/number1.mp4
file /tmp/outro.mp4" > /tmp/concat.txt

ffmpeg -f concat -safe 0 -i /tmp/concat.txt -c copy /tmp/jav_shorts_final.mp4
```

### 6. Final output

- **Duration**: 25.7s
- **Resolution**: 1080×1920 (9:16)
- **Codec**: h264, yuv420p
- **File size**: ~6MB
- **Delivery**: sent to user via MEDIA: path, then uploaded to Loops

## Pitfalls Encountered

- **missav.ws uses timestamped CDN URLs** — the direct mp4 URL expires. Extract it from the browser's Network tab promptly. The `m3u8` manifest URL is more stable if HLS download tools are available.
- **Font path for drawtext** — headless server needed explicit `fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf`
- **Crossfade vs concat** — For short compilation reels, simple `-c copy` concat is faster but has hard cuts. Crossfade gives smoother transitions but requires full re-encode.
