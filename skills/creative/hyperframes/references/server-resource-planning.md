# Server Resource Planning for HyperFrames Rendering

When running HyperFrames on a limited server (not a developer workstation), resource constraints matter. This document covers CPU/memory budgeting, concurrent worker limits, and multi-worker pipeline patterns.

## Typical Server Spec

| Resource | Example Value | Notes |
|----------|--------------|-------|
| CPU      | 4 cores      | Each render consumes ~25-30% of one core |
| RAM      | 15 GB        | ~500MB per render + ~10GB free for system |
| Disk     | 230+ GB      | ~2.6 MB per 3m30s render at 1080x1920 |
| GPU      | None / CPU   | HyperFrames renders via headless Chrome (CPU only) |

## Single Render Resource Usage

| Resource | Per Render | For 6-scene 3.5min video |
|----------|-----------|--------------------------|
| CPU      | 25-30% of 1 core | ~3m30s at ~30% |
| RAM      | ~500 MB          | Chrome headless + page |
| Disk     | ~2.6 MB          | Final MP4 at draft quality |
| Time     | 1-4 min          | Depends on FPS, quality, scene count |

## Concurrent Render Limits

| Workers | CPU Usage | Risk Level | Notes |
|---------|-----------|------------|-------|
| 1       | ~25-30%   | ✅ Safe    | Fastest individual render |
| 2       | ~50-60%   | ✅ Safe    | Good for parallel previews |
| 3       | ~75-85%   | ⚠️ Moderate | Monitor for throttling |
| 4+      | ~100%+    | ❌ High    | System becomes unresponsive; renders slow way down |

**Rule of thumb:** Max 3 concurrent HyperFrames renders on a 4-core server. Beyond that, CPU contention increases render time proportionally.

## Multi-Worker Pipeline Design

For complex video production, split work across specialized workers running in parallel — they use different resources so they don't compete:

| Worker | Role | CPU | RAM | Dependencies |
|--------|------|-----|-----|-------------|
| Analyst | Trend analysis, content research | 5-10% | 500MB | None |
| Storyteller | Script writing, scene breakdown | 2% | Minimal | Analyst output |
| Producer | HyperFrames render | 30% + GPU | 500MB | Storyteller script |
| Tester | QA, audio sync check, visual review | 5-10% | 300MB | Producer output |

**Total CPU if all 4 run simultaneously: ~42-52%** — well within a 4-core server's capacity because only Producer (Worker 3) is heavy.

## Audio Isolation

If the rendered MP4 contains unwanted audio (system sounds, reference video audio, overlapping tracks):

```bash
# Check what audio streams exist
ffprobe -v error -show_entries stream=index,codec_type:stream_tags=language rendered.mp4

# Strip all audio
ffmpeg -i rendered.mp4 -c:v copy -an silent-video.mp4

# Mix TTS WAV files into a single clean track
ffmpeg -i "concat:assets/s01.wav|assets/s02.wav|assets/s03.wav|assets/s04.wav|assets/s05.wav|assets/s06.wav" -acodec copy clean-tts.wav

# Replace video audio with clean TTS
ffmpeg -i silent-video.mp4 -i clean-tts.wav -c:v copy -c:a aac -b:a 192k final.mp4
```

## Optimal Rendering Schedule

- **Draft renders** (quick iterations): `--quality draft --fps 24` — ~1-2min per 3min video
- **Final renders** (delivery): `--quality high --fps 30` — ~4-6min per 3min video
- **Batch renders**: Max 3 in parallel, queue the rest
- **Overnight batches**: Schedule sequentially with cron
