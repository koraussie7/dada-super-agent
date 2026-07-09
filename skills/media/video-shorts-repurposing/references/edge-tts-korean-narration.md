# edge-tts Korean Narration for Shorts

## Voice
- **Korean**: `ko-KR-SunHiNeural` — natural female Korean voice, free, no API key
- **English**: `en-US-JennyNeural` — natural female US English voice

## Installation
```bash
pip install edge-tts
```

## Key Pattern: Async TTS + Subtitles in Same Request

The `generate_tts()` function must be `async def` and called via `asyncio.run()` from the main entry point:

```python
import asyncio

async def generate_tts(text, output_path, lang="en"):
    voice = "en-US-JennyNeural" if lang == "en" else "ko-KR-SunHiNeural"
    audio_path = Path(str(output_path) + ".mp3")
    srt_path = Path(str(output_path) + ".srt")

    try:
        import edge_tts
        
        # Step 1: Generate audio
        communicate = edge_tts.Communicate(text, voice)
        await communicate.save(str(audio_path))
        if not audio_path.exists():
            return None, None

        # Step 2: Generate SRT from SentenceBoundary events (works for Korean)
        communicate = edge_tts.Communicate(text, voice)
        subs = []
        async for chunk in communicate.stream():
            if chunk["type"] == "SentenceBoundary":
                offset = chunk.get("offset", 0) / 10_000_000  # 100ns → seconds
                duration = chunk.get("duration", 0) / 10_000_000
                txt = chunk.get("text", "")
                if offset > 0 and duration > 0 and txt:
                    end = offset + duration
                    ss = f"{int(offset//3600):02d}:{int((offset%3600)//60):02d}:{offset%60:06.3f}".replace('.', ',')
                    se = f"{int(end//3600):02d}:{int((end%3600)//60):02d}:{end%60:06.3f}".replace('.', ',')
                    subs.append(f"{len(subs)+1}\n{ss} --> {se}\n{txt}\n")
        
        srt = "\n".join(subs)
        if srt:
            srt_path.write_text(srt)
        else:
            # Fallback: single subtitle for full duration
            dur = get_audio_duration(audio_path) or 5.0
            srt_path.write_text(f"1\n00:00:00,000 --> 00:00:{int(dur):02d},000\n{text}\n\n")
        
        return str(audio_path), str(srt_path)
    except Exception as e:
        log(f"TTS error: {e}")
        return None, None
```

## Main Entry Point Pattern

```python
def main():
    # ... argparse ...
    if args.recipe:
        asyncio.run(process_recipe(args.recipe, args.lang))
        # process_recipe is async def and calls await generate_tts()
```

## Critical: Korean Subtitles Do NOT Use SubMaker

`edge_tts.SubMaker` expects `WordBoundary` events. Korean voice `ko-KR-SunHiNeural` emits only `SentenceBoundary` events. Using `SubMaker.get_srt()` returns an **empty string** for Korean. Always implement custom SRT generation from `SentenceBoundary` chunks as shown above.

## Narration Text Template Pattern

```python
NARRATION_TEXTS = {
    "default": ["지금부터 공개하는 이 장면, 드라마 팬들 사이에서 입소문 난 명장면입니다.", ...],
    "로맨스": ["두 사람의 운명적인 만남, 이 순간을 위해 모든 게 시작되었습니다.", ...],
    "스릴러": ["긴장감이 최고조에 달하는 순간입니다. 숨죽이고 지켜봐주세요.", ...],
    "코미디": ["상상 이상의 상황이 펼쳐집니다. 웃음 참지 마세요.", ...],
    "액션": ["손에 땀을 쥐게 하는 액션, 스크린을 뚫고 나올 듯한 박진감!", ...],
}

def generate_narration_text(drama_title="", genre="", channel=""):
    templates = NARRATION_TEXTS.get(genre, NARRATION_TEXTS["default"])
    template = random.choice(templates)
    if drama_title:
        intro = f"{channel} 「{drama_title}」에서 가장 뜨거웠던 장면을 소개합니다." if channel else f"「{drama_title}」 가장 화제가 된 명장면을 소개합니다."
    else:
        intro = "오늘 소개할 명장면, 지금 바로 확인하세요."
    return f"{intro} {template}".strip()
```

## FFmpeg Burn-in: Subtitles Filter

```bash
ffmpeg -i video.mp4 -i narration.mp3 \
  -filter_complex "subtitles=narration.srt:force_style='FontName=Noto Sans CJK KR Bold,FontSize=16,PrimaryColour=&H00FFFFFF,BorderStyle=1,Outline=2,Shadow=0,MarginV=60'" \
  -map "[vout]" -map "[a]" final_short.mp4
```

The subtitle filter must be in the SAME filter_complex as audio mixing when both are present:

```python
# Build filter complex string with both audio mix and subtitle burn-in
fcx = ";".join(audio_filter_parts)
if sub_filter:
    fcx += f";[0:v]{sub_filter}[vout]"
```
