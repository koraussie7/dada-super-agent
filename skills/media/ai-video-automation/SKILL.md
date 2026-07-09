---
name: ai-video-automation
description: "AI-powered video generation pipelines — Shorts, reels, automated content creation with TTS, image generation, and FFmpeg editing."
platforms: [linux, macos, windows]
---

# AI Video Automation

Build end-to-end video generation pipelines using AI for scenario writing, TTS for narration, and FFmpeg for editing. Ideal for YouTube Shorts, Instagram Reels, TikTok, and automated content creation.

## When to Use

- User wants to automate video content creation
- Batch generation of Shorts/reels from topics or scripts
- AI narration + AI images + auto-editing workflows
- Scheduled/automated video publishing pipelines

## Architecture

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│  Topic/     │  →  │  AI         │  →  │  TTS        │
│  Prompt     │     │  Scenario   │     │  Voice      │
└─────────────┘     └─────────────┘     └─────────────┘
                           ↓
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│  Final      │  ←  │  FFmpeg     │  ←  │  AI         │
│  Video      │     │  Edit       │     │  Images     │
└─────────────┘     └─────────────┘     └─────────────┘
```

## Core Components

### 1. Scenario Generator (AI)

Use LLM API to generate structured scripts:

```python
prompt = f"""
You are a YouTube Shorts script writer.

Topic: "{topic}"
Target length: {duration} seconds (~{duration * 2.5} Korean characters)

Respond in JSON ONLY:
{{
    "title": "video title",
    "hook": "opening 3-second hook",
    "script": "full narration text",
    "scenes": [{{"time": "0-5s", "description": "scene desc"}}],
    "captions": [{{"start": 0, "end": 3, "text": "subtitle"}}],
    "hashtags": ["#tag1", "#tag2"]
}}
"""
```

**Key considerations:**
- Korean: ~2.5 characters per second for natural speech
- Hook必须在 first 3 seconds
- Output must be JSON-only for parsing
- **Free models:** Use `deepseek-v4-flash-free`, keep prompts short, no `max_tokens`, no system messages (see `references/simplified-prompts.md`)

### Local Template Fallback (when API is unavailable)

When API calls fail (401, timeout, quota exceeded), use a local template-based fallback that generates structured content without API dependency:

```python
def _generate_local_fallback(self, topic: str) -> dict:
    """Generate script, scenes, and captions from templates."""
    scenes = [
        {"time": "0-5 초", "description": f"{topic} 소개"},
        {"time": "5-20 초", "description": f"{topic} 상세 설명"},
        {"time": "20-30 초", "description": f"{topic} 마무리 및 CTA"},
    ]
    
    captions = [
        {"start": 0, "end": 3, "text": f"📌 {topic}"},
        {"start": 3, "end": 7, "text": "오늘은 이 주제에 대해 알아볼게요"},
        {"start": 7, "end": 12, "text": "핵심 포인트를 잘 기억하세요"},
        {"start": 18, "end": 23, "text": "지금 바로 시작해보세요"},
        {"start": 23, "end": 27, "text": "더 많은 정보는 구독과 좋아요!"},
        {"start": 27, "end": 30, "text": "🚀"},
    ]
    
    script = f"""안녕하세요! 오늘은 {topic}에 대해 알려드릴게요.
요즘 많은 분들이 이 주제에 관심을 가지고 계십니다.
첫째, 꾸준함이 가장 중요합니다.
둘째, 올바른 도구를 사용하세요.
셋째, 작은 것부터 시작하세요.
이 세 가지만 기억하면 여러분도 할 수 있습니다.
감사합니다!"""
    
    return {
        "success": True,
        "title": f"{topic} 완벽 가이드",
        "script": script,
        "scenes": scenes,
        "captions": captions,
        "hashtags": ["#" + w.replace(" ","_") for w in keywords[:3]] + ["#쇼츠"]
    }
```

The caption timestamps should align with the TTS-generated audio duration. Use a `for` loop in the pipeline to adjust caption timing when actual audio duration differs from the template's assumptions.

### 2. TTS Generator (edge-tts)

Microsoft Edge TTS via `edge-tts` package:

```python
import edge_tts
import asyncio

voice = "ko-KR-InJoonNeural"  # Korean neutral
# Alternatives: ko-KR-SunHiNeural (female), ko-KR-BongJinNeural (male)

