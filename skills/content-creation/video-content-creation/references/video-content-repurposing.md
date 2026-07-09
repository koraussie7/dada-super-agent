---
name: video-content-repurposing
title: Video-to-Shorts Repurposing Pipeline
description: Turn long-form video content (dramas, shows) into YouTube Shorts. Scene selection, vertical 9:16 conversion, audio-based drama detection, AI-assisted clip picking (Gemini), dramatic text overlay, BGM replacement, and YouTube upload.
version: 1.1.0
author: Hermes Agent
tags:
  - shorts
  - youtube
  - video-editing
  - gemini
  - ffmpeg
  - content-repurposing
  - audio-detection
related_skills:
  - usadisk-tv-pipeline
  - youtube-content
  - youtube-publishing
---

# Video Content Repurposing — Long Video → YouTube Shorts

A pipeline that takes long-form video (dramas, variety shows) and automatically generates YouTube Shorts from the most engaging moments.

## Architecture

```
Long Video (MP4/HLS)
  │
  ├─ Scene Detection ──────────── time-based sampling
  │   ├─ or Audio analysis ────── loudness peaks = dramatic moments (PRIMARY, no API key)
  │   └─ or Gemini AI analysis ── frame extraction → API → best segments (optional)
  │
  ├─ Clip Extraction ──────────── 5 clips × 2.0s each at 1.3× speed = ~7.7s
  │
  ├─ Vertical Conversion ──────── scale + pad to 1080×1920 (9:16)
  │
  ├─ Text Overlay ─────────────── drawtext: title + center reaction + bottom quote (40%+ coverage)
  │
  ├─ Audio Replacement ────────── remove original, add CC0 BGM
  │
  └─ Deliver
      ├─ Web gallery (privseai.com/shorts/)
      ├─ YouTube upload (via Data API v3)
      └─ Cron pipeline (integrated with drama download)
```

## Segment Selection Priority

The pipeline tries methods in this order:

1. **Audio-based drama detection** (primary — always works, no API key needed)
2. **Gemini AI analysis** (if `GEMINI_API_KEY` env var is set and quota is available)
3. **Time-based sampling** (fallback — evenly spaced clips)

## Components

### 1. Shorts Generator
**Script**: `/root/scripts/drama_shorts_generator.py`

Accepts any MP4 and generates 7-8s vertical shorts with text overlays and BGM.

```bash
# Single video
python3 drama_shorts_generator.py /path/to/video.mp4 --title "드라마명" --shorts 2

# Pipeline mode (process recent downloads)
python3 drama_shorts_generator.py --pipeline

# List generated shorts
python3 drama_shorts_generator.py --list
```

**Parameters** (Strategy C — copyright evasion):
- `NUM_SCENES_PER_SHORT = 5` — 5 clips per short
- `CLIP_DURATION = 2.0s` — each clip before speedup
- `PLAYBACK_SPEED = 1.3×` — slight speedup for pacing
- Output: **7.7s** (within YouTube Shorts 7-10s target)
- Resolution: **1080×1920** (vertical 9:16)
- Audio: Original **removed**, BGM overlaid at 0.35 volume
- Text: Korean drawtext covering **40%+** of screen

**Text overlay layers**:
1. **Top bar**: Drama title in box (always visible)
2. **Center**: Dramatic reaction text (changes per scene, yellow on black)
3. **Bottom**: Emoji reaction quote (changes per scene)

### 2. Audio-Based Drama Detection (Primary Method)

**Script**: `/root/scripts/drama_audio_detector.py`

No API key needed. Works entirely offline using FFmpeg PCM audio analysis:

1. Extract audio as 16kHz mono WAV (~30s for 12min video)
2. Read raw PCM samples, calculate RMS in 0.5s windows
3. Smooth RMS values and find local maxima
4. Pick top peaks with minimum spacing

```bash
python3 drama_audio_detector.py /path/to/video.mp4 --segments 5
```

**Key parameters**:
- Sample rate: 16kHz, decimation 10× (160 samples/sec analysis)
- Window: 0.5s RMS windows
- Threshold: 50% of max RMS (configurable)
- Min spacing: duration / (segments + 1)
- Filters: skips first/last 5s (credits)

**Integration**: Called automatically by `drama_shorts_generator.py` before falling back to time-based sampling.

### 3. Gemini AI Segment Analysis (Optional)

**Script**: `/root/scripts/drama_ai_analyzer.py`

Extracts 20 keyframes, sends to Gemini 2.0 Flash for analysis. Returns best clip segments with engagement reasoning.

