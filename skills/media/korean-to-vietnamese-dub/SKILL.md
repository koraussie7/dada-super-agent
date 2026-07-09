---
name: korean-to-vietnamese-dub
description: 한국어 영상을 베트남어로 더빙하는 전체 파이프라인. 영상 다운로드 → STT → 번역 → TTS → 오디오 교체까지 자동화.
domain: media
tags:
  - dubbing
  - vietnamese
  - korean
  - tts
  - whisper
  - ffmpeg
tier: 3
trigger: 사용자가 한국어 영상 링크를 주고 베트남어 더빙을 요청하면 이 스킬을 로드한다.
---

# 한국어 → 베트남어 더빙 파이프라인

> 🚨 **🔴 CRITICAL: amix duration=longest**
> ffmpeg의 `amix` 필터는 반드시 `duration=longest`로 설정할 것!
> `duration=first`가 기본값인데, 이걸로 하면 **첫 번째 WAV 파일 길이만 출력**되고
> 나머지 모든 오디오 세그먼트가 잘린다. 사용자가 "소리가 안 나와"라고 하면
> 99% 이 문제다. 항상 `amix=inputs=N:duration=longest`를 명시할 것.
>
> 검증 명령어: `ffprobe -v quiet -show_streams output.mp4 | grep audio`
> 오디오 duration이 비디오 duration과 유사해야 정상이다.

## 1. 작업 디렉토리 설정

```bash
mkdir -p /root/korean-dub/{tts,renders}
cd /root/korean-dub
```

## 2. 영상 다운로드

### TikTok
```bash
# 먼저 사용 가능한 포맷 확인
yt-dlp -F "URL"

# 비디오+오디오가 포함된 포맷 선택 (acodec이 none이 아닌 것)
# 보통 h264_720p_* 또는 bytevc1_* 포맷이 acodec: aac 포함
yt-dlp -f "h264_720p_XXXXX-0" -o "original.mp4" "URL"

# 또는 직접 링크에서 다운로드
yt-dlp -o "original.mp4" "URL"
```

> **⚠️ 주의:** `bestvideo+bestaudio` 조합은 TikTok에서 실패하는 경우가 많다. 반드시 `--list-formats`로 acodec이 있는 포맷을 직접 지정할 것.

### YouTube
```bash
yt-dlp -f "bestvideo[height<=1080]+bestaudio/best[height<=1080]" -o "original.mp4" "URL"
```

### 확인
```bash
ffprobe -v quiet -print_format json -show_streams original.mp4
```

## 3. 오디오 추출 (Whisper용)

```bash
ffmpeg -y -i original.mp4 -vn -acodec pcm_s16le -ar 16000 -ac 1 original_audio.wav
```

## 4. Whisper STT (한국어 음성 → 텍스트)

```bash
whisper original_audio.wav --model small --language ko --output_format json 2>&1
```

> **참고:** CPU에서 실행 시 FP16 경고가 뜨지만 정상 동작한다. GPU가 있으면 `--device cuda` 사용.

### 출력 예시 (세그먼트 + 타임스탬프)
```
[00:00.000 --> 00:02.000]  기분이 어때?
[00:02.000 --> 00:04.000]  보고 싶어
...
```

## 5. 캐릭터 분석 (선택사항)

Whisper STT는 **누가 말했는지 알려주지 않는다**. 드라마에 여러 캐릭터가 등장하면
vision_analyze로 각 세그먼트의 화자를 식별해야 한다.

### Segment-boundary screenshots 추출

```bash
ffmpeg -y -i original.mp4 -vf "fps=1" -vframes 24 scene_%02d.jpg
```

### Whisper 타임스탬프와 매칭 후 vision_analyze

Whisper 출력의 각 세그먼트 **시작 시간**에 해당하는 프레임을 확인:

```
vision_analyze(
  image_url="/root/korean-dub/scene_10.jpg",
  question="이 장면의 등장인물은 남성인가요 여성인가요?
            말하는 사람이 누군지 알 수 있나요? (입 모양, 자세, 표정)"
)
```

### 화자 판단 단서

