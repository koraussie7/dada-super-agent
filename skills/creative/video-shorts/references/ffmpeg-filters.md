# ffmpeg Filter Chains for Vertical Shorts

## Common filter chains

### Horizontal 16:9 → Vertical 9:16 with dark padding

```
scale=1080:1920:force_original_aspect_ratio=1,pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=#0a0a1a,setsar=1
```

This scales the input to fit within 1080×1920 preserving aspect ratio, then pads the remaining space with dark background. Works for any source aspect ratio.

### Speed up

For filtering:
```
setpts=0.5*PTS   # 2× speed (inverse of atempo)
setpts=(1/2.5)*PTS  # 2.5× speed
```

For audio:
```
atempo=2.0        # 2× speed (max 2.0)
atempo=2.0,atempo=1.5  # 3× speed (chain two)
```

### Crop (if source is close to 9:16 already)

```
crop=ih*9/16:ih    # Crop to 9:16 from center
```

### Add text overlay

```
drawtext=text='Hello':fontsize=48:fontcolor=white:x=(w-text_w)/2:y=h-th-100
```

## Common speed combos

| Target Speed | setpts | atempo |
|:------------:|:------:|:------:|
| 1.5× | 0.666*PTS | 1.5 |
| 2× | 0.5*PTS | 2.0 |
| 2.5× | 0.4*PTS | 2.0,1.25 |
| 3× | 0.333*PTS | 2.0,1.5 |
| 4× | 0.25*PTS | 2.0,2.0 |

## Multi-step concat

When segments have different filter chains (speed, text), process each independently, then concat with `-c copy` if codecs match, or re-encode with `-c:v libx264` if they don't.

## Example: Missav video → Short

Source: missav.ws video, 51s, horizontal → 26s 2× speed vertical short.

```bash
# Get source info
ffprobe -v error -show_entries stream=width,height,duration:format=duration -of json source.mp4

# Segment 1 (0-10s → 0-5s at 2×) 
ffmpeg -i source.mp4 -ss 0 -to 10 \
  -vf "scale=1080:1920:force_original_aspect_ratio=1,pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=#0a0a1a,setsar=1,setpts=0.5*PTS" \
  -af "atempo=2.0" -c:v libx264 -preset fast -crf 23 -c:a aac -b:a 128k -pix_fmt yuv420p /tmp/seg_0.mp4

# Segment 2 (20-40s → 10s at 2×)
ffmpeg -i source.mp4 -ss 20 -to 40 \
  -vf "scale=1080:1920:force_original_aspect_ratio=1,pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=#0a0a1a,setsar=1,setpts=0.5*PTS" \
  -af "atempo=2.0" -c:v libx264 -preset fast -crf 23 -c:a aac -b:a 128k -pix_fmt yuv420p /tmp/seg_1.mp4

# Concat
echo "file /tmp/seg_0.mp4" > /tmp/concat.txt
echo "file /tmp/seg_1.mp4" >> /tmp/concat.txt
ffmpeg -f concat -safe 0 -i /tmp/concat.txt -c copy final_short.mp4
```
