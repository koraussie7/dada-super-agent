# Korean Shorts Enhancement — FFmpeg + TTS + SRT Workflow

## process_recipe_shorts.py Enhancement Pipeline

### Before (simple crop + text):
```
Source MP4 → crop 9:16 → drawtext (English title + product) → BGM → output
```

### After (full Korean enhancement):
```
Source MP4 → crop 9:16 → drawtext (Korean title top + product mid + link bottom)
          → edge-tts Korean TTS (ko-KR-SunHiNeural) → narration MP3 + SRT
          → mix BGM + narration → burn SRT into video → output
```

## Recipe Data Fields for Korean Support

```python
{
    "title_ko": "김치볶음밥 🍳",         # Korean title (displays top)
    "summary": "5분이면 완성되는 김치볶음밥!",  # Korean summary (mid-video)
    "narration_ko": "오늘은 김치볶음밥을...",  # Full TTS narration text
}
```

## FFmpeg Drawtext Parameters

### Top: Title
```python
f"drawtext=text='{title_ko}':fontfile={FONT}:fontsize=32:fontcolor=white:"
f"x=(w-text_w)/2:y=h*0.03:box=1:boxcolor=black@0.6:boxborderw=8:"
f"enable='between(t,0,{duration})'"
```

### Middle: Product Info
```python
f"drawtext=text='🛒 {product} {price}':fontfile={FONT}:fontsize=22:fontcolor=yellow:"
f"x=(w-text_w)/2:y=h*0.82:box=1:boxcolor=black@0.7:boxborderw=6:"
f"enable='between(t,3,{duration})'"
```

### Bottom: Store Link
```python
f"drawtext=text='🔗 {store}: kstore.privseai.com':fontfile={FONT}:fontsize=16:fontcolor=#87CEEB:"
f"x=(w-text_w)/2:y=h*0.90:box=1:boxcolor=black@0.5:boxborderw=4:"
f"enable='between(t,3,{duration})'"
```

## SRT Burn-In

```bash
ffmpeg -i input.mp4 \
  -vf "subtitles=narration.srt:force_style='FontName=Noto Sans CJK KR Bold,FontSize=18,PrimaryColour=&H00FFFFFF,BorderStyle=1,Outline=2,Shadow=0,MarginV=120'" \
  -c:v libx264 -preset fast -crf 22 -c:a copy output.mp4
```

## TTS Narration Generation (edge-tts)

```python
import edge_tts
text = "한국어 내레이션 텍스트..."
communicate = edge_tts.Communicate(text, "ko-KR-SunHiNeural")
await communicate.save("narration.mp3")

# SRT from SentenceBoundary events
communicate = edge_tts.Communicate(text, "ko-KR-SunHiNeural")
async for chunk in communicate.stream():
    if chunk["type"] == "SentenceBoundary":
        offset = chunk["offset"] / 10_000_000  # microseconds to seconds
        duration = chunk["duration"] / 10_000_000
        txt = chunk["text"]
        # Build SRT entry
```

### Fallback SRT (when edge-tts doesn't provide SentenceBoundary):
Split text by sentence-ending punctuation, estimate per-sentence duration from total audio length.

## Pitfalls

1. **edge-tts network dependency** — requires connectivity to Microsoft TTS servers. On blocked networks, TTS silently fails. The script falls back to BGM-only gracefully.
2. **FFmpeg filter complexity** — Running crop + drawtext × 3 + subtitles + audio mixing in one command can timeout on loaded servers. Split into stages: (a) crop+text, (b) audio mix+SRT burn.
3. **Noto CJK font required** — `NotoSansCJK-Bold.ttc` must be installed at FONT path. If Korean text renders as boxes, the font file is missing.
4. **FFprobe dependency** — Duration detection uses ffprobe. If it fails (e.g., corrupt MP4), the script defaults to 30s.

## Quick Test

```bash
# Verify font exists
ls -la /usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc

# Test edge-tts standalone
python3 -c "import asyncio; import edge_tts; print(edge_tts.list_voices())"

# Test drawtext
ffmpeg -y -f lavfi -i color=c=black:s=1080x1920:d=5 \
  -vf "drawtext=text='테스트':fontfile=/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc:fontsize=32:fontcolor=white:x=(w-text_w)/2:y=h*0.03" \
  -c:v libx264 -preset ultrafast /tmp/test_korean.mp4
```