| 단서 | 의미 |
|------|------|
| 호칭 "언니" | → 여성이 여성에게 말함 |
| 호칭 "오빠" | → 여성이 남성에게 말함 |
| 호칭 "누나" | → 남성이 여성에게 말함 |
| 입술 움직임 | 화면에 보이는 캐릭터가 말하는 중 |
| 전화 통화 | 상대방은 화면에 안 보일 수 있음 |
| 대명사 "나도" | → 보통 남성 사용 (문맥 따라 다름) |
| 대명사 "저도요" | → 정중체, 성별 중립 |

> 자세한 가이드는 `references/character-id-vision.md` 참고.

### 캐릭터-세그먼트 매핑 예시 (Twenty-Five Twenty-One)

```python
# (세그먼트, 시작시간, 한국어, TTS 목소리, 감정)
[
    (1, 0.0, "기분이 어때?",  "vi-VN-HoaiMyNeural",  "부드럽게"),     # 희도 (여)
    (2, 2.0, "보고 싶어",     "vi-VN-HoaiMyNeural",  "그리움"),       # 희도 (여)
    (6, 10.0, "나도",         "vi-VN-NamMinhNeural", "따뜻하게"),     # 이진 (남)
    (9, 16.0, "저도요",       "vi-VN-HoaiMyNeural",  "정중하게"),     # 연두 (여)
]
```

### CPU 성능 문제 → faster-whisper 대체

표준 `whisper`(`openai-whisper`)는 CPU에서 **매우 느리다**. 36분 분량 한국어 오디오를 `small` 모델로 처리 시 **600초(10분) 타임아웃**이 발생할 수 있다.

**해결책: faster-whisper (CTranslate2 기반)**
```bash
pip install faster-whisper
```

```python
from faster_whisper import WhisperModel
model = WhisperModel("small", device="cpu", compute_type="int8")
segments, info = model.transcribe("audio.wav", language="ko", beam_size=5)
for seg in segments:
    print(f"[{seg.start:.1f}s → {seg.end:.1f}s] {seg.text.strip()}")
```

**성능 비교** (CPU only, 36분 오디오):
| 모델 | 소요 시간 | 비고 |
|------|-----------|------|
| whisper `small` (CPU) | >600s 타임아웃 | FP32, 실용 불가 |
| faster-whisper `small` (CPU int8) | ~120s | CTranslate2 최적화 |
| whisper `tiny` (CPU) | >300s | 여전히 느림 |

**핵심:** `compute_type="int8"`가 필수 — FP32는 CPU에서 4-5배 느리다.

## 6. 번역 (한국어 → 베트남어)

각 세그먼트를 자연스러운 베트남어 대화체로 번역한다. K-드라마 스타일을 살리되 베트남어 감정 표현을 풍부하게 넣는다.

### 일반적인 번역 패턴 (스물다섯 스물하나 예시)

| 한국어 | 베트남어 | 상황 |
|--------|----------|------|
| 기분이 어때? | Em thế nào rồi? | 부드러운 질문 |
| 보고 싶어 | Nhớ em quá... | 그리움 |
| 너무 보고 싶어 | Nhớ em nhiều lắm! / Nhớ em quá đi mất... | 강한 그리움 |
| 응 | Ừ... | 조용한 대답 |
| 나도 | Anh cũng vậy (남성) / Em cũng vậy (여성) | 동의 |
| 저도요 | Em cũng vậy ạ / Chị cũng nhớ em... | 정중한 표현 |
| 엄마 아빠 너무 보고 싶어 | Nhớ ba mẹ quá... | 진심 가득 |

### 번역 규칙
- **등장인물 성별에 맞춰** 대명사 선택: `anh`(남→여), `em`(여→남/동생), `chị`(언니/누나)
- 한국 드라마의 **감정 톤을 유지**하되 베트남어로 자연스럽게
- 말줄임표(...)나 느낌표(!)로 감정 표현 강화
- 호칭(`Chị ơi`, `Anh ơi`)을 적절히 사용

## 7. TTS 생성 (edge-tts)

### 사용 가능한 베트남어 목소리

| 목소리 | 성별 | 특징 |
|--------|------|------|
| `vi-VN-HoaiMyNeural` | 여성 | Friendly, Positive — 기본 여성 |
| `vi-VN-NamMinhNeural` | 남성 | Friendly, Positive — 남성 캐릭터 |

### 감정 표현 옵션

