---
name: video-shorts-repurposing
title: Video → YouTube Shorts Repurposing
description: Automatically generate YouTube Shorts from existing video content — scene sampling, vertical 9:16 conversion, multi-clip concat, text overlay (40%+ coverage), BGM replacement, strategy-C fast-cut editing.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [shorts, youtube, ffmpeg, video-editing, strategy-c, repurposing]
    related_skills: [usadisk-tv-pipeline, youtube-publishing, auto-content-pipeline]
---

# Video → YouTube Shorts Repurposing (전략 C)

Repurpose existing video content (dramas, variety shows, movies) into YouTube Shorts automatically. Strategy C: 7~10s extreme short clips, 2+ scenes, fast cuts, text overlay 40%+, vertical 9:16, BGM replacement.

# When to Use

- User has downloaded videos (from USADISK, yt-dlp, etc.) and wants automated Shorts
- User wants to create YouTube Shorts from long-form content without manual editing
- User mentions "Strategy C" or "유튜브 숏츠 자동 생성"
- User wants drama/movie clip content for Shorts with text overlays
- User asks about AI-based clip selection or Gemini integration
- User asks "드라마 숏츠 크론" — the 240m automation pipeline is active (job_id: 5bb7f38f00f0)

## Prerequisites

- **edge-tts** (`pip install edge-tts`) — Korean TTS narration (필름노트 스타일)
- **FFmpeg** (`ffmpeg`, `ffprobe`) — core video processing
- **Noto Sans CJK Bold font** (`/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc`)
- **Gemini API key** (optional, for AI segment analysis): `export GEMINI_API_KEY="AIza..."`
- **Python 3** with standard library only (no pip packages required for Tier 2/3)

## Core Pipeline

```mermaid
flowchart LR
    A[Downloaded MP4] --> B[Scene Sampling]
    B --> C[Clip Extraction]
    C --> D[Speed + Scale to 9:16]
    D --> E[Multi-clip Concat]
    E --> F[Korean Text Overlays]
    F --> G[BGM Replacement]
    G --> H[1080×1920 MP4]
```

## Implementation: `drama_shorts_generator.py`

**Path**: `/root/scripts/drama_shorts_generator.py`

Key components:

### 1. Scene Sampling (No Full Decode)

**Don't use FFmpeg's scene detection filter** — decoding the entire video for scene detection is slow (120+ seconds for a 12-min drama). Instead use time-based random sampling:

```python
# ~1 point per 30 seconds, 8-30 points total
num_points = max(8, min(30, int(duration / 30)))
spacing = duration / num_points
for i in range(1, num_points):
    ts = spacing * i + random_jitter
    scenes.append((ts, score))  # score = position-based weight
```

Then per short, pick `count` segments from the scene pool with a **seed offset** to ensure different shorts get different segments:

```python
rng = random.Random(seed_offset)
rng.shuffle(available)
for ts, score in available:
    # Pick segments, ensure min spacing of CLIP_DURATION+0.5
    seg_start = max(0, ts - 0.2)  # start just before scene point
    seg_end = min(seg_start + CLIP_DURATION, duration)
```

### 2. Clip Extraction

Extract each segment as a standalone clip:

```bash
ffmpeg -y -ss {start} -i input.mp4 -t {duration} \
  -c:v libx264 -preset fast -crf 22 -an output/clip_0.mp4
```

- Use `-ss` before `-i` for fast seeking (keyframe-based)
- `-an` strips original audio (will be replaced with BGM)
- 5 clips × 2.0s at 1.3x speed ≈ 7.7s total

### 3. Concatenation + Speed + Vertical Scale (FFmpeg Filter Complex)

Single filter complex handles everything — speed change, 9:16 scale with padding, concatenation:

```bash
[0:v]setpts=PTS/1.3,scale=1080:1920:force_original_aspect_ratio=decrease,
     pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=black[v0];
[1:v]setpts=PTS/1.3,scale=1080:1920:force_original_aspect_ratio=decrease,
     pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=black[v1];
[v0][v1]concat=n=2:v=1:a=0[base];
[base]drawtext=...,drawtext=...[outv]
```

- **`setpts=PTS/1.3`**: Slight speedup for pacing (1.3×)
- **`scale=1080:1920:force_original_aspect_ratio=decrease`**: Fit into vertical frame
- **`pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=black`**: Black bars on sides (letterbox for non-16:9 source, but 720p is 16:9 so for vertical conversion this becomes side padding)

### 4. Korean Text Overlay (40%+ Coverage)

Use FFmpeg's `drawtext` filter with Noto Sans CJK KR Bold:

