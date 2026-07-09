# Video Codec Compatibility

Browsers (Chrome, Firefox, Safari) support H.264 natively in `<video>` tags but have limited/experimental support for AV1. YouTube Shorts often download as AV1. If videos don't play in the browser, check the codec.

## Quick Codec Check

```bash
cd /root/youtube_shorts

# Check codec of all MP4s
for f in *.mp4; do
  codec=$(ffprobe -v error -select_streams v:0 -show_entries stream=codec_name -of default=noprint_wrappers=1:nokey=1 "$f" 2>/dev/null)
  echo "$codec: $f"
done | sort | uniq -c

# Count AV1 files specifically
for f in *.mp4; do
  codec=$(ffprobe -v error -select_streams v:0 -show_entries stream=codec_name -of default=noprint_wrappers=1:nokey=1 "$f" 2>/dev/null)
  [ "$codec" = "av1" ] && echo "$f"
done | wc -l
```

## Bulk Conversion: AV1 → H.264

Use parallel ffmpeg to convert all AV1 files. 4 parallel workers balances CPU vs speed on a 4-core server.

```bash
cd /root/youtube_shorts

# Step 1: Find all AV1 files
for f in *.mp4; do
  codec=$(ffprobe -v error -select_streams v:0 -show_entries stream=codec_name -of default=noprint_wrappers=1:nokey=1 "$f" 2>/dev/null)
  [ "$codec" = "av1" ] && echo "$f"
done > /tmp/av1_files.txt

echo "AV1 files to convert: $(wc -l < /tmp/av1_files.txt)"

# Step 2: Convert 4 at a time
cat /tmp/av1_files.txt | xargs -P 4 -I {} sh -c '
  f="{}"
  tmp="/root/youtube_shorts/tmp_${f}"
  ffmpeg -y -i "/root/youtube_shorts/$f" \
    -c:v libx264 -preset fast -crf 23 \
    -c:a aac -b:a 128k \
    -movflags +faststart \
    "$tmp" 2>/dev/null && mv "$tmp" "/root/youtube_shorts/$f"
  echo "Done: $f"
'

# Step 3: Verify no AV1 remain
for f in *.mp4; do
  codec=$(ffprobe -v error -select_streams v:0 -show_entries stream=codec_name -of default=noprint_wrappers=1:nokey=1 "$f" 2>/dev/null)
  [ "$codec" = "av1" ] && echo "STILL AV1: $f"
done
```

## Single File Conversion

```bash
ffmpeg -y -i input.mp4 \
  -c:v libx264 -preset fast -crf 23 \
  -c:a aac -b:a 128k \
  -movflags +faststart \
  output.mp4
```

## Pitfalls

- **AV1 is common in YouTube Shorts downloads** — yt-dlp's default format selection often picks AV1 because it's smaller. Force H.264 at download time with `-f "bestvideo[codec=h264][height<=720]+bestaudio/best[height<=720]"`.
- **AV1 playback fails silently** — The `<video>` element just shows black/no frame, no error message.
- **`-movflags +faststart`** is critical for web streaming — it moves the moov atom to the start of the file, enabling progressive download and seeking.
- **Conversion is CPU-intensive** — 130 files takes ~10-15 minutes with 4 parallel workers on a 4-core server.
- **Space requirement** — ffmpeg needs ~2x disk during conversion (original + temp file). Ensure enough free space before starting. For 130×20MB files, that's ~5GB free.