| 감정 | rate | pitch | 예시 텍스트 |
|------|------|-------|------------|
| 부드러운/그리움 | -15% ~ -10% | -10Hz ~ -5Hz | "Nhớ em quá..." |
| 장난기/기쁨 | +5% ~ +15% | +15Hz ~ +25Hz | "Chị ơi!" |
| 강조/진지 | +0% | +5Hz ~ +10Hz | "Nhớ em nhiều lắm!" |
| 조용한/정중 | -20% ~ -10% | -15Hz ~ -5Hz | "Ừ..." / "Em cũng vậy ạ" |
| 남성(기본) | +0% | +0Hz | 기본값 사용 |

### 실행 명령어

```bash
edge-tts --voice vi-VN-HoaiMyNeural --rate "-10%" --pitch "-10Hz" \
  --text "Nhớ em quá..." \
  --write-media /root/korean-dub/tts/seg01.wav
```

> **참고:** edge-tts는 rate(-50% ~ +50%)와 pitch(-100Hz ~ +100Hz) 조절로 감정 표현이 가능하다. 기본 rate=+0%, pitch=+0Hz.

### 🎭 감정 라벨 시스템 (Drama Dubbing)

드라마 더빙 시 각 세그먼트에 **감정 라벨 + 이모지**를 붙여 일관성 유지:

```python
segments = [
    # (seg_id, start, 한글,      voice,     rate,   pitch,  감정)
    ("seg01", 0.0, "기분이 어때?", "HoaiMy", "-15%", "-10Hz", "💭 부드럽게"),
    ("seg02", 2.0, "보고 싶어",    "HoaiMy", "-10%", "-10Hz", "😢 그리움"),
    ("seg03", 4.0, "보고 싶은 기분이야", "HoaiMy", "-10%", "-5Hz", "🌙 몽환적"),
    ("seg04", 6.0, "너무 보고 싶어", "HoaiMy", "+0%", "+10Hz", "😊 강조"),
    ("seg05", 8.0, "응",            "HoaiMy", "-20%", "-15Hz", "🤗 조용히"),
    ("seg06", 10.0, "나도",         "NamMinh", "+0%", "+0Hz",  "🧑 남자 목소리"),
    ("seg07", 12.0, "언니 연주도 너무너무너무", "HoaiMy", "+10%", "+20Hz", "🎀 장난기"),
    ("seg08", 14.0, "너무 보고 싶어", "HoaiMy", "-5%", "+0Hz",  "💕 감정적"),
    ("seg09", 16.0, "저도요",       "HoaiMy", "-10%", "-5Hz",  "🙇 정중하게"),
    ("seg10", 18.0, "보고 싶어",    "HoaiMy", "-10%", "-10Hz", "💞 따뜻하게"),
    ("seg11", 20.0, "보고 싶어",    "HoaiMy", "-10%", "-10Hz", "💞 따뜻하게"),
    ("seg12", 22.0, "엄마 아빠 너무 보고 싶어", "HoaiMy", "-15%", "-5Hz", "😢 진심"),
]
```

이모지 라벨을 TTS 생성 후 검증 시에도 사용하면 **어떤 감정으로 생성했는지** 바로 확인 가능.

### 긴 문장 처리 (Combined Segment)

원본 Whisper 세그먼트가 2s로 나뉘어 있어도, 베트남어 번역이 길어질 수 있다.
예: `"언니 연주도 너무너무너무" (2s) + "너무 보고 싶어" (2s) = 4s 윈도우`

이 경우 두 세그먼트를 **하나의 자연스러운 문장으로 합쳐서** TTS 생성:
```python
# Bad: seg07 3.7s가 2s 윈도우에 안 맞음 → overlapping
# Good: seg07+seg08을 4s 윈도우에 맞춰 하나로 생성
combined_text = "Chị ơi! Em nhớ Yeondu quá đi mất! Nhớ em quá đi mất..."
# rate 조절로 4s 이내로 맞춤 (3.5~3.9s 목표)
```

### 타이밍 측정
```bash
ffprobe -v quiet -show_entries format=duration \
  -of default=noprint_wrappers=1 /root/korean-dub/tts/seg01.wav
```

## 8. 오디오 조립 (ffmpeg)

### 🎯 타이밍 전략 결정 트리