**Font path**: `/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc`

Three text layers per short:

| Layer | Position | Size | Color | Timing |
|-------|----------|------|-------|--------|
| Drama title | Top (y=3%) | 30px | White | Full duration |
| Center dramatic text | Center | 52px | Yellow | Scene-change-timed |
| Bottom reaction | Bottom (y=82%) | 26px | White | Scene-change-timed |

Each `drawtext` instance:

```bash
drawtext=text='드라마 제목':fontfile=/path/to/font.ttc:
  fontsize=30:fontcolor=white:x=(w-text_w)/2:y=h*0.03:
  box=1:boxcolor=black@0.6:boxborderw=8:
  enable='between(t,0,7.7)'
```

**Text escaping**: Escape `'`, `:`, `[`, `]` in text values with backslash:

```python
text.replace("'", "\\'").replace(":", "\\:").replace("[", "\\[").replace("]", "\\]")
```

**Text pool for variety** (Korean dramatic words):

```python
CENTER_TEXTS = ["대박", "헉", "진짜?!", "대환장", "어이없네", "소름",
    "와 대박", "이게 뭐야", "미친", "개웃김", "심장 조심", "전율",
    "반전", "충격", "몰입감 100%", "도파민 폭발"]

BOTTOM_REACTIONS = ["🔥 완전 대박", "😱 헉 대박", "👀 소름돋아",
    "🎯 이장면 진짜", "😲 이런 일이", "🔥 도파민", "💥 반전 개쩜"]
```

### 5. BGM Replacement + Korean Narration (edge-tts)

**필름노트 스타일 한국어 내레이션** — 자동 생성:

```python
NARRATION_ENABLED = True  # --narration 플래그로 활성화
NARRATION_VOICE = "ko-KR-SunHiNeural"  # edge-tts 한국어 여성 음성
```

**내레이션 텍스트** — 드라마 제목/장르 기반 자동 생성:
```python
# 장르별 템플릿 ("로맨스", "스릴러", "코미디", "액션", "default")
text = generate_narration_text("사랑의 불시착", "로맨스", "tvN")
# → "tvN 「사랑의 불시착」에서 가장 뜨거웠던 장면을 소개합니다. ..."
```

**TTS + 자막 생성** (edge-tts):
```python
audio_path, srt_path = generate_narration_audio(text, output_base)
# → narration.mp3 + narration.srt (한국어 자막)
```

**FFmpeg 조립** — BGM(25%) + 내레이션(120%) 믹스 + 자막 burn-in:
```bash
ffmpeg -i video.mp4 -i bgm.mp3 -i narration.mp3 \
  -filter_complex "[1:a]volume=0.25[bgm];[2:a]volume=1.2[nar];\
    [bgm][nar]amix=inputs=2[aout];\
    [0:v]subtitles=narration.srt:force_style='FontName=Noto Sans CJK KR Bold,FontSize=14'[vout]" \
  -map "[vout]" -map "[aout]" final_short.mp4
```

**사용법**:
```bash
# 내레이션 포함
python3 drama_shorts_generator.py video.mp4 --title "드라마명" --narration

# 내레이션 없이 (기존 방식)
python3 drama_shorts_generator.py video.mp4 --title "드라마명" --no-narration

# 파이프라인 모드 (드라마 다운로드 시 자동)
python3 drama_shorts_generator.py --pipeline --narration
```

Two-step process:

**Step 1**: Render video without audio (all text overlays applied)
```bash
ffmpeg -i clip0.mp4 -i clip1.mp4 \
  -filter_complex "[complex filter chain]" \
  -map "[outv]" -c:v libx264 -preset fast -crf 22 \
  temp_video.mp4
```

**Step 2**: Add BGM
```bash
ffmpeg -i temp_video.mp4 -i bgm.mp3 \
  -filter_complex "[1:a]aloop=loop=-1:size=44100*DUR,atrim=duration=7.7,volume=0.35[a]" \
  -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 128k -shortest \
  final_short.mp4
```

**BGM source**: CC0 royalty-free tracks from SoundHelix. Downloaded on first run to `/root/shorts_bgm.mp3`. Falls back to ffmpeg-generated ambient noise (`anoisesrc` + sine wave) if download fails.

## Pipeline Integration

### With USADISK Drama Download (Recommended)

The drama download script (`/root/usadisk_drama_download.py`, cron every 2h) spawns the shorts generator after download, passing `--narration` for Korean voiceover:

