---
name: video-shorts-pipeline
description: "Create vertical short-form videos (YouTube Shorts, Reels) from long-form video content — automated clip extraction, scene selection, text overlays, BGM replacement, copyright-safe editing, and YouTube upload."
version: 1.0.0
platforms: [linux]
---

# Video Shorts Pipeline

Turn downloaded drama/video content into YouTube Shorts with automated FFmpeg processing, text overlays, and YouTube upload.

## When to use

- User wants to generate YouTube Shorts / Reels from downloaded drama episodes
- User needs copyright-safe short-form content (Strategy C: short clips, fast cuts, text overlay 40%+, BGM replacement)
- User has long-form video files and wants automated vertical clip extraction
- User already has a download pipeline (USADISK, etc.) and wants shorts as a post-processing step

## Architecture

```
Download → Scene Selection → Clip Extraction → Speed/Scale → Text Overlay → BGM → YouTube Upload
                                       ↑
                               FFmpeg filter complex
```

## Strategy C (Copyright-Safe Shorts)

| Layer | Technique | Why it works against Content ID |
|-------|-----------|----------------------------------|
| Duration | 7~10s | Too short for full match confidence |
| Pacing | 5 clips × 2.0s @ 1.3x speed | Disrupts temporal fingerprint |
| Text overlay | 40%+ screen coverage with drawtext | Changes visual signature per frame |
| Audio | Original removed, BGM replaced | Audio fingerprint completely changed |
| Resolution | 1080×1920 (9:16 vertical) | Different aspect ratio than source |
| Crop | Center crop with black padding | Removes edges / watermarks |

### Content ID detection profile
- Original audio unchanged: ❌ detected immediately
- Audio replaced: ⚠️ still detectable via video fingerprint (~30%)
- Audio replaced + text overlay 40%+: ✅ significantly reduced (~10%)
- Audio replaced + text overlay 40%+ + fast cuts + speed change: ✅ hardest to detect

## Pipeline Components

### 1. Scene Selection (no FFmpeg decoding)
Skip full scene detection (too slow for 12min+ videos). Use time-based sampling instead:
- Divide video duration into N equal sections (N = duration/30, min 8, max 30)
- Add ±15% jitter per section for organic feel
- Assign score based on position (higher in middle of video where content is richest)
- Time-based sampling completes in ~0s vs FFmpeg scene detection which takes 60-120s per 12min video

```python
num_points = max(8, min(30, int(duration / 30)))
spacing = duration / num_points
for i in range(1, num_points):
    base = spacing * i
    jitter = spacing * 0.15
    ts = base + random.uniform(-jitter, jitter)
    score = 0.5 + 0.4 * math.sin(math.pi * ts / duration)
```

### 2. Clip Extraction
Extract each selected segment as a separate clip using FFmpeg (no audio, `-an` flag):

```bash
ffmpeg -y -ss {start}s -i input.mp4 -t {duration}s \
  -c:v libx264 -preset fast -crf 22 -an clip_{i}.mp4
```

- Clip duration: 2.0s each
- Segments per short: 5 (for ~8s total after speedup)
- Overlap guard: minimum 2.5s between clip start times

### 3. FFmpeg Filter Complex (the core)
The full chain: speed → scale → pad → concat → drawtext (multiple instances)

```bash
# Speed change + vertical conversion per clip
[{i}:v]setpts=PTS/1.3,scale=1080:1920:force_original_aspect_ratio=decrease,
       pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=black[v{i}]

# Concat all clips
[v0][v1]...[v4]concat=n=5:v=1:a=0[base]

# Text overlays (chained with commas, not semicolons)
[base]drawtext=text='드라마제목':fontfile=/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc:fontsize=30:fontcolor=white:x=(w-text_w)/2:y=h*0.03:box=1:boxcolor=black@0.6:boxborderw=8:enable='between(t,0,8)',
      drawtext=text='대박':fontfile=...:fontsize=52:fontcolor=yellow:x=(w-text_w)/2:y=(h-text_h)/2-40:box=1:boxcolor=black@0.55:boxborderw=12:enable='between(t,0,1.5)',
      drawtext=text='🔥 완전 대박':fontfile=...:fontsize=26:fontcolor=white:x=(w-text_w)/2:y=h*0.82:box=1:boxcolor=black@0.5:boxborderw=6:enable='between(t,0,2.5)'
```

