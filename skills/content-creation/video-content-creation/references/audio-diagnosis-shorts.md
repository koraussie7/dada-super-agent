# Audio Diagnosis for AI-Generated Shorts

## When the user says "sound not working" / "원래 사운드 안 나와"

AI-generated shorts (from `drama_shorts_generator.py` or similar pipelines) may have **NO audio track at all** — they were created as silent videos with text overlays and optionally an external TTS narration added separately.

### Diagnosis: Check for audio stream with ffprobe

```bash
# Full stream info — shows ALL media streams
ffprobe -v error -show_streams /path/to/video.mp4

# Quick audio-only check
ffprobe -v error -select_streams a:0 -show_entries stream=codec_name -of default=noprint_wrappers=1:nokey=1 /path/to/video.mp4
```

**Expected audio output:** `aac`, `mp3`, `opus`, etc.
**No audio output (empty):** Video has NO audio track at all.

### If no audio track exists (common)

The "original sound" concept doesn't apply — there was never an audio stream. Options:

1. **Add background music:** `ffmpeg -i video.mp4 -i music.mp3 -c:v copy -c:a aac -shortest output.mp4`
2. **Generate TTS narration:** Use edge-tts to create speech, then `ffmpeg amix`
3. **Accept as-is:** Inform user the video was created silently

### If audio exists but is silent/too quiet

Use `ffmpeg volume` filter:

```bash
ffmpeg -i input.mp4 -map 0:v -map 0:a -filter:a "volume=2.0" -c:v copy -c:a aac -b:a 192k output.mp4
```

- Volume values: `1.0` (original), `2.0` (2x louder), `0.5` (half)
- `-map 0:v -map 0:a` ensures only video and audio streams are kept
- `-c:v copy` avoids re-encoding video (fast)

### Pipeline detection workflow

```python
import subprocess, json

def has_audio_stream(filepath):
    result = subprocess.run([
        "ffprobe", "-v", "error", "-show_streams",
        "-of", "json", filepath
    ], capture_output=True, text=True)
    streams = json.loads(result.stdout).get("streams", [])
    return any(s["codec_type"] == "audio" for s in streams)

def get_audio_volume(filepath):
    """Estimate perceived volume using ebur128 or similar."""
    result = subprocess.run([
        "ffmpeg", "-i", filepath, "-af", "volumedetect",
        "-f", "null", "/dev/null"
    ], capture_output=True, text=True)
    # Parse mean_volume from stderr
    for line in result.stderr.split("\n"):
        if "mean_volume" in line:
            return float(line.split(":")[-1].strip().replace(" dB", ""))
    return None
```

## Common Pitfalls

- **`map 0:a?` does NOT create a silent track** — it maps *existing* audio or skips if none exists
- **Volume boost ≠ original sound** — boosting noise floor amplifies artifacts too
- **User expectation mismatch** — "원래 사운드" may refer to the video source's original audio that was stripped during processing