communicate = edge_tts.Communicate(text=text, voice=voice)
asyncio.run(communicate.save("output.mp3"))
```

**Installation:**
```bash
pip3 install edge-tts --break-system-packages
```

**Voice options:**
- `ko-KR-InJoonNeural` - Neutral (default)
- `ko-KR-SunHiNeural` - Female
- `ko-KR-BongJinNeural` - Male
- `ko-KR-YuJinNeural` - Female
- `ko-KR-GookMinNeural` - Male

### 3. Image Generation

Options for scene images:

**A. AI Image APIs** (DALL-E 3, Midjourney, etc.)
```python
# Use image generation API with scene prompts
prompts = ["Professional thumbnail for {topic}", ...]
```

**B. FFmpeg Placeholder** (fallback with color palette + text):
```python
# Color palette for scene variety
bg_colors = ["blue", "purple", "green", "orange", "red"]

# Single-line FFmpeg to avoid shell parsing errors
color = bg_colors[i % len(bg_colors)]
short_text = topic[:30]
cmd = (
    f'ffmpeg -y -f lavfi -i "color=c={color}:s=1080x1920:d=1" '
    f'-vf "drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:'
    f"text='{short_text}':fontsize=60:fontcolor=white:"
    f'x=(w-text_w)/2:y=(h-text_h)/2" '
    f'-frames:v 1 "{img_path}" 2>/dev/null'
)
os.system(cmd)  # ✅ single-line only — no multi-line f-strings!
```

**⚠️ Critical: Never use multi-line `os.system()` with FFmpeg:**
```python
# BROKEN — shell parses each line as a separate command
os.system(f"""
    ffmpeg -y -f lavfi -i color=c=blue:s=1080x1920:d=5 
    -vf "drawtext=text='{text}':fontsize=40"
    -frames:v 1 output.png
""")
# Results in: "-vf: not found"
```
Always use single-line strings or `subprocess.run()` with list args for FFmpeg commands.

**C. Stock/Template Images**
- Pre-rendered backgrounds
- Brand templates

### 4. Video Editor (FFmpeg)

**Shorts format:** 1080x1920 (9:16 vertical)

**Basic concat with audio:**
```python
cmd = [
    "ffmpeg", "-y",
    "-loop", "1", "-i", "image1.png",
    "-loop", "1", "-i", "image2.png",
    "-i", "narration.mp3",
    "-filter_complex",
    "[0:v]scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2[img0];"
    "[1:v]scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2[img1];"
    "[img0][img1]concat=n=2:v=1:a=0[outv]",
    "-map", "[outv]", "-map", "2:a",
    "-c:v", "libx264", "-preset", "fast", "-crf", "23",
    "-c:a", "aac", "-b:a", "192k",
    "-shortest", "output.mp4"
]
```

**Reliable fallback: Concat via TS intermediate files:**
When the complex filter approach fails (common with many images), use intermediate TS files + concat demuxer:

```python
temp_dir = tempfile.mkdtemp()
concat_file = temp_dir / "concat_list.txt"

with open(concat_file, "w") as f:
    for i, img in enumerate(image_files):
        temp_video = temp_dir / f"part_{i}.ts"
        # Convert each image to a short TS video
        subprocess.run([
            "ffmpeg", "-y",
            "-loop", "1", "-i", str(img),
            "-c:v", "libx264", "-preset", "fast", "-crf", "23",
            "-t", str(img_duration),
            "-pix_fmt", "yuv420p",
            "-vf", f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
                   f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2",
            str(temp_video)
        ], capture_output=True, timeout=30)
        if temp_video.exists():
            f.write(f"file '{temp_video}'\n")

# Merge TS files + add audio
combined = temp_dir / "combined.mp4"
subprocess.run([
    "ffmpeg", "-y",
    "-f", "concat", "-safe", "0", "-i", str(concat_file),
    "-i", audio_path,
    "-c:v", "copy",
    "-c:a", "aac", "-b:a", "192k",
    "-shortest", str(combined)
])

shutil.copy(str(combined), output_path)
shutil.rmtree(str(temp_dir), ignore_errors=True)
```
The TS approach is slower but more reliable than complex filter chains.

**Add captions:**
```python
# drawtext filter with timestamps
filter = "drawtext=text='Subtitle':fontsize=48:fontcolor=white:" \
         "box=1:boxcolor=black@0.7:x=(w-text_w)/2:y=h*0.8:" \
         "enable='between(t,start,end)'"