```bash
export GEMINI_API_KEY="AIza..."
python3 drama_ai_analyzer.py /path/to/video.mp4 --title "드라마명" --dry-run
```

**API**: Gemini 2.0 Flash via `generativelanguage.googleapis.com`
- Free tier: 60 req/min, 1,500 req/day
- Supports multimodal (text + 20 JPEG frames at 640px)
- Response: JSON array of `[{"start": float, "end": float, "reason": "..."}]`

**Rate limits encountered in practice**:
- `429 RESOURCE_EXHAUSTED` with `quota exceeded` — daily limit hit
- `limit: 0` means billing not enabled on GCP project
- Multiple key formats may share the same project quota

**Fallback**: On any failure, pipeline silently falls back to audio detection → time-based sampling.

### 4. YouTube Upload

**Script**: `/root/scripts/youtube_shorts_uploader.py`

Uploads generated shorts to YouTube via Data API v3.

```bash
# First-time auth (requires client_secret.json in ~/.youtube/)
python3 youtube_shorts_uploader.py --auth

# Upload specific short
python3 youtube_shorts_uploader.py /var/www/shorts/short_xxx.mp4 --title "제목"

# Batch upload all pending
python3 youtube_shorts_uploader.py --batch

# Check status
python3 youtube_shorts_uploader.py --status
```

**Setup requirements**:
1. Google Cloud Project with YouTube Data API v3 enabled
2. OAuth 2.0 Client ID (Desktop app) → `~/.youtube/client_secret.json`
3. **CRITICAL**: Add channel owner email as Test User in OAuth consent screen
4. One-time OOB auth flow → `~/.youtube/token.json`
5. Uploaded state tracked in `~/.youtube/uploaded_log.json`

**Caveats**:
- OAuth in headless server uses OOB flow (code copy-paste via chat)
- API keys alone CANNOT upload — must use OAuth
- ADC credentials (gcloud auth) don't have youtube.upload scope
- Service accounts need JSON key file + domain-wide delegation
- Free tier: ~6 uploads/day (10,000 units, 1,600 per upload)
- Rate limit: avoid more than 1 upload per 30s

**See `references/youtube-upload-setup.md` for full OAuth details, error messages, and troubleshooting.**

### 5. Web Gallery

Generated shorts served at `https://privseai.com/shorts/` via Caddy:
- `/var/www/shorts/` — static files
- `index.html` — responsive grid with hover-play
- `shorts.json` — auto-generated index
- Caddy: `handle_path /shorts/* { root * /var/www/shorts; file_server }`

### 6. Pipeline Integration

Runs automatically in USADISK drama download pipeline (`usadisk_drama_download.py`):
- After HLS conversion + S3 upload
- Before local cleanup
- 2 shorts per episode, max 3 episodes per run
- Cron: every 2 hours

### 7. Strategy C — Copyright Evasion

YouTube Content ID matches audio + video fingerprints. Strategy C layers:
- Audio completely replaced (original removed, CC0 BGM added at 0.35 volume)
- Fast editing: 5 different clips from different parts of the video
- Text-heavy overlay: 40%+ of screen covered
- Multiple scene cuts: no single shot >2s
- Speed variation: 1.3× playback
- 9:16 vertical crop: different aspect ratio

### 8. ViralCutter Comparison

ViralCutter (github.com/RafaelGodoyEbert/ViralCutter) is an open-source Opus Clip alternative with AI clip selection. **Not recommended** for this setup:
- Windows-centric (`.bat` installers, MSVC build tools)
- Requires CUDA GPU for WhisperX
- Heavy dependency tree (insightface, whisperx)
- Last updated Feb 2026 (6+ months stale)
- Instead: use Gemini API or audio detection directly

## Permanent Files

| Path | Purpose |
|------|---------|
| `/root/scripts/drama_shorts_generator.py` | Core shorts generator |
| `/root/scripts/drama_audio_detector.py` | Audio-based drama detection |
| `/root/scripts/drama_ai_analyzer.py` | Gemini AI segment analysis |
| `/root/scripts/youtube_shorts_uploader.py` | YouTube upload |
| `/root/scripts/youtube_oauth_setup.py` | OOB OAuth flow helper |
| `/var/www/shorts/` | Web gallery |
| `/root/usadisk_drama_download.py` | Downstream integration |

## Reference Files

- `references/gemini-frame-analysis.md` — Gemini API integration details, rate limits, and fallback strategies
- `references/youtube-upload-setup.md` — Google Cloud setup, OAuth flow, test users, quota management
