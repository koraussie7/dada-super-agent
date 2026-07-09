# Korean → Vietnamese Drama Dubbing Example

Source: `@feelkorean` TikTok (Twenty-Five Twenty-One drama clips)
Duration: 24s · 1080×1920

## Pipeline Steps Used

1. **Download**: `yt-dlp -f "h264_720p_345864-0"` (TikTok format with both codecs)
2. **STT**: Whisper `small` model, `--language ko`
3. **Translate**: LLM (Korean→Vietnamese), natural dialogue style
4. **TTS**: edge-tts with emotional parameters
5. **Assemble**: ffmpeg sequential timing + `amix=duration=longest`

## Segment Mapping

| # | Time | Korean | Vietnamese | Voice | Rate | Pitch | Emotion |
|---|------|--------|------------|-------|------|-------|---------|
| 1 | 0.0s | 기분이 어때? | Em thế nào rồi? | HoaiMy ♀ | -15% | -10Hz | 부드럽게 |
| 2 | 2.0s | 보고 싶어 | Nhớ em quá... | HoaiMy ♀ | -10% | -10Hz | 그리움 |
| 3 | 4.0s | 보고 싶은 기분이야 | Cảm giác nhớ em... | HoaiMy ♀ | -10% | -5Hz | 몽환적 |
| 4 | 6.0s | 너무 보고 싶어 | Nhớ em nhiều lắm! | HoaiMy ♀ | +0% | +10Hz | 강조 |
| 5 | 8.0s | 응 | Ừ... | HoaiMy ♀ | -20% | -15Hz | 조용히 |
| 6 | 10.0s | 나도 | Anh cũng vậy | NamMinh ♂ | +0% | +0Hz | 따뜻하게 |
| 7 | 12.0s | 언니 연주도 너무너무너무 | Chị ơi! Nhớ Yeondu quá! | HoaiMy ♀ | +10% | +20Hz | 장난기 |
| 8 | 14.0s | 너무 보고 싶어 | Nhớ em quá đi mất... | HoaiMy ♀ | -5% | +0Hz | 감정적 |
| 9 | 16.0s | 저도요 | Chị cũng nhớ em... | HoaiMy ♀ | -10% | -5Hz | 정중하게 |
| 10 | 18.0s | 보고 싶어 | Nhớ anh... | HoaiMy ♀ | -10% | -10Hz | 따뜻하게 |
| 11 | 20.0s | 보고 싶어 | Nhớ em... | HoaiMy ♀ | -10% | -10Hz | 부드럽게 |
| 12 | 22.0s | 엄마 아빠 너무 보고 싶어 | Nhớ ba mẹ quá... | HoaiMy ♀ | -15% | -5Hz | 진심 |

## Critical Bug Fixed

**The problem**: First render used `amix=duration=first` — output audio was only 2s (first segment).
**The fix**: Changed to `amix=duration=longest` — output audio became 24s (all segments).

```bash
# WRONG — cuts off after first segment
...amix=inputs=12:duration=first[audio]

# RIGHT — includes all segments
...amix=inputs=12:duration=longest[audio]
```

## Timing Calculation

Two approaches tried:

### Approach A: Strict 2s Windows
Each segment gets exactly 2s. Problem: seg07 (3.744s) overflows, seg05 (1.176s) leaves gap.

### Approach B: Sequential (used)
Each segment starts when previous ends. Calculated cumulative delays from ffprobe durations.

```python
# Pseudocode for calculating delays
delays = []
current = 0
for wav_file in segments:
    delays.append(current)
    dur = get_duration(wav_file)
    current += int(dur * 1000)  # add natural pause if desired
```

## Ffmpeg Assembly Command

```bash
ffmpeg -y \
  -i original.mp4 \
  -i seg01.wav -i seg02.wav ... -i seg12.wav \
  -filter_complex \
    "[1:a]adelay=0|0[a1]; \
     [2:a]adelay=1992|1992[a2]; \
     ...; \
     [12:a]adelay=21840|21840[a12]; \
     [a1][a2]...[a12]amix=inputs=12:duration=longest[audio]" \
  -map 0:v -map "[audio]" \
  -c:v copy -c:a aac -b:a 128k \
  vietnamese_dub.mp4
```