```python
subprocess.run([
    "python3", "~/scripts/drama_shorts_generator.py",
    str(mp4_path), "--title", drama_title,
    "--channel", channel, "--shorts", "2",
    "--narration",
], timeout=600)
```

### Standalone Usage

```bash
# Process a single file
python3 drama_shorts_generator.py /path/to/video.mp4 \
  --title "드라마명" --channel "TV" --genre 코미디 --shorts 2

# List already-generated shorts
python3 drama_shorts_generator.py --list
```

## Output

| Aspect | Value |
|--------|-------|
| Resolution | 1080×1920 (9:16 vertical) |
| Duration | ~7.7s (configurable via constants) |
| Format | H.264 MP4 + AAC audio |
| Size | ~1.6-1.8 MB / short |
| Text coverage | ~50% of screen |
| Audio | Original removed, BGM at 35% volume |

## Serving & Gallery

Generated shorts stored at `/var/www/shorts/` and served via Caddy at `https://privseai.com/shorts/`.

**Caddy config**:
```caddy
handle_path /shorts/* {
    root * /var/www/shorts
    file_server
}
```

**Gallery page**: `index.html` at `/var/www/shorts/` with hover-play video cards. `shorts.json` index — updated by single-file mode only (`--pipeline` mode does not append to it; shorts are tracked internally by the upload script's `uploaded_log.json` instead). If the gallery appears stale after a pipeline run, this is expected.

## AI-Powered Segment Analysis (Gemini + Fallback)

The skill supports a **three-tier priority system** for segment selection, in order of preference:

```
1. Gemini AI Vision Analysis  (GEMINI_API_KEY set + quota available)
2. Audio-based Drama Detection (offline, API-free, always works)
3. Time-based Random Sampling   (fallback, instant)
```

### Tier 1: Gemini AI Vision (drama_ai_analyzer.py)

**Script**: `/root/scripts/drama_ai_analyzer.py`

When `GEMINI_API_KEY` environment variable is set, the pipeline sends representative frames to Gemini 2.0 Flash for visual analysis:

```python
# Sampling: 20 frames at regular intervals from the video
interval = max(8, duration / 20)
for i in range(20):
    ffmpeg -ss {i*interval} -i input.mp4 -vframes 1 -vf "scale=640:-2" -q:v 10 frame_{i}.jpg
```

The frames are sent as base64-encoded images via Gemini's multimodal API, with the prompt:

> *"Analyze these frames from a Korean drama. Identify the N most engaging moments that would work as YouTube Shorts clips. For each selection, provide the exact start/end time and a brief reason."*

Gemini returns a JSON array of segments with `start`, `end`, and `reason`.

**API key setup**:
```bash
# Get free key: https://aistudio.google.com/apikey
export GEMINI_API_KEY="AIza..."
```

**Standalone usage**:
```bash
python3 ~/scripts/drama_ai_analyzer.py drama.mp4 --title "드라마명" --dry-run --shots 5
```

**Model**: `gemini-2.0-flash` — fast, free tier (60 req/min, 1,500 req/day), multimodal.

**Pitfall — daily quota**: The free tier has a 1,500 request/day limit. When exhausted, Gemini returns HTTP 429 with `RESOURCE_EXHAUSTED` and `retryDelay`. The pipeline falls through to Tier 2 automatically. If the Google Cloud project doesn't have billing enabled, `limit: 0` appears for all metrics — enable billing (no charge for free tier).

### Tier 2: Audio-Based Drama Detection (drama_audio_detector.py)

**Script**: `/root/scripts/drama_audio_detector.py`

Completely offline, no API needed. Uses FFmpeg to extract audio as 16kHz mono PCM, then analyzes RMS levels to find the **loudest segments** (screaming, dramatic music, plot-twist moments = highest audio energy):

```python
# Core algorithm:
# 1. Extract audio: ffmpeg -vn -acodec pcm_s16le -ar 16000 -ac 1 audio.wav
# 2. Read raw PCM samples, skip WAV header (44 bytes)
# 3. Calculate RMS in 0.5s windows
# 4. Smooth with moving average (2s window)
# 5. Find local maxima (loud peaks)
# 6. Pick top N with minimum spacing (5s)
```

**Why audio works for drama**: Dramatic scenes in Korean dramas are consistently accompanied by loud audio cues — shouting, emotional soundtrack swells, slapstick sound effects. Loudness = drama energy.

**Standalone usage**:
```bash
python3 ~/scripts/drama_audio_detector.py drama.mp4 --segments 5 --dry-run
```

**Performance**: ~30s for a 12-minute drama (audio extraction: 15s, analysis: <1s). Much faster than FFmpeg scene detection which would take 120+ seconds.

### Tier 3: Time-Based Random Sampling (Fallback)

If no AI key and no audio track (silent video), falls back to evenly-spaced random points. Instant, no I/O.

### Pipeline Flow in Code

```python
# In process_video() — drama_shorts_generator.py

# Try AI first
if os.environ.get("GEMINI_API_KEY"):
    # Call drama_ai_analyzer.py → get segments
    # On failure (429, timeout, etc.) → ai_segments stays None

# Fallback to audio detection
if not ai_segments:
    # Call drama_audio_detector.py → get segments
    # On failure → ai_segments stays None

# If ai_segments still None → pick_segments() uses time-based scenes
segs = pick_segments(scenes, dur, ai_segments=ai_segments)
```

## Configurable Parameters

Set these constants at the top of `drama_shorts_generator.py`:

```python
SHORT_TARGET_DURATION = 8.0     # Target short length in seconds
NUM_SCENES_PER_SHORT = 5        # Number of clips concatenated
CLIP_DURATION = 2.0             # Seconds per extracted clip
PLAYBACK_SPEED = 1.3            # Speed multiplier for fast pacing
```

- Duration ≈ `(NUM_SCENES × CLIP_DURATION) / PLAYBACK_SPEED`
- Default: `(5 × 2.0) / 1.3 ≈ 7.7s`

## Pitfalls

1. **FFmpeg scene detection is slow** — Don't use `select='gt(scene,0.3)',showinfo` on long videos. A 12-minute video takes 120+ seconds to fully decode. Use time-based random sampling instead. It's instant and achieves the same visual diversity for shorts.

2. **drawtext text escaping** — Always escape `'`, `:`, `[`, `]` in text values. These are special characters in FFmpeg filter syntax. Missing escape causes cryptic filter parse errors.

3. **Sleeping BGM loop timing** — The `aloop` filter needs `size=44100*(duration+5)` to ensure enough samples, then `atrim` cuts exactly to the video length. Without the +5 buffer, the loop may truncate audio at the wrong point.

4. **Clip diversity per short** — Use `random.Random(seed)` with a per-short seed offset to ensure different shorts get different scene selections. Without seed offset, all shorts from the same video pick the same segments.

5. **Two-step video→BGM composition** — Render video without audio first, then add BGM. Doing everything in one filter complex with audio mixing is fragile and harder to debug.

6. **720p→1080×1920 scaling cost** — The `scale` + `pad` filter chain is FFmpeg-native and fast. But the initial clip extraction with `-c:v libx264 -preset fast -crf 22` re-encodes. If source is already H.264, use `-c copy` for the extraction step, then apply scaling filters on concat.

7. **Font fallback** — Korean text requires a CJK font. `NotoSerifCJK-Bold.ttc` is installed on this server. On fresh installs, verify with: `fc-list :lang=ko`. If missing: `apt install fonts-noto-cjk-extra`.

8. **edge-tts Korean subtitles use SentenceBoundary, not WordBoundary** — For Korean voice (`ko-KR-SunHiNeural`), edge-tts emits `SentenceBoundary` events only (no `WordBoundary`). The `SubMaker.get_srt()` method expects `WordBoundary` events and returns empty SRT for Korean. Implement custom SRT generation from `SentenceBoundary` chunks:

```python
async for chunk in communicate.stream():
    if chunk["type"] == "SentenceBoundary":
        offset_us = chunk.get("offset", 0) / 10_000_000  # 100ns → seconds
        duration_us = chunk.get("duration", 0) / 10_000_000
        sent_text = chunk.get("text", "")
        if offset_us > 0 and duration_us > 0 and sent_text:
            start_s = offset_us
            end_s = start_s + duration_us
            start_ts = f"{int(start_s//3600):02d}:{int((start_s%3600)//60):02d}:{start_s%60:06.3f}".replace('.', ',')
            end_ts = f"{int(end_s//3600):02d}:{int((end_s%3600)//60):02d}:{end_s%60:06.3f}".replace('.', ',')
            subs.append(f"{len(subs)+1}\n{start_ts} --> {end_ts}\n{sent_text}\n")
```

This works for all edge-tts voices regardless of language.

9. **edge-tts asyncio context** — Calling `generate_tts()` from a script's `main()` requires wrapping in `asyncio.run()`:
```python
def main():
    asyncio.run(process_recipe(args.recipe, args.lang))
```
But `process_recipe()` calls `await generate_tts()` internally. The `generate_tts()` function itself must be `async def` and use `await` directly (never nested `asyncio.run()`):
```python
async def generate_tts(text, ...):
    communicate = edge_tts.Communicate(text, voice)
    await communicate.save(str(audio_path))  # NOT asyncio.run()
```

**⚠️ Audio mix failure in `--pipeline` mode (BGM + narration) — 100% observed failure rate** — The final composition step (BGM + narration audio + subtitles burn-in) **consistently fails** with `⚠️ Audio mix failed, using silent video as fallback`. As of June 2026, no pipeline-mode run has successfully produced an audio track — 100% failure rate across all recorded executions. This happens because the pipeline's two-step composition (render video → add audio) uses a filter complex that always fails when: (a) the BGM file `/root/shorts_bgm.mp3` is missing or corrupt; (b) `edge-tts` narration audio wasn't generated successfully for that short; (c) the `amix` filter's input format negotiation fails; (d) ffmpeg version incompatibility with the single-filter-complex audio+subtitle approach. When this occurs, the short is rendered as a silent video (visually complete, no audio). The short still gets uploaded and the gallery still works. To diagnose: check `/root/shorts_bgm.mp3` exists and is a valid MP3, verify edge-tts ran (look for "🎙️ Narration audio ready" in the log — if absent, the TTS step failed silently upstream), and try reproducing with `--no-narration` flag to isolate the BGM mix step. If only BGM is needed (no narration), the pipeline mode currently always attempts narration — there is no `--pipeline --no-narration` path. **Mitigation**: If the audio mix step fails on all shorts consistently (not intermittently), the issue is likely in the filter complex itself rather than individual audio files — test the BGM-only mix in a standalone ffmpeg command to separate pipeline vs ffmpeg-root-cause. See `references/2026-06-19-pipeline-execution.md` for a full execution transcript.

11. **Batch upload caps at 5 per `--batch` invocation** — `youtube_shorts_uploader.py`'s `batch_upload()` defaults to `max_uploads=5`. If more than 5 shorts are pending (accumulated across multiple pipeline runs), a single `--batch` call leaves the remainder unuploaded. **Mitigations**: (a) run `--batch` a second time to pick up leftovers; (b) use `--cron` mode instead (processes 1 short per call, inherently respects rate limits); (c) during pipeline cron runs, check how many shorts are pending after the first `--batch` and call it again if needed. The uploaded_log ensures no duplicates regardless.

12. **S3 connection failure causes `--pipeline` to skip all files** — Two distinct failure modes:

    **Failure Mode A: S3 mount I/O error** — `pipeline_mode()` sorts MP4s by `st_mtime` and takes the 3 newest. When using an S3 fuse mount (rclone, s3fs), batch-synced files can appear in `ls` output (metadata cached) but return `Input/output error` on `ffprobe` access (data not actually hydrated). The script's `get_video_duration()` returns 0 for these, triggering `⏩ Video too short (0s < 20s), skipping`. **Signs**: S3-mounted files have reasonable sizes but ffprobe says I/O error; `--pipeline` shows only skip messages among otherwise valid-looking videos.

    **Failure Mode B: S3 server completely unreachable** — The remote MinIO/S3 server (100.116.169.93:9000, machine `p2p`) is down (port closed, no process). The fuse mount directory is empty (`/mnt/usadisk-s3/` has only `.` and `..`). `--pipeline` prints `No MP4s found in download directory` with no errors. **Signs**: `rclone ls rustfs:usadisk-videos --timeout 10s` times out; the remote port 9000 is closed (`nc -z -w 3 100.116.169.93 9000` fails); SCP on port 22 to `p2p` still works (machine is up, the S3 server isn't).

    **Mitigations (Mode A)**:
    - Check S3 mount health with `ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 <file>` on specific files
    - Fall back to `process_video()` directly on an accessible video: `python3 drama_shorts_generator.py /path/to/accessible.mp4 --title "드라마명" --shorts 3`
    - Identify working files by checking all mp4s in a loop: `for f in /mnt/usadisk-s3/*.mp4; do dur=$(ffprobe -v error … 2>/dev/null); done`
    - **HLS fallback** — if the bucket contains HLS segment directories (`hls/<drama>/`), use `rclone copy` (bypasses FUSE mount) to download segments locally, concatenate via `ffmpeg -c copy`, then process the merged file directly. See `references/hls-s3-fallback.md`.

    **Mitigations (Mode B — S3 server down)**:
    - Source videos are available on the p2p machine at `/var/www/videos/` via SSH (root@100.116.169.93, port 22, key: `~/.ssh/id_ed25519`). Copy them locally, then run the pipeline:
      ```bash
      mkdir -p /mnt/usadisk-s3
      scp root@100.116.169.93:/var/www/videos/*.mp4 /mnt/usadisk-s3/
      python3 drama_shorts_generator.py --pipeline --shorts 3
      ```
    - If the S3 server just needs restarting, check if MinIO or a Rust S3 process should be running on p2p: `ssh root@100.116.169.93 "ss -tlnp | grep 9000"`
    - If neither SCP nor S3 recovery works, the pipeline cannot run — report the infrastructure failure clearly.

14. **`pipeline_mode()` ignores `--shorts` CLI argument** — The `pipeline_mode()` function (around line 866 of `drama_shorts_generator.py`) hardcodes `num_shorts=2` when calling `process_video()` and does not read `args.shorts` from the CLI parser. Passing `--shorts 3` with `--pipeline` has no effect — it always generates 2 shorts per video × 3 videos = 6 max. **Fix**: modify `pipeline_mode()` to accept an optional `num_shorts` parameter and pass `args.shorts` from `main()`. **Workaround**: bypass `--pipeline` entirely and call `process_video()` directly for each target video with the desired `--shorts` count.

15. **Genre misclassification — pipeline processes news as drama** — `pipeline_mode()` takes the 3 newest MP4 files from `/mnt/usadisk-s3/` by mtime, regardless of whether they are dramas, news, variety shows, or other content. When KBS/MBN/SBS news programs are the newest files, the generator classifies them as `Genre: 드라마` (from `detect_genre()` which treats any unrecognized string as "드라마"). Consequences: (a) audio-based drama detection finds few peaks in news audio (no dramatic music/shouting), so only 1-2 clips are extracted per short instead of 5; (b) shorts end up at 3.1s instead of 7.7s; (c) narration text references "드라마 팬들 사이에서 입소문 난 명장면" for news content, which makes no sense. **Mitigations**: (i) add a title-based filter in `pipeline_mode()` — skip files whose title contains "뉴스", "KBS", "MBN", "SBS", "News", or "news" unless they also contain known drama keywords; (ii) integrate with USADISK metadata to filter by actual show category before pipeline processing; (iii) manually select a drama file: `python3 drama_shorts_generator.py /path/to/actual_drama.mp4 --title "드라마명" --shorts 3`. See `references/2026-06-19-pipeline-execution.md` for a real execution example showing news misclassification.

14. **Generator 600s timeout with `--pipeline --shorts 3`** — Processing 3 videos × 2 shorts each = 6 shorts. On long videos (25+ min), the combined clip extraction + concat + text overlay + BGM composition for all 6 can exceed 600s (the standard Hermes terminal timeout). The third video's second short is the most likely casualty — the generator is cut off mid-stream and only the `.0` short gets saved. **Signs**: a video with only `short_X_0.mp4` but no `short_X_1.mp4` is the signature of a timeout cut. **Mitigations**: (a) reduce to `--shorts 2` to process only 2 videos per cycle; (b) increase the Hermes timeout from 600s to 900s (not always possible in cron context); (c) process videos individually via standalone mode instead of pipeline mode, with independent timeouts per video.

15. **All clips FAILED due to corrupted source video (NAL unit errors)** — When every clip in every short shows `FAILED` from `extract_clips()`, the source video is likely **corrupted**. This happens when a USADISK download completed in file size but has H264/AAC NAL unit corruption somewhere in the middle. Symptoms:

    ```
    [Shorts]   Clip 0: FAILED
    [Shorts]   Clip 1: FAILED
    ...
    [Shorts]   ⚠️  Not enough clips, skipping
    ```

    **Detection** — The video passes `ffprobe` (shows a plausible but false duration like 6100s), but `ffmpeg` seeking fails at timestamps beyond the corruption point:

    ```bash
    # Key diagnostic: seeking works at 0-350s but fails at 400s+
    ffmpeg -y -ss 30 -i input.mp4 -t 2.0 -an /tmp/t30.mp4   # ✅ works
    ffmpeg -y -ss 500 -i input.mp4 -t 2.0 -an /tmp/t500.mp4  # ❌ "Output file is empty"

    # FFmpeg error scan reveals corruption
    ffmpeg -v error -i input.mp4 -f null - 2>&1
    # → "[NULL @ ...] Invalid NAL unit size (110217 > 9625)"
    # → "[h264 @ ...] Error splitting the input into NAL units"
    # → "[aac @ ...] channel element 2.0 is not allocated"
    ```

    **Root cause**: The source file has a valid MP4 container (moov box) but the mdat box contains corrupt H.264 NAL units after a certain point. This is distinct from the "partial download" corruption (which has zero-padded tail) — here the corruption is mid-file, likely from upstream CDN writing issues.

    **Remediation** — Trim the video to its valid portion using stream copy (fast, no re-encode):

    ```bash
    # Find the valid duration by binary search
    ffmpeg -y -ss 350 -i input.mp4 -t 2.0 -c copy -an /tmp/test.mp4 2>/dev/null && stat -c%s /tmp/test.mp4
    # → 894KB (valid)
    ffmpeg -y -ss 390 -i input.mp4 -t 2.0 -c copy -an /tmp/test.mp4 2>/dev/null && stat -c%s /tmp/test.mp4  
    # → 262 (empty — corruption boundary)

    # Trim valid portion (380s in the actual case)
    ffmpeg -y -i input.mp4 -t {valid_duration}s -c copy -movflags +faststart trimmed.mp4

    # Then run the generator against the trimmed file
    python3 drama_shorts_generator.py trimmed.mp4 --title "드라마명" --shorts 3
    ```

    **Pipeline impact**: `--pipeline` mode silently produces 0 shorts because it picks segments across the full (false) duration, and all extracted clips beyond the corruption boundary come out as empty 262-byte files. The generator's `extract_clips()` checks `st_size > 1000` and rejects them all.

    **Prevention**: After every USADISK download, add a quick health check on downloaded MP4s before feeding them to the shorts generator:

    ```bash
    for f in /mnt/usadisk-s3/*.mp4; do
      dur=$(ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 "$f" 2>/dev/null || echo 0)
      if (( $(echo "$dur > 0" | bc -l) )); then
        errors=$(ffmpeg -v error -i "$f" -f null - 2>&1 | grep -c "Invalid NAL\|Error splitting\|corrupt input\|partial file")
        if [ "$errors" -gt 2 ]; then echo "⚠️  $f — $errors errors (corrupted)"; fi
      fi
    done
    ```

    **See also**: `usadisk-tv-pipeline` skill's `references/source-corruption-recovery.md` for the HLS-side recovery approach (partial segment salvage). This pitfall covers the shorts-side detection and workaround.

## Scripts

- `/root/scripts/drama_shorts_generator.py` — Main shorts pipeline entry point (orchestrates detection → extraction → concat → text → BGM)
- `/root/scripts/drama_audio_detector.py` — Audio-based drama detection (primary method, always works offline). Used as fallback when Gemini unavailable.
- `/root/scripts/drama_ai_analyzer.py` — Gemini AI segment analysis (optional, needs API key with valid quota)
- `/root/scripts/youtube_shorts_uploader.py` — YouTube Data API v3 upload with OAuth 2.0, batch mode, status tracking
- `/root/scripts/youtube_oauth_setup.py` — One-time OAuth setup for headless server (prints URL, reads code)

## Reference Files

- `references/ffmpeg-filter-complex.md` — Complete FFmpeg filter chain examples for clip extraction, concat, text overlay, BGM addition
- `references/audio-drama-detection.md` — Offline audio-based dramatic moment detection technique (FFmpeg + PCM analysis) — the primary segment selection method
- `references/gemini-drama-analysis.md` — Gemini API multimodal drama analysis setup, prompt, error handling (optimal upgrade)
- `references/youtube-upload-setup.md` — YouTube OAuth 2.0 setup for headless servers, quota management, test user pitfalls, and troubleshooting
- `references/viralcutter-evaluation.md` — Evaluation of ViralCutter open-source project as alternative approach
- `references/hls-s3-fallback.md` — HLS segment fallback when S3 FUSE mount blocks ffprobe (rclone copy + concat workflow)
- `references/2026-06-19-pipeline-execution.md` — Pipeline execution transcript with 100% audio mix failure rate, genre misclassification, and batch upload behavior (data point for diagnostics)

### Recipe Shorts (K-Food / Shopping)

When the user wants **recipe shorts linked to a dropshipping store** (레시피숏츠 → 쇼핑 연결), the approach differs from drama shorts:

**Source**: Scrape trending YouTube recipe videos → download best 18-20 seconds
```bash
yt-dlp f"ytsearch:{recipe_name} recipe" --max-results 1
# Extract final 18 seconds (most visually appealing = final plating)
ffmpeg -y -ss {dur-22} -i source.mp4 -t 18 [9:16 conversion + product overlay]
```

**Processing to avoid looking like a copy (가공)**:
1. Remove original audio entirely → add custom BGM
2. Add own text overlays (dramatic title + product info)
3. Crop differently (9:16 from different source region)
4. Speed adjustment (1.1-1.3x)
5. Product price overlay at the end (🛒 Product $Price)

**Scripts**: `/root/scripts/kfood_shorts_generator.py`, `/root/scripts/upload_recipe_shorts.py`

**Upload**: After processing, upload with `python3 /root/scripts/upload_recipe_shorts.py`. This uploads to @kpopinmyanmar with kstore.privseai.com links in descriptions.

**⚠️ Daily upload limit**: New YouTube channels limit batch uploads to ~2-3/day. Upload 3+ in one day → 3rd+ fails with `uploadLimitExceeded`. Spread uploads across days, or use the `youtube-publishing` skill Pitfall #16 for details.

**Key difference from drama shorts**: single source, product overlay, 18s (not 8s), store link (kstore.privseai.com), target Instagram > TikTok > YouTube (2026 trend).

## Automation Cron Pipeline

A cron job (`job_id: 5bb7f38f00f0`, "드라마 숏츠 자동화 파이프라인") runs every 240 minutes to:

1. **Verify prerequisites first**: Check S3 mount (`mountpoint /mnt/usadisk-s3`), shorts directory exists (`/var/www/shorts/`), YouTube OAuth token is valid (`~/.youtube/token.json`). If any check fails, abort the pipeline with a clear error.
2. **Generate shorts**: `python3 /root/scripts/drama_shorts_generator.py --pipeline --shorts 3` — processes latest USADISK downloads
3. **Upload to YouTube**: `cd /root/scripts && python3 youtube_shorts_uploader.py --batch` — uploads to @kpopinmyanmar
4. **Repeat upload if leftovers remain**: Since `--batch` caps at 5 shorts per call, check pending count after the first batch and run `--batch` again if needed.
5. **Report**: Results sent to Telegram with shorts count, upload count, URLs.

The cron depends on `/root/usadisk_pipeline_225_v3.py` (also every 240m) having downloaded fresh content. Schedule alignment ensures shorts are generated ~1 hour after downloads complete.

**⚠️ S3 I/O error in cron context**: When `--pipeline` silently produces 0 shorts due to S3 mount I/O errors on newest files (see Pitfall #12), the cron report shows "0 shorts generated" with no clear error. The automated fallback in the cron job should detect this case: if `--pipeline` returns 0 shorts AND there are accessible mp4 files with valid durations in the S3 mount, fall back to directly processing the latest accessible drama via `process_video()` with `--shorts 3`. **HLS-specific fallback**: if no mp4 files are accessible but HLS segments exist in the S3 bucket under `hls/<drama_name>/`, use `rclone copy` to pull segments locally, concatenate with `ffmpeg -c copy`, then process the merged file directly (see `references/hls-s3-fallback.md` for full workflow).

**⚠️ Batch upload daily limit behavior**: When `--batch` encounters YouTube's per-channel daily upload cap (~2-3/day for new channels), it does NOT stop early — it continues iterating all pending shorts, succeeding only for those under the limit and recording `uploadLimitExceeded` errors for the rest. Unuploaded shorts remain in the pending queue and are retried automatically on the next cron run. The `--cron` mode is preferred for channels regularly hitting this limit, as it processes only one short per invocation and respects the spread.

See also: `youtube-publishing` skill for upload configuration and OAuth setup.

## Related Skills

- `usadisk-tv-pipeline` — Downloads the source drama videos that feed into this pipeline
- `youtube-publishing` — Complementary skill covering YouTube upload, thumbnail generation, SEO (overlaps with our `youtube_shorts_uploader.py`)
- `auto-content-pipeline` — Alternative approach: generates shorts from DB data (PIL + TTS) rather than repurposing existing video
- `video-dubbing` — Alternative approach: dubs video audio, not shorts-focused
- `dropshipping-automation` — Uses the same FFmpeg short-generation techniques for K-Food recipe/product shorts (`kfood_shorts_generator.py`) linked to a dropshipping store

### Recipe/Product Shorts (Cross-reference)

The same core techniques (scene sampling, clip extraction, concat, 9:16 conversion, BGM, edge-tts narration, subtitle burn-in) are reused in `/root/scripts/kfood_shorts_generator.py` for K-Food recipe shorts with product overlays and store linking. See the `dropshipping-automation` skill for that pipeline.

**⚠️ Overlap notice**: Three skills cover very similar terrain: `video-shorts-repurposing` (this one, media/), `video-content-repurposing` (content-creation/), and `video-shorts-pipeline` (content-creation/). Consider consolidating into one class-level skill under `media/` or `content-creation/`.
