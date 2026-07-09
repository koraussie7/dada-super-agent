# Drama Shorts Generation Pipeline

Generate YouTube Shorts from drama videos (Korean TV dramas from USADISK) using **audio-based drama detection** (primary, no API key).

**Scripts:**
- `/root/scripts/drama_shorts_generator.py` — Main generator (integrates audio detection before scene-based fallsback)
- `/root/scripts/drama_audio_detector.py` — Audio-based drama moment detection (no API key, primary method)
- `/root/scripts/drama_ai_analyzer.py` — Gemini AI-based segment analysis (deprecated — persistent free-tier quota issues)

## Strategy C: Shorts Parameters

| Parameter | Value |
|-----------|-------|
| Length | 7-10 seconds |
| Scenes | 5 consecutive scenes per short |
| Clip duration | 2.0s each (before speedup) |
| Speed | 1.3x playback |
| Resolution | 1080×1920 (vertical 9:16, pad=black) |
| Text overlay | Top: drama title (30px), Center: dramatic phrase (52px yellow), Bottom: reaction (26px) |
| Audio | Original removed, CC0 BGM added (volume 0.35) |
| Scene selection | **Audio RMS analysis** → loudest peaks = dramatic moments |

## Pipeline Flow

```
USADISK Drama Download (2h cron, /root/usadisk_drama_download.py)
  → 720p MP4 download
  → HLS transcode → S3 upload
  → SHORTS GENERATION (before cleanup):
     ① Audio RMS analysis (FFmpeg PCM extraction at 16kHz → Python struct.parse)
     ② Top 5 loudest segments selected (smoothed local maxima)
     ③ Clips extracted (2s each at detected timestamps)
     ④ Speed up (1.3x) + scale to 1080×1920 + pad=black
     ⑤ Text overlays (FFmpeg drawtext with Korean NotoSerifCJK font)
     ⑥ BGM added (SoundHelix CC0 track, looped to match duration)
     ⑦ Saved to /var/www/shorts/
  → Local file cleanup
```

## Audio Drama Detection (PRIMARY Method)

**No API key needed. Works completely offline.** This is the default and only active method in the generator (Gemini was removed from the pipeline due to persistent free-tier rate limits).

### How It Works

1. **Audio Extraction**: FFmpeg extracts audio as 16kHz mono PCM WAV (`pcm_s16le`, 1 channel, 16000 Hz, max 600s). Takes ~10s for a 12-minute video.
2. **RMS Analysis**: Python `struct.unpack('<h', ...)` reads raw 16-bit PCM samples from the WAV file (skipping 44-byte header). Decimates by 10x (1600→160 samples/sec). Computes RMS in 0.5s sliding windows. Normalizes to 0.0-1.0 range.
3. **Peak Detection**: Smoothed with 2s moving window (`window=4` half-windows). Finds local maxima where the current window value equals the max in a `min_spacing_samples`-sized neighborhood and exceeds 50% of the global maximum RMS.
4. **Selection**: Picks top `segment_count` peaks sorted by score with minimum spacing (`duration / (count + 1)`). Results sorted chronologically for natural scene flow.

### Key Parameters

```python
# drama_audio_detector.py defaults:
decimation = 10          # Analyze every 10th PCM sample
window_seconds = 0.5     # RMS analysis window (0.5s each)
smooth_window = 2.0      # Smoothing window for peak detection
threshold = 0.5          # 50% of max RMS (lower = more sensitive, more segments)
min_spacing = duration/6 # Minimum gap between selected segments
extract_max = 600        # Max video length analyzed (seconds)
```

### Why Raw PCM Beats FFmpeg astats

| Method | Time for 12min video | Issue |
|--------|---------------------|-------|
| FFmpeg `astats=metadata=1:reset=100` | 120s+ (timeout) | FFmpeg outputs each frame's stats to stderr — extremely slow for long videos |
| FFmpeg extract WAV + Python struct | ~15s (10s extract + 5s parse) | Fast. No GPU needed. Pure CPU math on 1.5MB buffer. |

## Gemini AI Analysis (DEPRECATED)

Gemini 2.0 Flash was evaluated but free-tier quota issues made it unreliable for production:
- **Daily limit**: 1,500 requests/day for Gemini 2.0 Flash on free tier
- **Rate limit**: 60 req/minute
- **No billing, no quota**: Without a billing-enabled Google Cloud project, `limit: 0` for free tier (the API key is valid but literally 0 requests are allocated)
- **Per-project, not per-key**: Multiple API keys on the same project share the same daily quota

The `drama_ai_analyzer.py` script still exists for reference but is **not called** from the main generator pipeline.

**To re-enable**: Re-add the Gemini call block to `process_video()` in `drama_shorts_generator.py`. Requires a valid GEMINI_API_KEY project with billing enabled (even for free tier) or sufficient daily quota remaining.

## Web Gallery

Generated shorts are available at:
```
https://privseai.com/shorts/
```

Served via Caddy with:
- Auto-generated `shorts.json` index (sorted by mtime, newest first)
- HTML gallery page with hover-to-play muted video previews
- Dark theme, grid layout, metadata per card

