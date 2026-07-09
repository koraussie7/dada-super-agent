---
name: video-content-creation
description: "End-to-end video content creation pipeline — long-form video to YouTube Shorts repurposing, multi-language dubbing (STT→Translate→TTS), and platform upload integration (YouTube, Dailymotion)."
version: 1.0.0
author: Hermes Agent (auto-curated)
license: MIT
metadata:
  hermes:
    tags: [video, shorts, dubbing, youtube, dailymotion, ffmpeg, content-creation]
    related_skills: [youtube-content, youtube-publishing, usadisk-tv-pipeline]
---

# Video Content Creation

Pipelines for creating, transforming, and publishing video content.

## Reference Files

| Reference File | Content |
|---|---|
| `references/video-content-repurposing.md` | Long-form → YouTube Shorts: scene detection, clip extraction, vertical conversion, text overlay, BGM replacement, YouTube upload |
| `references/video-shorts-pipeline.md` | Shorts generation pipeline: FFmpeg filter complex, Korean text overlay patterns, Gemini AI segment selection, copyright-safe Strategy C |
| `references/video-dubbing.md` | Multi-language dubbing: Whisper STT → Translate → Edge TTS → ffmpeg audio replacement, character voice casting, timing strategies |
| `references/video-platform-upload.md` | Dailymotion upload API integration: rate limit mechanics, account rotation, upload queue, token management, pipeline recovery |
| `references/video-source-proxy.md` | Video source chain analysis, nginx proxy for hiding external sources, HLS re-streaming, mobile app source hiding |

## Pipeline Overview

```
Download → Scene Selection → Clip Extraction → Speed/Scale → Text Overlay → BGM → YouTube Upload
                                                                  ↓ (dubbing path)
                                   Whisper → Translate → Edge TTS → ffmpeg Audio Replacement
```

## Quick Method Selection

| Task | Tool | Reference |
|------|------|-----------|
| Repurpose drama→Shorts | `drama_shorts_generator.py` | `video-content-repurposing.md` |
| AI segment selection | `drama_ai_analyzer.py` (Gemini) | `video-shorts-pipeline.md` |
| Dub to another language | Whisper + edge-tts + ffmpeg | `video-dubbing.md` |
| Upload to Dailymotion | `dm_upload_v3.py` | `video-platform-upload.md` |
| Hide video source | nginx sub_filter proxy | `video-source-proxy.md` |

## Common Pitfalls
- YouTube Content ID: Use Strategy C (audio replaced, text overlay 40%+, fast cuts, speed change)
- Dailymotion rate limit: ~1-3 videos/day per free account, account-level (not IP)
- Dailymotion 403 vs 429: `upload_limit_exceeded` is a daily cap, not transient
- Whisper transcription: Use `--language ko` flag for language-specific accuracy
- Edge TTS: Vietnamese TTS is typically 1.2-1.5x longer than Korean — adjust timing
- FFmpeg `amix`: Use `duration=longest` not `duration=first` for proper audio mixing
- YouTube upload: OAuth 2.0 required (API key alone cannot upload)
- 🔴 **drama_shorts_generator.py audio mix failure** — All shorts produce silent output (`⚠️ Audio mix failed, using silent video as fallback`). See `youtube-publishing/references/drama-shorts-generation.md` → "Known Issue: Audio Mix Failure" for diagnosis, workaround, and fix path. Root causes may include corrupt/missing BGM file, TTS file issues, or FFmpeg filter syntax errors in the mixing step.
