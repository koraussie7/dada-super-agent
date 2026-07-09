---
name: video-dubbing
description: Dub videos from one language to another — STT (Whisper), translate, TTS (Edge), ffmpeg audio replacement pipeline. Supports TikTok/YouTube downloads, multi-voice casting (male/female), and per-segment timing alignment.
tags:
  - dubbing
  - translation
  - tts
  - whisper
  - ffmpeg
  - video
  - korean
  - vietnamese
---

# Video Dubbing Pipeline

Transcribe → Translate → TTS → Replace Audio

## When to Use

- User wants to remove original audio from a video and add translated voiceover
- Creating multilingual versions of short-form content (shorts, reels, TikTok)
- Dubbing drama clips, educational content, or any dialogue-heavy video

## Workflow

### 1. Download Source Video

Use `yt-dlp` to download TikTok/YouTube/Instagram videos:

```bash
# Check available formats first
yt-dlp --print-json "<URL>" | python3 -m json.tool

# TikTok — pick format with both video+audio (acodec: aac)
# Avoid formats with acodec: "none" or audio_ext: "none"
yt-dlp -f "h264_720p_345864-0" -o original.mp4 "<URL>"

# YouTube — best quality
yt-dlp -f "bestvideo[ext=mp4]+bestaudio[ext=m4a]" -o original.mp4 "<URL>"
```

**TikTok-specific notes:**
- Some TikTok formats marked `format_note: "watermarked"` have watermarks — prefer non-watermarked formats
- `bestvideo+bestaudio` often fails on TikTok — use a specific format ID from `--print-json` that has both codecs
- Can also use the `tiktok-video-download` skill (tikwm.com API) when yt-dlp TikTok extractor is broken

### 2. Extract & Transcribe Audio (Whisper)

```bash
# Extract clean WAV
ffmpeg -y -i original.mp4 -vn -acodec pcm_s16le -ar 16000 -ac 1 original_audio.wav

# Transcribe with language flag
whisper original_audio.wav --model small --language ko --output_format json
```

**Model choices:** `tiny` (fast, less accurate) → `small` (balanced) → `medium` (accurate, slower)

**Output:** Timestamped segments like:
```
[00:00.000 --> 00:02.000] 기분이 어때?
[00:02.000 --> 00:04.000] 보고 싶어
```

### 3. Identify Speakers & Character Voices

Whisper gives timestamps and text — NOT who spoke. For multi-character content, identify each segment's speaker:

**Method A: Frame-by-frame vision check**
```bash
# Extract 1fps screenshots at segment boundaries
ffmpeg -y -i original.mp4 -vf "fps=1" -vframes 24 scene_%02d.jpg

# Check each seg start-time frame with vision_analyze
vision_analyze(image_url="scene_10.jpg", question="Is this person male or female?")
```

**Method B: Linguistic cue matching (no screenshots needed)**

Korean honorifics and pronouns reveal speaker/audience gender:
| Korean cue | Meaning | Speaker | Audience |
|-----------|---------|---------|----------|
| `"언니"` | older sister | Female | Female |
| `"오빠"` | older brother | Female | Male |
| `"누나"` | older sister | Male | Female |
| `"형"` | older brother | Male | Male |
| `"나도"` (casual "me too") | Likely male or close relationship | — | — |
| `"저도요"` (polite "me too") | Any gender, respectful | — | — |
| `"엄마 아빠"` | parent address | Child (any) | Parents |

**Method C: Context + continuity** — adjacent lines from same speaker keep same voice.

Map speakers to TTS voices before translating (affects pronoun choice in target language).

### 4. Translate Segments

Translate each segment to the target language. For drama/natural dialogue, prefer natural-sounding translations over literal ones.

**Important considerations:**
- **Timing fit:** Vietnamese TTS is typically longer than Korean text. Adjust if needed:
  - If TTS is too long: shorten text, combine with next segment, or shift subsequent timing
  - If TTS is too short: add trailing silence or start next segment earlier
- **Voice casting:** Use appropriate male/female voices matching original character gender if known
- **Natural flow:** Combine short adjacent segments that form a single sentence for smoother delivery

### 4. Generate TTS

Use `edge-tts` for natural-sounding voices:

#### Basic TTS
```bash
# List available voices
edge-tts --list-voices | grep -i "vi-"

# Generate TTS
edge-tts --voice vi-VN-HoaiMyNeural --text "Em thế nào rồi?" --write-media seg01.wav
```