### Caddy Route

Added to `/etc/caddy/Caddyfile`:
```
handle_path /shorts/* {
    root * /var/www/shorts
    file_server
}
```

## ⚠️ Known Issue: Audio Mix Failure (Silent Output)

**Symptom:** Every short is generated as **silent video** with the log line:
```
⚠️ Audio mix failed, using silent video as fallback
```

**What's happening:** The generator's final FFmpeg command that mixes narration TTS + BGM + original audio (or subtitle burn-in) fails, and the catch block falls through to saving the video-only stream without any audio track. The resulting MP4 files have **no audio stream at all** (`ffprobe` returns empty for `-select_streams a:0`).

**Impact scale:** This affects **100% of generated shorts** — not occasional, not per-video. Every invocation produces only silent output regardless of source video, narration content, or BGM track.

### Diagnosis Commands

```bash
# Check if a short has audio
ffprobe -v error -select_streams a:0 -show_entries stream=codec_name \
  -of default=noprint_wrappers=1:nokey=1 /var/www/shorts/short_*.mp4
# Empty output = no audio stream

# Get detailed ffmpeg error (re-run the mix step manually)
ffmpeg -i video_no_audio.mp4 -i /root/shorts_bgm.mp3 \
  -filter_complex "[1:a]aloop=loop=-1:size=44100*15,atrim=duration=7.7,volume=0.35[a]" \
  -map 0:v -map "[a]" -c:v copy -c:a aac -shortest test_output.mp4 2>&1
```

### Possible Root Causes

| Cause | Likelihood | Evidence |
|-------|-----------|----------|
| **FFmpeg `amix` filter syntax error** | High | The mix command may fail if one input has 0 duration or mismatched sample rates |
| **Narration TTS file missing or corrupt** | Medium | If edge-tts or TTS step fails silently, the audio input file may be 0-byte or missing |
| **BGM file unreachable or short** | Medium | `/root/shorts_bgm.mp3` may not exist, be corrupt, or be shorter than expected |
| **FFmpeg version / codec mismatch** | Low | Some FFmpeg builds reject certain AAC encoder settings on headless servers |

### Workaround (Post-Process)

Add audio to already-generated silent shorts in a second pass:

```bash
# Option A: Add BGM only (fastest, no re-encode of video)
ffmpeg -i silent_short.mp4 -i /path/to/bgm.mp3 \
  -filter_complex "[1:a]aloop=loop=-1:size=44100*15,atrim=duration=7.7,volume=0.35[a]" \
  -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 128k -shortest \
  /var/www/shorts/fixed_short.mp4

# Option B: Handle the BGM not found case
if [ ! -f /root/shorts_bgm.mp3 ]; then
  ffmpeg -y -f lavfi -i "anoisesrc=d=60:a=0.15:color=pink" \
    -f lavfi -i "sine=frequency=220:duration=60" \
    -filter_complex "[0:a][1:a]amix=inputs=2:duration=first:weights=0.7 0.3[a]" \
    -map "[a]" /root/shorts_bgm.mp3
fi
```

### Fix Path (Generator-Level)

To fix the root cause in `drama_shorts_generator.py`, look at the `add_audio()` or final composition method. Likely fixes:

1. **Check all audio inputs exist** before calling ffmpeg
2. **Use a two-pass approach** — generate silent video first, then add audio in a separate FFmpeg call
3. **Capture stderr** from the failing FFmpeg command and log it for diagnosis
4. **Fall back to generated BGM** (`anoisesrc` + `sine`) if the primary BGM file is missing

### Status (last checked: 2026-07-07)

- 🔴 All 6 shorts from this run are silent
- 🟡 Previous runs (Jun 17-19) had the same issue
- 🟢 Video content (scenes, text overlays) is correctly generated — only audio is missing

## Integration Points

- **USADISK download pipeline** (`/root/usadisk_drama_download.py`): Lines 502-524 call shorts generator after download+HLS+S3 upload, BEFORE cleanup. The generator runs synchronously (600s timeout).
- **YouTube upload**: `/root/scripts/youtube_shorts_uploader.py` uses `~/.youtube/uploaded_log.json` to track uploaded shorts from `/var/www/shorts/`
- **Cron**: Drama download runs every 2h via Hermes cron (job_id: ec135a2a67e1). Shorts generation is part of that cron job.
- **State tracking**: `/root/ott-project/data/shorts_state.json` tracks generated shorts per run with timestamps

## Usage

```bash
# Single video
python3 /root/scripts/drama_shorts_generator.py /tmp/drama.mp4 --title "드라마명" --shorts 2

# Audio detector standalone
python3 /root/scripts/drama_audio_detector.py /tmp/drama.mp4 --segments 5 --dry-run

# Pipeline mode (process recent downloads before cleanup)
python3 /root/scripts/drama_shorts_generator.py --pipeline
```

## Text Overlay Font

The generator uses `/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc` (Noto Serif CJK KR Bold). Installed by default on Ubuntu. The drawtext filter escapes colons, brackets, and quotes properly for FFmpeg.