```
TTS durations이 2s 윈도우 ±0.3s 이내다?
  ├─ YES → 전략 A (원본 타임스탬프 유지)
  │        : 각 seg를 Whisper 타임스탬프에 delay만 걸어 배치
  │        : seg07이 3.7s처럼 2s를 초과하면 → atrim으로 자르거나
  │        : rate를 +10~15% 높여서 재생성
  │
  └─ NO  → 전략 B (순차 타이밍)
           : 각 seg가 끝나는 대로 다음 seg가 시작
           : pause_ms=200~300으로 자연스러운 간격 추가
           : scripts/calculate_delays.py 사용 권장
```

### 전략 A) 원본 타임스탬프 유지 (2초 윈도우)
Whisper가 감지한 원본 타임스탬프를 그대로 사용한다. 각 세그먼트 시작 시간에 delay를 건다.
```bash
# seg01: delay=0, seg02: delay=2000, seg03: delay=4000, ...
ffmpeg -y -i original.mp4 \
  -i tts/seg01.wav -i tts/seg02.wav -i tts/seg03.wav ... \
  -filter_complex \
    "[1:a]adelay=0|0[a1]; \
     [2:a]adelay=2000|2000[a2]; \
     ... ; \
     [a1][a2]...[aN]amix=inputs=N:duration=longest[audio]" \
  -map 0:v -map "[audio]" \
  -c:v copy -c:a aac -b:a 128k \
  vietnamese_dub.mp4
```

#### B) 순차 타이밍 (Sequential) — 권장

각 음성이 끝나는 대로 다음 음성이 자연스럽게 시작된다. 드라마 더빙에 더 적합.

계산 스크립트 제공 (`scripts/calculate_delays.py`):
```bash
# seg*.wav 파일들의 duration을 자동으로 읽어서 delay 계산
python3 scripts/calculate_delays.py

# pause 간격 조절
python3 scripts/calculate_delays.py --pause 200

# 수동 duration 목록 제공
python3 scripts/calculate_delays.py \
  --durations 1.992 1.776 2.040 2.088 1.176 1.800 3.744 2.184 2.016 1.512 1.536 2.064
```

> **⚠️ 중요:** `amix`의 `duration`은 반드시 `longest`로 설정할 것. `first`(기본값)로 하면 첫 번째 입력 길이만 출력된다!

### 모노 → 스테레오 변환
TTS 파일은 기본 모노(1채널). ffmpeg가 자동 변환하지만 `aformat` 필터로 명시 지정 가능:
```bash
aformat=sample_fmts=fltp:channel_layouts=stereo
```

## 9. 결과 검증

```bash
# 오디오 길이 확인 (video와 audio 길이가 비슷해야 함)
ffprobe -v quiet -print_format json -show_streams vietnamese_dub.mp4 | python3 -c "
import sys, json
d = json.load(sys.stdin)
for s in d['streams']:
    print(f\"{s['codec_type']}: {s.get('codec_name','?')} - {s.get('duration','?')}s\")
"
```

## 10. 전송

```bash
# 텔레그램
send_message(target="telegram", message="MEDIA:/root/korean-dub/vietnamese_dub.mp4\\n설명")
```

## ⚠️ 주의사항 및 팁

1. **TikTok 다운로드:** `bestvideo+bestaudio`가 실패하면 `--list-formats`로 acodec이 있는 포맷을 찾아 직접 지정
2. **세그먼트가 2s 윈도우보다 긴 경우:** rate를 +10~15% 높여서 재생성, 또는 atrim 사용
3. **세그먼트가 2s 윈도우보다 짧은 경우:** 자연스러운 silence 간격으로 처리 (amix가 자동 처리)
4. **Whisper가 CPU에서 느린 경우:** `--model tiny` 또는 `--model base` 사용
5. **TTS rate/pitch:** 지나치게 조절하면 음질이 나빠짐. rate ±20%, pitch ±25Hz 이내 권장
6. **whisper 미설치 시:** `pip install openai-whisper` (GPU 있으면 torch 포함 설치, 시간 소요)
7. **edge-tts 미설치 시:** `pip install edge-tts`
8. **화자 판단:** 대명사/호칭이 가장 강력한 단서. vision 분석은 보조 수단. `references/character-id-vision.md` 참고
