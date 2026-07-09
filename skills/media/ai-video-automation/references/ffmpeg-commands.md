# FFmpeg Commands for Video Automation

Tested and working FFmpeg command patterns for AI video generation pipelines.

## Solid Color Background

Create a placeholder image (1080x1920 for Shorts):

```bash
# Single color
ffmpeg -y -f lavfi -i "color=c=blue:s=1080x1920:d=1" -frames:v 1 output.png

# With text overlay (single-line, works in os.system)
ffmpeg -y -f lavfi -i "color=c=blue:s=1080x1920:d=1" \
  -vf "drawtext=text='Hello World':fontsize=40:fontcolor=white:x=(w-text_w)/2:y=(h-text_h)/2" \
  -frames:v 1 output.png
```

**Python (single-line for os.system):**
```python
cmd = f'ffmpeg -y -f lavfi -i "color=c=blue:s=1080x1920:d=1" -frames:v 1 "{img_path}"'
os.system(cmd)
```

## Audio Duration Check

```bash
# Get audio/video duration in seconds
ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 file.mp3

# Python
import subprocess
result = subprocess.run(
    ["ffprobe", "-v", "error", "-show_entries", "format=duration",
     "-of", "default=noprint_wrappers=1:nokey=1", "file.mp3"],
    capture_output=True, text=True
)
duration = float(result.stdout.strip())
```

## Image Concatenation with Audio

Combine multiple images with audio narration:

```bash
ffmpeg -y \
  -loop 1 -i img1.png \
  -loop 1 -i img2.png \
  -loop 1 -i img3.png \
  -i narration.mp3 \
  -filter_complex \
    "[0:v]scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2,setsar=1,duration=5[img0];" \
    "[1:v]scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2,setsar=1,duration=5[img1];" \
    "[2:v]scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2,setsar=1,duration=5[img2];" \
    "[img0][img1][img2]concat=n=3:v=1:a=0[outv]" \
  -map "[outv]" \
  -map 3:a \
  -c:v libx264 -preset fast -crf 23 \
  -c:a aac -b:a 192k \
  -shortest \
  output.mp4
```

**Key parameters:**
- `duration=5` - Each image displays for 5 seconds
- `-shortest` - Output ends when shortest input ends (audio)
- `pad=1080:1920:(ow-iw)/2:(oh-ih)/2` - Center the image with padding

## Caption Overlay

Add subtitles with timing:

```bash
ffmpeg -i input.mp4 \
  -vf "drawtext=text='자막 텍스트':fontsize=48:fontcolor=white:box=1:boxcolor=black@0.7:x=(w-text_w)/2:y=h*0.8:enable='between(t,0,5)'" \
  -c:a copy \
  output_with_captions.mp4
```

**Multiple captions:**
```bash
filter = "drawtext=text='First':enable='between(t,0,3)',drawtext=text='Second':enable='between(t,3,6)'"
```

**Korean font:**
```bash
fontfile=/usr/share/fonts/truetype/korean/NotoSansCJK-Regular.ttc
```

## Video Properties Check

```bash
# Basic info
ffprobe -v error -show_entries stream=codec_name,codec_type,width,height -of default=noprint_wrappers=1 output.mp4

# Duration only
ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 output.mp4

# Full JSON
ffprobe -v error -print_format json -show_format -show_streams output.mp4
```

## Crossfade Transition

Smooth transition between images:

```bash
ffmpeg -y \
  -loop 1 -i img1.png -t 5 \
  -loop 1 -i img2.png -t 5 \
  -filter_complex \
    "[0:v][1:v]xfade=transition=fade:duration=1:offset=4[outv]" \
  -map "[outv]" \
  output.mp4
```

## Common Issues

### Shell Escaping in Python

**Fails:**
```python
os.system(f"""
    ffmpeg -vf "drawtext=text='{text}':fontsize=40" output.mp4
""")
```

**Works:**
```python
# Single-line
cmd = f"ffmpeg -vf \"drawtext=text='{text}':fontsize=40\" output.mp4"
os.system(cmd)

# Or subprocess
subprocess.run(["ffmpeg", "-vf", f"drawtext=text='{text}':fontsize=40", "output.mp4"])
```

### Audio Codec

Always specify AAC for MP4:
```bash
-c:a aac -b:a 192k
```

### Video Codec

H.264 for maximum compatibility:
```bash
-c:v libx264 -preset fast -crf 23
```
- CRF 18-28 (lower = better quality, 23 is default)
- preset: ultrafast, fast, medium, slow (faster = larger file)
