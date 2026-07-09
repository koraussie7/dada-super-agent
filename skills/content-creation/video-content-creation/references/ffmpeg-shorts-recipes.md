# FFmpeg Shorts Recipes

Filter complex patterns for creating vertical 9:16 shorts from horizontal video.

## 1. Single Clip → Vertical + Text

```bash
ffmpeg -y -i input.mp4 \
  -vf "scale=1080:1920:force_original_aspect_ratio=decrease,
       pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=black,
       drawtext=text='Title':fontsize=30:fontcolor=white:x=(w-text_w)/2:y=h*0.03:
               box=1:boxcolor=black@0.6:boxborderw=8:enable='between(t,0,10)'" \
  -c:v libx264 -preset fast -crf 22 -pix_fmt yuv420p output.mp4
```

## 2. Multi-Clip Concat (5 clips → vertical short)

```bash
ffmpeg -y -i clip0.mp4 -i clip1.mp4 -i clip2.mp4 -i clip3.mp4 -i clip4.mp4 \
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
    [v0][v1][v2][v3][v4]concat=n=5:v=1:a=0[vid]" \
  -map "[vid]" -c:v libx264 -preset fast -crf 22 -pix_fmt yuv420p output.mp4
```

## 3. Multi-Clip + Text Overlays

```bash
ffmpeg -y -i clip0.mp4 -i clip1.mp4 -i clip2.mp4 ... \
  -filter_complex "
    [0:v]setpts=PTS/1.3,scale=1080:1920:force_original_aspect_ratio=decrease,
         pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=black[v0];
    ...
    [v0][v1]...[v4]concat=n=5:v=1:a=0[base];
    [base]drawtext=text='드라마제목':fontfile=/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc:
            fontsize=30:fontcolor=white:x=(w-text_w)/2:y=h*0.03:box=1:boxcolor=black@0.6:
            boxborderw=8:enable='between(t,0,8)',
          drawtext=text='대박':fontfile=/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc:
            fontsize=52:fontcolor=yellow:x=(w-text_w)/2:y=(h-text_h)/2-40:box=1:
            boxcolor=black@0.55:boxborderw=12:enable='between(t,0,1.5)',
          drawtext=text='🔥 완전 대박':fontfile=/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc:
            fontsize=26:fontcolor=white:x=(w-text_w)/2:y=h*0.82:box=1:boxcolor=black@0.5:
            boxborderw=6:enable='between(t,0,2.5)'
  [outv]" \
  -map "[outv]" -c:v libx264 -preset fast -crf 22 output.mp4
```

## 4. Add BGM (second pass)

```bash
ffmpeg -y -i video_no_audio.mp4 -i bgm.mp3 \
  -filter_complex "[1:a]aloop=loop=-1:size=44100*15,atrim=duration=7.7,volume=0.35[a]" \
  -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 128k -shortest final.mp4
```

## 5. Scene Extraction (clip from timestamp)

```bash
ffmpeg -y -ss 184.4 -i input.mp4 -t 2.0 \
  -c:v libx264 -preset fast -crf 22 -an clip_0.mp4
```

## 6. HLS → MP4 (for testing)

```bash
ffmpeg -y -i playlist.m3u8 -c copy -t 30 test_clip.mp4
```

## 7. Vertical 9:16 with smart crop (face tracking not needed)

```bash
# Center crop with black padding (simplest)
scale=1080:1920:force_original_aspect_ratio=decrease,
pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=black
```

## 8. Fallback BGM generation (no download needed)

```bash
ffmpeg -y -f lavfi -i "anoisesrc=d=60:a=0.15:color=pink" \
  -f lavfi -i "sine=frequency=220:duration=60" \
  -filter_complex "[0:a][1:a]amix=inputs=2:duration=first:weights=0.7 0.3[a]" \
  -map "[a]" -c:a libmp3lame -b:a 64k fallback_bgm.mp3
```

## Key Parameters

| Parameter | Value | Effect |
|-----------|-------|--------|
| Speed | 1.3x (PTS/1.3) | 5 clips × 2.0s → ~7.7s final |
| Bitrate | CRF 22 | Good quality, ~2MB per 8s short |
| Res | 1080×1920 | YouTube Shorts native |
| Padding | Black | Clean vertical conversion |
| BGM volume | 0.35 | Background, not overpowering |

## drawtext Escaping Rules

| Character | Escape | Example |
|-----------|--------|---------|
| `:` | `\:` | `text='반전\:주의'` |
| `'` (inside single-quoted text) | `'\''` | Use double-quote for outer, single inside |
| `[` | `\[` | Inside FFmpeg, but outside filter labels |
| `]` | `\]` | Same as above |

**Best practice**: Use single quotes for text content and only escape `:`. Avoid `[` and `]` in subtitle text.

Korean font paths tested:
- `/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc` ✅
- `/usr/share/fonts/truetype/nanum/NanumGothic.ttf` (if installed)