#### Emotional Expression (--rate, --pitch, --volume)

Add emotional nuance by adjusting TTS parameters per segment:

```bash
# Soft / intimate — slower, lower pitch
edge-tts --voice vi-VN-HoaiMyNeural --rate "-15%" --pitch "-10Hz" --text "Nhớ em quá..." --write-media seg01.wav

# Playful / excited — faster, higher pitch  
edge-tts --voice vi-VN-HoaiMyNeural --rate "+10%" --pitch "+20Hz" --text "Chị ơi! Nhớ Yeondu quá!" --write-media seg02.wav

# Sad / longing — slower, slightly lower
edge-tts --voice vi-VN-HoaiMyNeural --rate "-15%" --pitch "-5Hz" --text "Nhớ ba mẹ quá..." --write-media seg03.wav

# Normal / neutral — defaults
edge-tts --voice vi-VN-NamMinhNeural --rate "+0%" --pitch "+0Hz" --text "Anh cũng vậy" --write-media seg04.wav
```

**Emotion cheat sheet:**

| Emotion | Rate | Pitch | Volume | Text Tricks |
|---------|------|-------|--------|-------------|
| Soft / intimate | -10 to -15% | -10Hz | normal | ellipsis at end: `"..."` |
| Playful / cute | +10 to +20% | +15 to +25Hz | normal | exclamation: `"!"` |
| Sad / longing | -10 to -15% | -5 to -10Hz | -5% | ellipsis, slower: `"..."` |
| Intense / emphatic | +0% | +5 to +10Hz | +10% | exclamation: `"!"` |
| Warm / reassuring | -10% | -5Hz | normal | comma pauses |

#### Character Voice Separation

When the original video has multiple characters, use different voices per character:

```bash
# Female character → female voice (e.g. Vietnamese HoaiMy, Korean SunHi)
edge-tts --voice vi-VN-HoaiMyNeural ...

# Male character → male voice (e.g. Vietnamese NamMinh, Korean InJoon)  
edge-tts --voice vi-VN-NamMinhNeural ...
```

Tips for character differentiation:
- **Pitch gap**: Keep female +10 to +25Hz above male to maintain distinct ranges
- **Rate contrast**: Give playful characters faster rate (+10%), calm characters slower rate (-10%)
- **Scene context**: If unclear who's speaking, analyze video frames to identify on-screen character before assigning voice

**Vietnamese voices:**
| Voice | Gender | Style |
|-------|--------|-------|
| `vi-VN-HoaiMyNeural` | Female | Friendly, Positive |
| `vi-VN-NamMinhNeural` | Male | Friendly, Positive |

**Other common voices:**
- Korean: `ko-KR-SunHiNeural` (F), `ko-KR-InJoonNeural` (M)
- Japanese: `ja-JP-NanamiNeural` (F), `ja-JP-KeitaNeural` (M)
- Chinese: `zh-CN-XiaoxiaoNeural` (F), `zh-CN-YunxiNeural` (M)

### ⚠️ CRITICAL: Timing Strategy

Two approaches for placing TTS segments:

**A) Strict Window Timing** — each segment gets a fixed-length slot (e.g. every 2s):
```bash
[1:a]adelay=0|0[a1];      # seg01 at 0s
[2:a]adelay=2000|2000[a2]; # seg02 at 2s  
[3:a]adelay=4000|4000[a3]; # seg03 at 4s
```
Use when Whisper timestamps indicate natural scene cuts every N seconds. Gaps before short segments and overlaps with long ones are acceptable if minor.

**B) Sequential Timing** — each segment starts when the previous one ends:
Calculate cumulative delays based on actual WAV durations:
```bash
[1:a]adelay=0|0[a1];         # seg01 at 0s (1.992s)
[2:a]adelay=1992|1992[a2];   # seg02 at ~2.0s (1.776s)
[3:a]adelay=3768|3768[a3];   # seg03 at ~3.8s (2.040s)
[4:a]adelay=5808|5808[a4];   # ...
```
Use for natural flow where gaps would sound awkward. Check total duration fits within video length.

**C) Combined Segments** — merge short adjacent lines into one TTS file:
```
"언니 연주도 너무너무너무" + "너무 보고 싶어"
→ "Chị ơi! Em nhớ Yeondu quá đi mất!" (single TTS, single timing slot)
```
Use when two short lines form a natural sentence or when a single line is too long for its slot.

