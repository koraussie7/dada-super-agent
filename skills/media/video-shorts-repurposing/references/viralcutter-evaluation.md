# ViralCutter Evaluation

**Repo**: https://github.com/RafaelGodoyEbert/ViralCutter
**Stars**: 320 | **License**: GPL-3.0 | **Last push**: Feb 2026
**Description**: Open-source Opus Clip alternative — AI-based clip selection, WhisperX captions, face tracking, 9:16 crop.

## Feature Comparison

| Feature | ViralCutter | Our Pipeline |
|---------|-------------|-------------|
| Clip selection | AI (Gemini/GPT-4/Local LLM) | Audio-based (RMS peaks) |
| Captions | WhisperX word-by-word highlight | FFmpeg drawtext static |
| 9:16 crop | Face tracking + smart crop | Scale + pad (fixed center) |
| Audio | Original preserved | Replaced with BGM |
| Language | Multi (with translation) | Korean only |
| GPU required | Yes (CUDA for WhisperX) | No |
| Setup complexity | High (insightface, whisperx, CUDA) | Low (Python + ffmpeg only) |
| Linux support | Partial (Windows-centric .bat scripts) | Full |

## When ViralCutter Makes Sense

1. **You have a Windows PC with NVIDIA GPU** for WhisperX acceleration
2. **You want word-by-word dynamic captions** (Hormozi style)
3. **You need face tracking** for speaker-following crop
4. **You need multi-language translation** built-in

## When to Skip It

1. **Headless Linux server** — ViralCutter's .bat installers and MSVC build tools are Windows-only. Manual Linux install is possible but fragile.
2. **Intel Mac Pro with AMD GPU** — No CUDA → WhisperX runs CPU-only (very slow). No MLX/mps acceleration.
3. **Simple workflow** — If you just need fast cuts with text overlay, our pipeline is simpler and faster.

## Recommendation

Skip ViralCutter for this setup. Instead, add Gemini API directly (which ViralCutter also recommends internally) — lighter, faster, no GPU needed. The audio-based detection already provides good drama scene selection without any AI cost.
