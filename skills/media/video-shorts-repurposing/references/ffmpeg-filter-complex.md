# FFmpeg Filter Chain Reference for Shorts Generation

## Complete Two-Step Command

### Step 1: Generate video with text overlays (no audio)

```bash
ffmpeg -y \
  -i clip_0.mp4 -i clip_1.mp4 -i clip_2.mp4 -i clip_3.mp4 -i clip_4.mp4 \
  -filter_complex "
    [0:v]setpts=PTS/1.3,scale=1080:1920:force_original_aspect_ratio=decrease,
         pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=black[v0];
    [1:v]setpts=PTS/1.3,scale=1080:1920:force_original_aspect_ratio=decrease,
         pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=black[v1];
    [2:v]setpts=PTS/1.3,scale=1080:1920:force_original_aspect_ratio=decrease,
         pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=black[v2];
    [3:v]setpts=PTS/1.3,scale=1080:1920:force_original_aspect_ratio=decrease,
         pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=black[v3];
    [4:v]setpts=PTS/1.3,scale=1080:1920:force_original_aspect_ratio=decrease,
         pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=black[v4];
    [v0][v1][v2][v3][v4]concat=n=5:v=1:a=0[base];
    [base]drawtext=text='「헬로루키」핵폭소':fontfile=/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc:
      fontsize=30:fontcolor=white:x=(w-text_w)/2:y=h*0.03:
      box=1:boxcolor=black@0.6:boxborderw=8:
      enable='between(t,0,7.7)',
    drawtext=text='반전':fontfile=/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc:
      fontsize=52:fontcolor=yellow:x=(w-text_w)/2:y=(h-text_h)/2-40:
      box=1:boxcolor=black@0.55:boxborderw=12:
      enable='between(t,0.0,1.5)',
    drawtext=text='🔥 도파민':fontfile=/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc:
      fontsize=26:fontcolor=white:x=(w-text_w)/2:y=h*0.82:
      box=1:boxcolor=black@0.5:boxborderw=6:
      enable='between(t,0.0,3.1)',
    drawtext=text='대박':fontfile=/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc:
      fontsize=52:fontcolor=yellow:x=(w-text_w)/2:y=(h-text_h)/2-40:
      box=1:boxcolor=black@0.55:boxborderw=12:
      enable='between(t,1.5,3.1)',
    drawtext=text='👀 소름돋아':fontfile=/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc:
      fontsize=26:fontcolor=white:x=(w-text_w)/2:y=h*0.82:
      box=1:boxcolor=black@0.5:boxborderw=6:
      enable='between(t,3.1,4.6)',
    drawtext=text='진짜?!':fontfile=/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc:
      fontsize=52:fontcolor=yellow:x=(w-text_w)/2:y=(h-text_h)/2-40:
      box=1:boxcolor=black@0.55:boxborderw=12:
      enable='between(t,3.1,4.6)'
  [outv]" \
  -map "[outv]" -c:v libx264 -preset fast -crf 22 -pix_fmt yuv420p \
  -t 7.7 temp_video.mp4
```

### Step 2: Add BGM audio

```bash
ffmpeg -y \
  -i temp_video.mp4 \
  -i /root/shorts_bgm.mp3 \
  -filter_complex "
    [1:a]aloop=loop=-1:size=441000,atrim=duration=7.7,volume=0.35[a]
  " \
  -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 128k -shortest \
  final_short.mp4
```

## Drawtext Parameters Reference

| Parameter | Value | Effect |
|-----------|-------|--------|
| `fontfile` | Path to .ttc/.ttf | CJK font with Korean glyphs |
| `fontsize` | px | Title=30, Center=52, Bottom=26 |
| `fontcolor` | `white`/`yellow` | Yellow for emphasis text |
| `box=1` | on | Semi-transparent black background for legibility |
| `boxcolor` | `black@0.5` to `black@0.6` | Opacity: title 60%, center 55%, bottom 50% |
| `boxborderw` | px | Padding around text: title 8, center 12, bottom 6 |
| `enable` | `'between(t,start,end)'` | Time-based visibility |

## Clip Extraction

Extract a clip without re-encoding if source is already H.264:

```bash
# Fast: re-encodes (use for clip extraction to ensure keyframe alignment)
ffmpeg -y -ss 184.4 -i input.mp4 -t 2.0 \
  -c:v libx264 -preset fast -crf 22 -an clip.mp4

# Faster: stream copy (requires accurate keyframe alignment)
ffmpeg -y -ss 184.4 -i input.mp4 -t 2.0 \
  -c copy -an clip.mp4
```

- `-ss` before `-i` = fast seek (keyframe-based, less accurate position)
- `-ss` after `-i` = accurate seek (decodes from nearest keyframe, slower)
- For clip extraction, `-ss` before `-i` is preferred (fast, and the 0.2-0.5s position error doesn't matter for shorts)

## Scene Change Detection (Alternative - FFmpeg-based)

Only use for < 5 min videos. For longer videos, use time-based sampling:

```bash
ffmpeg -i input.mp4 -vf "select='gt(scene,0.3)',showinfo" \
  -vsync 0 -an -f null - 2>&1 | grep "pts_time"
```

- `0.3` = threshold (lower = more sensitive, detects minor changes)
- Outputs: `pts_time:12.5 lavfi.scene=0.45`
- Slow: decodes the entire video
