# Multi-Language SRT Subtitle Generation for Korean Video

Generate SRT subtitle files from Korean audio/video content, then translate into multiple languages for OTT platforms (Dailymotion, etc.).

## Workflow

```
Video (Korean audio) → Whisper STT → Korean SRT → Translate → Multi-lingual SRT files
```

## Method 1: Local Python (Whisper + Google Translate)

### Requirements
```bash
pip install openai-whisper googletrans==4.0.0-rc1
```

### Korean → SRT (with `task="transcribe"`)
```python
import whisper

model = whisper.load_model("large-v3")
result = model.transcribe("korean_video.mp4", language="ko", task="transcribe")

with open("subtitles_ko.srt", "w", encoding="utf-8") as f:
    for i, seg in enumerate(result["segments"]):
        start_s, end_s, text = seg["start"], seg["end"], seg["text"].strip()
        def t(sec): h=int(sec//3600);m=int((sec%3600)//60);s=int(sec%60);ms=int((sec%1)*1000);return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"
        f.write(f"{i+1}\n{t(start_s)} --> {t(end_s)}\n{text}\n\n")
```

### Korean → English SRT (with `task="translate"`)
```python
result = model.transcribe("korean_video.mp4", language="ko", task="translate")
# Outputs English text
```

### Multi-language translation
```python
from googletrans import Translator

translator = Translator()
targets = {"en": "English", "ja": "Japanese", "zh-cn": "Chinese", "es": "Spanish"}

# First get Korean segments
result = model.transcribe("korean_video.mp4", language="ko", task="transcribe")
korean_texts = [seg["text"].strip() for seg in result["segments"]]
times = [(seg["start"], seg["end"]) for seg in result["segments"]]

for lang_code, lang_name in targets.items():
    translated = [translator.translate(t, src="ko", dest=lang_code).text for t in korean_texts]
    with open(f"subtitles_{lang_code}.srt", "w", encoding="utf-8") as f:
        for i, ((start, end), txt) in enumerate(zip(times, translated)):
            def t2(sec): h=int(sec//3600);m=int((sec%3600)//60);s=int(sec%60);ms=int((sec%1)*1000);return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"
            f.write(f"{i+1}\n{t2(start)} --> {t2(end)}\n{txt}\n\n")
```

## Method 2: Web Tools (No Code)

| Tool | Free Limit | Korean? | SRT Export |
|------|-----------|---------|------------|
| **TurboScribe** (turboscribe.ai) | 30min/day | ✅ | ✅ |
| **Fliki** (fliki.ai) | 5min/month | ✅ | ✅ |
| **AutoCaption** (autocaption.io) | 30min/month | ✅ | ✅ |
| **CapCut** (capcut.com) | Unlimited | ✅ | ✅ SRT |
| **Veed.io** (veed.io) | 10min/week | ✅ | ✅ |

## Uploading to Dailymotion

### Option A: AI Auto-Generate (Premium/Pro)
```text
Dailymotion Studio → Video → Subtitles → Generate AI subtitles → Select language (up to 4)
```
Supports Korean (ko) for original audio → auto-generated Korean subtitles.
Premium/Pro: auto-translate to 140+ languages.

### Option B: Manual SRT Upload (All accounts)
```text
Dailymotion Studio → Video → Subtitles → Upload subtitles → Select language → Choose .srt file
```
Repeat for each language. SRT format required.

## Whisper Model Recommendations

| Model | Speed | Accuracy | SRT Quality |
|-------|-------|----------|-------------|
| `tiny` | ⚡ 1x | Fair | Character errors in Korean |
| `small` | ⚡ 2-3x | Good | Most Korean words correct |
| `medium` | 4-5x | Great | Minor errors |
| `large-v3` | 5-10x | Excellent | 95%+ Korean accuracy |
