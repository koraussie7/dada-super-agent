---
name: whisper-srt
description: Generate multi-language SRT subtitles from video/audio using OpenAI Whisper with translation pipeline.
category: mlops
tags:
  - whisper
  - subtitle
  - SRT
  - transcription
  - translation
  - video-processing
trigger: user asks to generate subtitles, create SRT, transcribe Korean video, add multi-language captions to Dailymotion, or install Whisper for subtitle generation
---

# Whisper SRT — AI Subtitle Generation Pipeline

Generate `.srt` subtitle files from video/audio using OpenAI Whisper, with automatic multi-language translation (Korean → English, Japanese, Chinese, Spanish, etc.).

## When to Use

- User needs **Korean subtitles** from a Korean-language video
- User needs **multi-language SRT files** for Dailymotion/YouTube upload
- User asks to set up an **offline subtitle generation pipeline** on a server
- User wants to add **auto-generated captions** to video content

## Quick Setup

```bash
# Create project
mkdir -p ~/srt-generator && cd ~/srt-generator

# Venv + deps
python3 -m venv venv
source venv/bin/activate
pip install openai-whisper deep-translator

# Need ffmpeg on system
apt install ffmpeg  # or brew install ffmpeg
```

## Model Selection

| Model  | Params | Speed (CPU) | Accuracy | When to use              |
|--------|--------|-------------|----------|--------------------------|
| tiny   | 39M    | ⚡⚡⚡⚡⚡   | ★★☆      | Quick tests, short clips |
| base   | 74M    | ⚡⚡⚡⚡     | ★★★      | Rough drafts             |
| small  | 244M   | ⚡⚡⚡       | ★★★★     | General purpose, fast    |
| medium | 769M   | ⚡⚡         | ★★★★★    | Good accuracy            |
| large-v3 | 1550M | ⚡         | ★★★★★★   | Maximum accuracy         |

### ⚡ GPU vs CPU Performance

**GPU (CUDA):** Standard `openai-whisper` works well with any model size.
**CPU-only:** `openai-whisper` is 10-50× slower than GPU. For long videos (>10 min), use `faster-whisper` instead:

```bash
pip install faster-whisper
```

`faster-whisper` uses CTranslate2 and onnxruntime for 4-6× CPU speedup with `int8` quantization:

```python
from faster_whisper import WhisperModel
model = WhisperModel("small", device="cpu", compute_type="int8")
segments, info = model.transcribe("audio.wav", language="ko", beam_size=5)
for seg in segments:
    print(f"[{seg.start:.1f}s → {seg.end:.1f}s] {seg.text.strip()}")
```

**Real-world benchmark (CPU, 36-min Korean video, `small` model):**
| Engine | Time | Notes |
|--------|------|-------|
| `openai-whisper` small | >10 min (timed out) | ~300s per 36min audio |
| `faster-whisper` small int8 | ~4 min | Usable for production |

**Recommendation:** Always use `faster-whisper` on CPU servers. Use `compute_type="int8"` for best speed, `compute_type="float16"` for better accuracy on capable hardware.

**Important:** First run downloads the model weights automatically (cached at `~/.cache/whisper/` or `~/.cache/huggingface/hub/` for faster-whisper).

## Pipeline Steps

### 1. Transcribe (Korean → Korean SRT)
```python
import whisper
model = whisper.load_model("medium", device="cpu")
result = model.transcribe("video.mp4", language="ko", task="transcribe")
```
Outputs `video.ko.srt` with Korean transcription.

### 2. Translate (Korean → English SRT)
Whisper has a built-in `task="translate"` that transcribes Korean audio and outputs English text directly:
```python
en_result = model.transcribe("video.mp4", language="ko", task="translate")
```

### 3. Translate to additional languages (Korean → Japanese, Chinese, etc.)
Use `deep-translator` with Google Translate backend for the remaining languages:
```python
from deep_translator import GoogleTranslator
translator = GoogleTranslator(source="ko")
translated = translator.translate(text, target="ja")
```

### 4. Save as SRT
SRT format:
```
1
00:00:01,500 --> 00:00:04,200
안녕하세요, 오늘은 새로운 영상을 소개합니다.

2
00:00:04,500 --> 00:00:08,000
Hello, today I'm introducing a new video.
```

## Usage Examples

```bash
# Korean SRT only
python3 srt-gen.py korean_drama.mp4

# Korean + English + Japanese + Chinese
python3 srt-gen.py korean_drama.mp4 --translate en,ja,zh

# Fast with small model
python3 srt-gen.py korean_drama.mp4 --model small

# Max accuracy with large-v3
python3 srt-gen.py korean_drama.mp4 --model large-v3
```

## Integration with Dailymotion

Generated `.srt` files can be uploaded directly:
1. Dailymotion Studio → Videos → Select video
2. Subtitles tab → Upload subtitles
3. Select language → Choose `.srt` file
4. Repeat for each language

## Pitfalls

- **CPU-only is slow with openai-whisper**: 1-hour video with `medium` model takes ~15-30 mins on CPU. **Use `faster-whisper`** (pip install faster-whisper) with `compute_type="int8"` for 4-6× speedup on CPU. Standard openai-whisper on CPU is only viable for <5 min clips.
- **YouTube downloads may fail**: yt-dlp extraction without JS runtime may block some videos. Use `--js-runtimes` or `deno` if needed.
- **deep-translator rate limits**: Google Translate free API has ~600 requests/min limit. For long videos with many segments, add small delays or batch translations.
- **Background music reduces accuracy**: Whisper accuracy drops significantly when background music or noise is louder than speech.
- **Segment merging**: Whisper may split sentences mid-phrase. Post-processing to merge short adjacent segments improves subtitle readability.
- **Korean STT tip**: Always set `language="ko"` and `beam_size=5` for Korean. Auto-detection works but specifying language improves accuracy and avoids English fallback for mixed-language content.

## Reference

See `references/whisper-srt-setup.md` for the full installation log, dependency versions, and command reference.
