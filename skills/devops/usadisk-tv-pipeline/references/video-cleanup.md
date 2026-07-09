# Video Cleanup — Non-TikTok-Size Detection & Deletion

Used on 225 server when Danang asks to "check videos and delete non-TikTok-size files."

## Detection Logic

TikTok = vertical 9:16 aspect ratio (width < height).
Non-TikTok = horizontal (width >= height) or square.

Common TikTok resolutions: 1080×1920, 720×1280, 576×1024, 360×640
Common non-TikTok (horizontal): 1280×720, 1920×1080, 854×480, 960×720

## One-liner Scan

```bash
find /root -type f \( -name "*.mp4" -o -name "*.webm" -o -name "*.mov" \) \
  -not -path "/root/.hermes/*" -not -path "/root/super-ai-agent/*" \
  -not -path "/root/.rustup/*" -not -path "/root/.openclaw/*" \
  -not -path "*/node_modules/*" -not -path "*/h264/*" \
  2>/dev/null | while read f; do
  wh=$(ffprobe -v error -select_streams v:0 -show_entries stream=width,height -of csv=p=0 "$f" 2>/dev/null)
  w=$(echo "$wh" | cut -d, -f1)
  h=$(echo "$wh" | cut -d, -f2)
  if [ -n "$w" ] && [ -n "$h" ]; then
    if [ "$w" -ge "$h" ] 2>/dev/null; then
      echo "HORIZONTAL|$(du -h "$f" | cut -f1)|${w}x${h}|$f"
    fi
  fi
done
```

## Deletion (horizontal only)

```bash
find /root -type f ... 2>/dev/null | while read f; do
  wh=$(ffprobe -v error -select_streams v:0 ...)
  w=$(echo "$wh" | cut -d, -f1); h=$(echo "$wh" | cut -d, -f2)
  if [ -n "$w" ] && [ -n "$h" ] && [ "$w" -ge "$h" ] 2>/dev/null; then
    rm -f "$f"
  fi
done
```

## Pitfalls

- **node_modules/ test fixtures** — very small (4-8KB), part of npm packages. Usually skip these (exclude `*/node_modules/*`).
- **h264/ re-encodes** — in `youtube_shorts/h264/`, these are duplicate re-encodes of already-deleted originals. Check separately.
- **pub-cache/ samples** — Flutter library example videos (Butterfly-209.mp4, sample_video.mp4). Safe to delete but will reappear on `flutter pub get`.
- **Project test fixtures** — under `dada-video/`, `BitTubeVid/`, `mastodon/spec/`. Part of dev codebases. Confirm before deleting.
- **usadisk_downloads/ cleanup** — Danang typically says "오늘 드라마 아니면 삭제" (keep today's files only). Filter by mtime:
  ```bash
  find /root/usadisk_downloads -name "*.mp4" -mtime +0 -delete
  ```
  Or check dates first: `ls -lh /root/usadisk_downloads/*.mp4 | awk '{print $6,$7,$8}' | sort | uniq -c`