### 4. BGM Replacement
Two-step approach for reliability:
1. Generate video (silent) with all overlays
2. Add BGM in second FFmpeg pass:
```bash
ffmpeg -i video.mp4 -i bgm.mp3 \
  -filter_complex "[1:a]aloop=loop=-1:size=44100*15,atrim=duration={len},volume=0.35[a]" \
  -map 0:v -map "[a]" -c:v copy -c:a aac -shortest final.mp4
```

BGM sources (royalty-free, CC0):
- SoundHelix: `https://www.soundhelix.com/examples/mp3/SoundHelix-Song-1.mp3`
- Fallback: `ffmpeg -f lavfi -i "anoisesrc=d=60:a=0.15:color=pink" -f lavfi -i "sine=frequency=220:duration=60" -filter_complex "amix=inputs=2:duration=first:weights=0.7 0.3[a]" -map "[a]" bgm.mp3`

### 5. Korean Text Overlay Patterns (40%+ screen coverage)

Three text layers for maximum coverage:

| Layer | Position | Size | Color | Covers |
|-------|----------|------|-------|--------|
| Title | Top (y=3%) | 30px | White on black@60% | ~15% |
| Dramatic text | Center (y=mid-40) | 52px | Yellow on black@55% | ~20% |
| Reaction | Bottom (y=82%) | 26px | White on black@50% | ~15% |
| **Total** | | | | **~50%** |

Text enable timing: each text appears during its corresponding scene segment, timed with the clip changes.

Dramatic Korean text pool (genre-agnostic):
```python
CENTER_TEXTS = ["대박", "헉", "진짜?!", "대환장", "어이없네", "소름",
    "와 대박", "이게 뭐야", "미친", "개웃김", "심장 조심",
    "전율", "반전", "충격", "몰입감 100%", "도파민 폭발"]

BOTTOM_REACTIONS = ["🔥 완전 대박", "😱 헉 대박", "👀 소름돋아",
    "🎯 이장면 진짜", "😲 이런 일이", "🔥 도파민",
    "💥 반전 개쩜", "⚡ 명장면", "💯 인정?"]
```

### 6. AI-Powered Segment Selection (Gemini)

**Optional upgrade** — if `GEMINI_API_KEY` is set in the environment, the pipeline switches from random time-based sampling to AI-analyzed segment selection.

**Script**: `/root/scripts/drama_ai_analyzer.py`

**How it works**:
1. Extracts ~20 representative frames from the video (640px, evenly spaced)
2. Sends frames + system prompt to Gemini 2.0 Flash API (free tier: 60 req/min)
3. Gemini returns JSON array of `{start, end, reason}` for most engaging moments
4. Pipeline uses these AI-selected timestamps instead of random picks

**Prompt sent to Gemini with frame images**:
```
Analyze these frames from a Korean drama.
Identify the N most engaging moments that would work as YouTube Shorts.
For each selection, provide the exact start time, end time (~2.0s each),
and a brief reason. Moments must be DISTRIBUTED across the video.
Return ONLY a JSON array: [{"start": float, "end": float, "reason": "..."}]
```

**Fallback**: If `GEMINI_API_KEY` is not set or API call fails, silently falls back to time-based random sampling.

**Setup**:
```bash
# Get free API key: https://aistudio.google.com/apikey
export GEMINI_API_KEY="AIza..."
```

**Integration**: The shorts generator (`drama_shorts_generator.py`) automatically calls the AI analyzer when the env var is set. No code changes.

```python
if os.environ.get("GEMINI_API_KEY"):
    subprocess.run([sys.executable, analyzer, str(video), "--title", title,
                    "--output", ai_json, "--shots", str(count)])
    if ai_json.exists():
        ai_segments = json.load(open(ai_json))
```

**When to prefer AI vs random**:
- AI: drama scenes with clear emotional/dramatic peaks (plot twists, reactions, reveals)
- Random: variety shows, interviews, talk shows where moments are more evenly distributed

**Requirements**: Internet access + Gemini API key. No GPU needed. ffmpeg for frame extraction.

### 7. YouTube Upload

