# Character Identification via Vision Analysis

이 문서는 Whisper STT 결과만으로 등장인물을 구분하기 어려울 때,
영상 프레임을 vision_analyze로 분석하여 화자(話者)를 식별하는 패턴을 설명한다.

## Why This Matters

Whisper는 누가 말했는지 알려주지 않는다 — 단지 타임스탬프+텍스트만 제공한다.
드라마/영화 쇼츠는 여러 캐릭터가 등장하므로, 올바른 TTS 목소리(남성/여성)를
할당하려면 각 세그먼트의 화자를 알아야 한다.

## Workflow

### Step 1: Segment-boundary screenshots 추출

```bash
ffmpeg -y -i original.mp4 -vf "fps=1" -vframes 24 scene_%02d.jpg
```

### Step 2: Whisper 타임스탬프와 매칭

Whisper 출력 예시:
```
[00:00.000 --> 00:02.000]  기분이 어때?
[00:02.000 --> 00:04.000]  보고 싶어
[00:10.000 --> 00:12.000]  나도
```

각 세그먼트 시작 시간의 프레임을 vision_analyze로 확인:
- scene_00.jpg (0s) → 누가 말하는가?
- scene_10.jpg (10s) → "나도" 누가 말하는가?

### Step 3: vision_analyze 질문 패턴

```
vision_analyze(
  image_url="/root/korean-dub/scene_10.jpg",
  question="이 장면의 등장인물은 남성인가요 여성인가요? 말하는 사람이 누군지 알 수 있나요?"
)
```

### Step 4: 화자 판단 기준

| 신호 | 판단 |
|------|------|
| 입술이 움직이는 캐릭터가 보임 | 그 캐릭터가 말하는 중 |
| 전화 통화 중인 캐릭터 | 상대방 목소리는 들리지만 화면에 안 보일 수 있음 |
| 대명사("나도", "저도요") | 격식/비격식으로 화자 age/status 유추 |
| 호칭("언니", "오빠", "누나") | 화자의 성별 단서 제공 |

### Step 5: 캐릭터-세그먼트 매핑

분석 후 매핑 테이블을 만든다:
```python
segments = [
    (1, 0.0, "기분이 어때?",  "vi-VN-HoaiMyNeural",  "부드럽게"),   # 여성
    (6, 10.0, "나도",         "vi-VN-NamMinhNeural", "따뜻하게"),   # 남성
]
```

## 실제 예시 (Twenty-Five Twenty-One)

화자 분석 결과:
- 0-2s: "기분이 어때?" → 희도 (여) → HoaiMy, 부드럽게
- 2-4s: "보고 싶어" → 희도 (여) → HoaiMy, 그리움
- 10-12s: "나도" → 이진 (남) → NamMinh, 따뜻하게
- 16-18s: "저도요" → 연두/희도 → HoaiMy, 정중하게
- 22-24s: "엄마 아빠 너무 보고 싶어" → 희도 (여) → HoaiMy, 진심

## 주의사항

1. TikTok 쇼츠는 편집된 영상이라 한 캐릭터만 계속 나올 수 있다
2. 전화 통화 장면에서는 상대방 목소리가 나와도 화면에 안 보일 수 있다
3. 대명사와 호칭이 화자 성별의 가장 강력한 단서다:
   - "언니" → 여성이 여성에게 말함
   - "오빠" → 여성이 남성에게 말함
   - "누나" → 남성이 여성에게 말함
   - "형" → 남성이 남성에게 말함
