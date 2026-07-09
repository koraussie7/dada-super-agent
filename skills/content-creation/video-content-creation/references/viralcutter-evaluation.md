# Tool Evaluation: ViralCutter vs In-House Pipeline

## ViralCutter Overview
**Repo**: https://github.com/RafaelGodoyEbert/ViralCutter
**Stars**: 320 | **Language**: Python | **License**: GPL-3.0
**Last push**: Feb 2026 | **Status**: Alpha (0.8v)

Open-source Opus Clip alternative — AI-based viral shorts creation from YouTube URLs.

## Feature Comparison

| Feature | ViralCutter (Open Source) | Our Pipeline (Esta sesión) |
|---------|-------------------------|---------------------------|
| **Clip Selection** | AI (Gemini/GPT-4/Local GGUF) | Time-based random or Gemini AI |
| **Transcription** | WhisperX (GPU needed) | Not needed (audio replaced) |
| **Captions** | Word-by-word highlight (Hormozi style) | Static drawtext Korean text |
| **9:16 Conversion** | Face tracking, split screen, active speaker | Simple center crop + pad |
| **Audio** | Original preserved + captions | Original replaced with BGM |
| **Translation** | 10+ languages via AI | N/A (Korean only) |
| **Watermark** | None | None |
| **Price** | Free (your compute) | Free (your compute) |
| **Output** | Same resolution as input | Fixed 1080×1920 |
| **Export** | Premiere Pro XML (beta) | Direct MP4 |

## When to Consider ViralCutter

- **Apple Silicon Mac** (M1/M2/M3): GPU acceleration works via CoreML
- **NVIDIA GPU**: WhisperX + CUDA makes transcription fast
- **English/Portuguese content**: Well-optimized for these languages
- **Face-talking content**: Split screen + active speaker features shine
- **You want dynamic captions**: Word-by-word highlight is better than static text

## When to Skip ViralCutter

- **Intel Mac + AMD GPU**: No CUDA. WhisperX runs CPU-only. Very slow.
- **Korean drama content**: WhisperX supports Korean but setup/tuning overhead
- **No GPU available**: Heavy dependency graph (insightface, whisperx, torch)
- **Linux server**: Windows-centric setup (.bat installers). Installation requires manual work.
- **You already have a working pipeline**: Our pipeline is simpler, faster, Linux-native

## Installation Note (if needed)

```bash
git clone https://github.com/RafaelGodoyEbert/ViralCutter
cd ViralCutter
python3 -m venv venv
source venv/bin/activate
# Skip CUDA stuff on non-NVIDIA
pip install -r requirements.txt 2>&1 | grep -v "nvidia\|cuda\|torch.*cu"
# Use Gemini instead of local LLM
echo '{"gemini_api_key": "YOUR_KEY"}' > api_config.json
# CLI mode
python3 main_improved.py --input video.mp4
# Web UI mode
uv run python3 app.py
```

## Verdict

ViralCutter is a feature-rich tool for specific use cases (face-talking content, dynamic captions, multi-language). For our Korean drama shorts pipeline (static overlay, BGM replacement, server-based), our in-house solution is more practical — simpler, faster, no GPU needed, Linux-native.

**Recommendation**: Do NOT switch to ViralCutter. Instead, cherry-pick the AI segment selection idea (Gemini API) and optionally the dynamic caption rendering if quality improvement is needed.