### 5. Assemble Final Video with ffmpeg

Use `adelay` + `amix` filters to place each TTS segment at the correct timestamp:

```bash
ffmpeg -y \
  -i original.mp4 \
  -i tts/seg01.wav -i tts/seg02.wav ... \
  -filter_complex \
    "[1:a]adelay=0|0[a1]; \
     [2:a]adelay=2000|2000[a2]; \
     ...; \
     [a1][a2]...amix=inputs=N:duration=longest[audio]" \
  -map 0:v -map "[audio]" \
  -c:v copy -c:a aac -b:a 128k \
  output_dubbed.mp4
```

**🚨 CRITICAL: Use `duration=longest` not `duration=first`**
- `duration=first` — output ends when the FIRST input ends (silence after first segment!)
- `duration=longest` — output continues until the LAST input finishes (correct for dubbing)

**Key ffmpeg details:**
- `adelay=X|X` — delay in milliseconds (stereo: use both channels). One value for mono input.
- `amix=inputs=N` — N = number of audio inputs
- `-map 0:v` — keep original video stream (re-encoding is slow; use `-c:v copy`)
- `-c:a aac -b:a 128k` — encode new audio as AAC

### 6. Verify

Check output has correct streams (no original audio leaked through):

```bash
ffprobe -v quiet -print_format json -show_streams output_dubbed.mp4 | python3 -c "
import sys, json
d = json.load(sys.stdin)
for s in d['streams']:
    print(f\"{s['codec_type']}: {s.get('codec_name','?')} - {s.get('duration','?')}s\")
"
```

**Checklist:**
- ✅ Only 1 video stream (H.264) + 1 audio stream (AAC) — no original audio leaked
- ✅ Audio duration ≈ video duration (within 0.2s)
- ✅ Audio bitrate > 40 kbps (too low = poor quality)
- ✅ Total file size makes sense for the content

## Pitfalls & Solutions

| Problem | Fix |
|---------|-----|
| **Original audio still present** | Ensure `-map 0:v` only captures video stream (not audio) |
| **TTS too long for its slot** | Shorten translation text, or combine with adjacent segment |
| **Audio overlap / muddy mix** | Adjust start times so segments don't overlap — chain sequentially |
| **TTS timing mismatch** | Check actual `.wav` durations with `ffprobe` before assembly: `ffprobe -v quiet -show_entries format=duration -of default=noprint_wrappers=1 file.wav` |
| **Sample rate mismatch** | Add `aresample=48000` in filter chain |
| **Mono → stereo** | Add `aformat=sample_fmts=fltp:channel_layouts=stereo` at end of filter chain |
| **TTS voices too robotic** | Use --rate/--pitch/--volume for emotional color; avoid very short pauses by adjusting text phrasing |
| **TTS too long for slot (esp. Vietnamese)** | Vietnamese TTS is typically 1.2-1.5x longer than Korean. Shorten text, combine adjacent segments, or shift to sequential timing |
| **TTS too short for slot** | Add ellipsis `"..."` to slow delivery, or let next segment start earlier in sequential mode |
| **Audio cuts off after first segment** | ❗ Use `duration=longest` not `duration=first` in amix filter. `duration=first` ends when the FIRST input ends — everything after the first segment is silent |
| **Video has watermark** | Some TikTok formats include watermarks (`format_note: "watermarked"`) — pick a non-watermarked format |

## Reference Files

- `references/korean-to-vietnamese-example.md` — Full worked example: Korean drama TikTok → Vietnamese dubbing with character voices, emotion settings, timing calculations, and the critical `duration=longest` bug fix.
- `references/srt-subtitle-generation.md` — Multi-language SRT subtitle generation from Korean video using Whisper + translation. Covers local Python pipeline and web-based tools for Dailymotion upload.

## Directory Structure Convention

```
project/
├── original.mp4          # Source video
├── original_audio.wav    # Extracted audio for Whisper
├── tts/                  # TTS segment files
│   ├── seg01.wav
│   ├── seg02.wav
│   └── ...
├── vietnamese_dub.mp4    # Final output
```

## Tools Used

- `yt-dlp` — download videos (TikTok, YouTube, etc.)
- `whisper` (openai-whisper) — speech-to-text
- `edge-tts` — text-to-speech (Microsoft Edge TTS engine)
- `ffmpeg` — audio extraction, filter graph assembly, muxing
- LLM — translation between languages