```

## Project Structure

```
shorts-automation/
├── main.py                 # Entry point
├── scripts/
│   ├── pipeline.py         # Orchestrator
│   ├── scenario_generator.py
│   ├── tts_generator.py
│   └── video_editor.py
├── outputs/                # Generated files
├── assets/                 # Templates, fonts
└── README.md
```

### 2. API Key Management

**Critical:** Handle API key rotation and fallbacks. Opencode API keys are 67 characters. A key that's only 13 chars is likely a copy/paste error or wrong format.

**Free Models vs Paid Models:**

Opencode offers free models that work without credit balance:

| Model | Cost | Notes |
|-------|------|-------|
| `deepseek-v4-flash-free` | Free | ✅ Best for scenario generation (fast, reliable) |
| `big-pickle` | Free | Very slow, but works |
| `deepseek-v4-flash` | Paid | Faster variant |
| `gpt-5-nano` | Paid | Requires credits |

**Test key validity + model availability:**
```bash
# List available models (free and paid)
curl -s https://opencode.ai/zen/v1/models \
  -H "Authorization: Bearer *** | python3 -m json.tool | grep '"id"'

# Test a specific free model
curl -s -X POST https://opencode.ai/zen/v1/chat/completions \
  -H "Authorization: Bearer *** \
  -H "Content-Type: application/json" \
  -d '{"model":"deepseek-v4-flash-free","messages":[{"role":"user","content":"Hi"}]}'
```

**Gateway config for free models:**
```yaml
model:
  api_key_env: OPENCODE_API_KEY
  api_mode: chat_completions
  base_url: https://opencode.ai/zen/v1
  default: deepseek-v4-flash-free   # ← FREE model
  provider: opencode-go
```

**⚠️ Free model quirks:**
- Remove `max_tokens` — setting it to 1000+ causes empty responses with `finish_reason=length`
- Avoid system messages — put everything in the user message
- Keep prompts short and direct; free models have limited context windows
- Set read timeout to 60-120s (free models can be slow)

```python
# ✅ Working configuration for free models
payload = {
    "model": "deepseek-v4-flash-free",
    "messages": [
        {"role": "user", "content": prompt}  # No system message
    ],
    "temperature": 0.7  # No max_tokens!
}

# Long timeout for slow free models
response = requests.post(url, headers=headers, json=payload, timeout=(15, 120))
```

📎 **Reference:** `references/simplified-prompts.md` — detailed prompt patterns, troubleshooting empty responses, and model comparison.

**Multi-key loading with validation:****
```python
# Load from multiple sources with fallback
api_key = (
    os.getenv("OPENCODE_API_KEY_3") or
    os.getenv("OPENCODE_API_KEY_2") or
    os.getenv("OPENCODE_API_KEY")
)

# Validate key length (Opencode keys are 67 chars)
if api_key and len(api_key) != 67:
    print(f"⚠️ API key has unusual length ({len(api_key)} chars) — may be invalid")

if not api_key:
    print("⚠️ No API key found — using fallback mode")
```

**Testing a key directly:**
```bash
curl -s -X POST https://opencode.ai/zen/v1/chat/completions \
  -H "Authorization: Bearer $YOUR_KEY" \
  -H "Content-Type: application/json" \
  -d '{"model":"gpt-5-nano","messages":[{"role":"user","content":"Hi"}]}' \
  -w "\nHTTP: %{http_code}\n"
```
- `HTTP 401 + CredisError` = valid key, insufficient balance
- `HTTP 401 + AuthError` = invalid key
- `HTTP 200` = working key

**Reading from .env file directly** (when env vars aren't sourced in the script):
```python
# Fallback: read from .env file
if not api_key:
    env_path = os.path.expanduser("~/.hermes/.env")
    with open(env_path) as f:
        for line in f:
            if line.startswith("OPENCODE_API_KEY=") and not line.startswith("#"):
                api_key = line.split("=", 1)[1].strip()
                break
