---
name: korean-voice-command
description: 한국어 음성명령 인터페이스 — Telegram 음성 메시지로 한국어 명령 처리 및 한국어 TTS 응답
version: 1.0.0
---

# 한국어 음성명령 인터페이스

Hermes Gateway의 Telegram 연동을 통해 한국어 음성 명령을 처리합니다.

## 설정

### 1. STT (음성→텍스트)

```yaml
# ~/.hermes/config.yaml
stt:
  provider: local        # local (faster-whisper) or openai
  language: ko           # 한국어
  max_recording_seconds: 30
```

로컬 Whisper 설치:
```bash
pip install faster-whisper
```

### 2. TTS (텍스트→음성) — 한국어

```yaml
tts:
  provider: edge                    # Edge TTS (무료, 한국어 지원)
  edge:
    voice: ko-KR-SunHiNeural        # 여성 | ko-KR-HyunsuMultilingualNeural (남성)
  auto_tts: true                    # 자동 음성 응답
```

### 3. 웨이크 워드 설정 (선택)

Telegram DM에서 특정 봇만 음성 명령을 받도록 설정:
```yaml
# ~/.openclaw/openclaw.json or hermes config
channels:
  telegram:
    accounts:
      default:
        enabled: true
        allowFrom: ["655998421"]     # 사용자 ID
```

## 한국어 Edge TTS Voices

| 음성 | 성별 | 스타일 |
|------|------|--------|
| `ko-KR-SunHiNeural` | 여성 | 부드럽고 긍정적 |
| `ko-KR-InJoonNeural` | 남성 | 친근하고 긍정적 |
| `ko-KR-HyunsuMultilingualNeural` | 남성 | 다국어 지원, 친근함 |

## 음성 명령 패턴

Telegram에서 음성 메시지를 보내면 자동으로:
1. 음성 → 텍스트 변환 (Whisper 한국어)
2. 텍스트 명령 처리 (Hermes AI)
3. 응답 → TTS 음성 변환 (Edge TTS 한국어)
4. 음성 메시지로 자동 응답

## 확인

```bash
# TTS 테스트
edge-tts --voice ko-KR-SunHiNeural --text "안녕하세요, 음성 명령 시스템이 준비되었습니다." --write-media /tmp/test-kr.mp3

# STT 확인
hermes doctor | grep -i stt

# 전체 상태
hermes config show | grep -A 2 "stt\|tts"
```
