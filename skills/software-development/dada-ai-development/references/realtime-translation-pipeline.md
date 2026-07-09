# Real-Time Translation Pipeline Integration

Integrating LiveTranslate and/or simulstream with DADA-AI for real-time audio translation and AI agent voice interface.

## Overview

Combine DADA-AI (Matrix + Multi-Agent AI) with desktop real-time translation tools:

- **LiveTranslate** (Windows, Python/PyQt6) — System-wide audio capture + ASR + LLM translation + overlay
- **simulstream** (Python library) — Research-grade streaming speech recognition/translation + evaluation metrics

## Architecture

```
[Desktop Apps / Videos / Mic]
         │
         ▼
LiveTranslate (Windows, system audio + mic capture)
         ├─ ASR: SenseVoice / faster-whisper / FunASR Nano
         ├─ LLM Translation: DeepSeek / GPT / Ollama (API-compatible)
         └─ Output: Transparent overlay + JSON logs
              │
              ├─ User sees subtitles on overlay (real-time)
              └─ Translation data sent to DADAA → Matrix rooms
                   │
                   ▼
         simulstream (optional, for quality evaluation)
              ├─ Latency scoring (LAAL)
              ├─ Quality scoring (COMET)
              └─ Statistical analysis
```

## Integration Points with DADAA

### 1. Voice-to-Text for DADAA Agent

LiveTranslate microphone capture → ASR → text → send to DADAA via Matrix:

```
User speaks → LiveTranslate STT → Matrix message → DADAA agent → response
```

### 2. Content Translation Pipeline

```
Korean drama/system audio → LiveTranslate capture → Korean ASR → LLM translation
→ Translated text sent to DADAA → DADAA stores/organizes → accessible via FluffyChat
```

### 3. Quality Monitoring (simulstream)

```
LiveTranslate output → simulstream WebSocket → latency/quality metrics
→ DADAA agent → periodic reports to Matrix room
```

## Tool Comparison

| Feature | LiveTranslate | simulstream |
|---------|--------------|-------------|
| Platform | Windows only | Cross-platform (Python) |
| Audio source | System WASAPI + mic | Files / mic |
| ASR engines | SenseVoice, Whisper, FunASR, Anime-Whisper | Custom (Canary, Transformers) |
| Translation | Any LLM API | Built-in models |
| UI | PyQt6 transparent overlay | Web demo / CLI |
| Evaluation | ❌ | ✅ COMET, LAAL, statistics |
| Best for | Real-time watching/translation | Research, evaluation, metrics |

## Recommended Setup

1. **LiveTranslate** → daily use (drama watching, voice AI chat)
2. **simulstream** → evaluate translation quality, optimize settings
3. **DADAA** → store translations, provide AI analysis, serve via Matrix
4. **FluffyChat** → Matrix UI for browsing translations, chatting with AI

## Notes

- LiveTranslate uses system audio capture (WASAPI loopback) — works with any video player
- Both support CUDA acceleration (3060 compatible)
- LLM translation API cost: DeepSeek (~$0.14/1M tokens) or local Ollama (free)
- DADAA already has Matrix Synapse server + Whisper STT — LiveTranslate adds system-wide capture capability