```

**Reading from .env file directly** (when env vars aren't sourced in the script):

Scripts running under terminal() don't inherit the gateway's shell environment. Always read directly from ~/.hermes/.env as fallback:

```python
def _load_api_key():
    \"\"\"Load API key from env var, fall back to reading .env file.\"\"\"
    api_key = os.getenv("OPENCODE_API_KEY")
    if not api_key:
        env_path = os.path.expanduser("~/.hermes/.env")
        with open(env_path) as f:
            for line in f:
                if line.startswith("OPENCODE_API_KEY=") and not line.startswith("#"):
                    api_key = line.split("=", 1)[1].strip().strip('"').strip("'")
                    break
    return api_key
```

**Or source .bashrc before running:**
```bash
source ~/.bashrc && python3 script.py
```

**.env file:**
```bash
OPENCODE_API_KEY=sk-...        # Primary (may have insufficient balance)
OPENCODE_API_KEY_2=sk-...      # Backup
OPENCODE_API_KEY_3=sk-...      # Tertiary
```

**Gateway vs Script:** Scripts need `source ~/.bashrc` or direct `.env` reading since they don't inherit gateway's environment.

## Common Pitfalls

### 1. FFmpeg Command Escaping

**Problem:** Multi-line `os.system()` commands fail with shell parsing errors (`-vf: not found`, etc.)

**Solutions:**

**Option A:** Single-line `os.system()` (works for simple cases):
```python
# ✅ Single-line command
cmd = f'ffmpeg -y -f lavfi -i "color=c=blue:s=1080x1920:d=5" -frames:v 1 output.png'
os.system(cmd)
```

**Option B:** `subprocess.run()` with list (recommended for complex filters):
```python
# ✅ Proper list arguments
subprocess.run(["ffmpeg", "-i", "input.mp4", "-vf", "drawtext=...", "output.mp4"])
```

**❌ Don't:** Multi-line f-strings in `os.system()`:
```python
# This fails: shell can't parse newlines in filters
os.system(f"""
    ffmpeg -y -f lavfi -i color=c=blue:s=1080x1920:d=5 
    -vf "drawtext=text='{text}':fontsize=40"
    -frames:v 1 output.png
""")
```

### 2. Image Duration Calculation

When concatenating N images to match audio duration:
```python
img_duration = audio_duration / num_images
# Each image gets equal time, or calculate per-scene
```

### 3. API 401 Errors

Always have fallback logic. Two types of 401:
- **CreditsError:** Key is valid but balance is empty. Switch keys.
- **AuthError:** Key format is invalid. Check key length (Opencode = 67 chars).

```python
try:
    response = requests.post(api_url, headers=headers, json=payload)
    response.raise_for_status()
except requests.exceptions.RequestException:
    # Local template fallback (structured scenes/captions)
    return _generate_local_fallback(topic)
```

### 4. Gateway Restart After Key Change

When changing API keys in config.yaml, the gateway must be restarted:

```bash
# 1. Kill old gateway
kill -9 3124169

# 2. Start new gateway with background tracking
cd /root && /root/.hermes/hermes-agent/venv/bin/python -m hermes_cli.main gateway run
# → Use terminal(background=true, notify_on_complete=true)

# 3. Verify
ps aux | grep hermes_cli.main gateway
ss -tlnp | grep 8643
```

**Do NOT** use `nohup` + `&` in foreground terminal — Hermes blocks shell-level background wrappers. Always use the `background=true` parameter.

### 5. Korean Text Rendering

FFmpeg needs proper font path for Korean:
```python
fontfile="/usr/share/fonts/truetype/korean/NotoSansCJK-Regular.ttc"
```

## Cron Automation

Schedule daily video generation:

```bash
# crontab -e
0 9 * * * cd ~/shorts-automation && \
  export OPENCODE_API_KEY_3=*** && \
  python3 main.py --topic "오늘의 IT 뉴스" >> /var/log/shorts.log 2>&1
```

## Testing Checklist

- [ ] API key loaded correctly (check with test call)
- [ ] TTS generates audio (verify duration > 0)
- [ ] Images exist before video edit
- [ ] FFmpeg output plays (test with `ffprobe`)
- [ ] Video format is 1080x1920 (Shorts spec)
- [ ] Audio sync matches video length

## Related Skills

- `youtube-content` - Extract transcripts from existing videos
- `comfyui` - AI image/video generation
- `ascii-video` - Convert video to ASCII art

## References

- `references/ffmpeg-commands.md` - Tested FFmpeg command patterns
- `templates/pipeline.py` - Complete pipeline template (copy & modify)
