# Whisper SRT Setup Reference

## Installation Log (2026-05-25, privseai 225 server)

### System
- OS: Ubuntu (on privseai.com / 185.55.243.225)
- Python: 3.11.15
- ffmpeg: 6.1.1 (pre-installed)

### Dependencies installed
```
openai-whisper==20250625
torch==2.12.0 (CPU, no CUDA)
deep-translator==1.11.4
yt-dlp==2026.3.17
tiktoken==0.13.0
```

### Install commands
```bash
mkdir -p /root/srt-generator
cd /root/srt-generator
python3 -m venv venv
source venv/bin/activate
pip install openai-whisper deep-translator yt-dlp
```

### Script location
`/root/srt-generator/srt-gen.py` — main SRT generator
`/usr/local/bin/srt-gen` — global symlink

## Full Script: srt-gen.py

```python
#!/usr/bin/env python3
"""
SRT Generator — Whisper + 다국어 번역
사용법:
  srt-gen video.mp4                       # Korean SRT only
  srt-gen video.mp4 --translate en,ja,zh  # Korean + multi-language
  srt-gen video.mp4 --model small         # Faster model
"""

import argparse, os, sys, json
from pathlib import Path

LANG_NAMES = {
    "en": "English", "ja": "Japanese", "zh": "Chinese",
    "es": "Spanish", "fr": "French", "de": "German",
    "vi": "Vietnamese", "th": "Thai", "id": "Indonesian",
    "hi": "Hindi", "ru": "Russian", "ko": "Korean",
}

def save_srt(segments, output_path, lang="ko"):
    def to_srt_time(seconds):
        h = int(seconds // 3600)
        m = int((seconds % 3600) // 60)
        s = int(seconds % 60)
        ms = int((seconds % 1) * 1000)
        return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"
    with open(output_path, "w", encoding="utf-8") as f:
        for i, seg in enumerate(segments, 1):
            f.write(f"{i}\n{to_srt_time(seg['start'])} --> {to_srt_time(seg['end'])}\n{seg['text'].strip()}\n\n")
    print(f"  ✅ {lang:4s} → {Path(output_path).name} ({os.path.getsize(output_path)/1024:.0f} KB)")

def main():
    parser = argparse.ArgumentParser(description="Whisper SRT Generator")
    parser.add_argument("video", help="Input video file")
    parser.add_argument("--model", default="medium", help="Model size (tiny/base/small/medium/large-v3)")
    parser.add_argument("--translate", default="", help="Target languages (comma-sep: en,ja,zh)")
    parser.add_argument("--output", "-o", default="./output", help="Output directory")
    parser.add_argument("--device", default="cpu", help="cpu or cuda")
    args = parser.parse_args()

    out_dir = Path(args.output)
    out_dir.mkdir(parents=True, exist_ok=True)
    basename = Path(args.video).stem
    target_langs = [l.strip() for l in args.translate.split(",") if l.strip()]

    import whisper
    print(f"Loading {args.model}...")
    model = whisper.load_model(args.model, device=args.device)

    # Step 1: Korean transcription
    print(f"Transcribing {Path(args.video).name}...")
    result = model.transcribe(args.video, language="ko", task="transcribe", verbose=False)
    save_srt(result["segments"], out_dir / f"{basename}.ko.srt", "ko")

    # Step 2: Korean→English (built-in translate)
    if "en" in target_langs:
        print("Translating Korean→English...")
        en_result = model.transcribe(args.video, language="ko", task="translate", verbose=False)
        save_srt(en_result["segments"], out_dir / f"{basename}.en.srt", "en")
        target_langs = [l for l in target_langs if l != "en"]

    # Step 3: Other languages via deep-translator
    if target_langs:
        from deep_translator import GoogleTranslator
        translator = GoogleTranslator(source="ko")
        for lang_code in target_langs:
            translated = []
            for seg in result["segments"]:
                text = seg["text"].strip()
                try:
                    t = translator.translate(text, target=lang_code) if text else ""
                except:
                    t = text
                translated.append({"start": seg["start"], "end": seg["end"], "text": t})
            save_srt(translated, out_dir / f"{basename}.{lang_code}.srt", lang_code)

    print(f"\nDone! SRT files in {out_dir}/")

if __name__ == "__main__":
    main()
```

## Related: Starlette TemplateResponse Gotcha

When setting up FastAPI apps with Jinja2 templates (like the OTT platform recovery):

**Wrong** (causes `TypeError: unhashable type: 'dict'`):
```python
templates.TemplateResponse("index.html", {"request": request, ...})
```

**Correct** (Starlette API requires `request` as first positional arg):
```python
templates.TemplateResponse(request, "index.html", {"request": request, ...})
```

The error manifests as a 500 error with `jinja2.utils.LRUCache.__getitem__` failing because `name` is receiving a dict instead of a string.