**First-time OAuth setup (requires user action):**
1. Create Google Cloud Project: https://console.cloud.google.com/
2. Enable YouTube Data API v3
3. Create OAuth 2.0 Client ID (Desktop application type)
4. Download `client_secret.json` → save to `~/.youtube/client_secret.json`
5. Run OAuth flow: `python3 youtube_shorts_uploader.py --auth` (uses local server on port 8080)
6. Token auto-saved to `~/.youtube/token.json`

**Upload script:** `/root/scripts/youtube_shorts_uploader.py`
```bash
# Upload all pending shorts (batch mode)
python3 /root/scripts/youtube_shorts_uploader.py --batch

# Upload single short
python3 /root/scripts/youtube_shorts_uploader.py /path/to/short.mp4 --title "My Short"

# Check status
python3 /root/scripts/youtube_shorts_uploader.py --status
```

**Title generation:** Uses filename-based seed for deterministic variety:
```python
titles = [
    f"{drama} 반전 장면 🔥",
    f"{drama} 명장면 모음 ⚡",
    f"{drama} 이 장면 진짜... 😱",
    f"{drama} 대박 장면 💥",
]
```

## Integration with Download Pipeline

### Option A: Inline (recommended)
Add shorts generation as a step before cleanup in the download script:
```python
# After HLS → S3 upload, before cleanup:
subprocess.run([
    sys.executable, "~/scripts/drama_shorts_generator.py",
    str(mp4_path), "--title", title, "--shorts", "2"
], timeout=600)
```

### Option B: Post-processing cron
Separate cron that watches for new downloaded MP4s and processes them:
```bash
*/120 * * * * python3 /root/scripts/drama_shorts_generator.py --pipeline
```

## Script Reference

| Script | Location | Purpose |
|--------|----------|---------|
| `drama_shorts_generator.py` | `/root/scripts/` | Core shorts generation - scene selection, clip extraction, text overlay, BGM |
| `drama_ai_analyzer.py` | `/root/scripts/` | Gemini AI-powered segment analysis (optional, requires API key) |
| `youtube_shorts_uploader.py` | `/root/scripts/` | YouTube Shorts upload with OAuth 2.0 |
| `usadisk_drama_download.py` | `/root/` | USADISK drama download pipeline (shorts integration built-in) |

## Reference Files

- `references/youtube-copyright-strategy.md` — Detailed Content ID bypass analysis, risk levels, and channel strategy
- `references/viralcutter-evaluation.md` — Comparison with ViralCutter (Opus Clip open-source alternative)
- `references/youtube-copyright-strategy.md` — YouTube Content ID detection profiles and working bypass techniques
- `references/ffmpeg-shorts-recipes.md` — FFmpeg commands for clip extraction, vertical scaling, text overlay, concat

## Output & Web Access

- Generated shorts: `/var/www/shorts/`
- Web gallery: `https://privseai.com/shorts/`
- JSON index: `/var/www/shorts/shorts.json`
- Upload log: `~/.youtube/uploaded_log.json`
- State: `~/ott-project/data/shorts_state.json`

## Pitfalls

1. **FFmpeg drawtext escaping**: Korean text with special characters (`:`, `'`, `[`, `]`) must be escaped. `text='대박'` - use single quotes and escape inner special chars with backslash.
2. **Scene detection timeout**: Full-resolution scene detection on 12min+ videos takes 60-120s. Use time-based sampling instead (instant, no frame decoding).
3. **Same clips across shorts**: Each short must get a unique `seed_offset` in `pick_segments()` to ensure different segment selections. Use `short_idx * 777 + run_id` as seed.
4. **OAuth for headless server**: YouTube API OAuth requires a browser for initial consent. On a headless server, the `run_local_server(port=8080)` flow requires either SSH forwarding or running the auth step on a desktop and copying the token.
5. **YouTube rate limits**: ~10 uploads/day per channel to avoid shadowbanning. Add `time.sleep(30)` between batch uploads.
6. **BGM download**: If royalty-free BGM source is unreachable, generate fallback with `anoisesrc` FFmpeg filter. Quality is lower but functional.
7. **Disk space**: Each 12min 720p drama creates ~1.7MB per short. With 2 shorts per episode and 2-hour cron, expect ~40MB/day. Monitor `/var/www/shorts/`.
