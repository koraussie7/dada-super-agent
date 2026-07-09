# YouTube → S3 Download Pipeline

Download YouTube videos via yt-dlp and upload to MinIO S3 with retry-on-failure.

## Quick Download

```bash
# Download 720p MP4
yt-dlp -f "bestvideo[height<=720]+bestaudio/best[height<=720]" \
  --merge-output-format mp4 \
  -o "youtube_%(id)s_%(title)s.%(ext)s" \
  "https://www.youtube.com/watch?v=VIDEO_ID"

# If yt-dlp warns about missing JS runtime (deprecated extraction), it still works
# for most videos — the warning is informational. Add --js-runtimes if needed:
#   yt-dlp --js-runtimes deno "URL"
```

## S3 Upload

### Via rclone
```bash
S3_REMOTE="rustfs:usadisk-videos"
rclone copy /path/to/video.mp4 "${S3_REMOTE}/" --timeout 300s --retries 2
```

### Via mc (MinIO Client)
```bash
mc alias set myminio http://<endpoint>:9000 <access_key> <secret_key>
mc cp /path/to/video.mp4 myminio/usadisk-videos/
```

## Resilient Pattern: Local Fallback + Retry

When MinIO S3 is unavailable (503 ServiceUnavailable), **save locally and retry** via cron.

### Local Fallback Directory
```
/data/universe-videos/          ← All pending .mp4/.webm files
```

### Retry Script (`~/.hermes/scripts/s3-upload-pending.sh`)
```bash
#!/usr/bin/env bash
set -euo pipefail
S3_REMOTE="rustfs:usadisk-videos"
LOCAL_DIR="/data/universe-videos"

# Health check via small write test
TMPFILE=$(mktemp)
echo "ok" > "$TMPFILE"
if ! timeout 15 rclone copy "$TMPFILE" "${S3_REMOTE}/" --timeout 10s --retries 1 2>/dev/null; then
    rm -f "$TMPFILE"
    exit 0  # S3 down, retry next tick
fi
timeout 10 rclone deletefile "${S3_REMOTE}/.s3_health_check" 2>/dev/null || true
rm -f "$TMPFILE"

# Upload all pending files
for file in "$LOCAL_DIR"/*.mp4 "$LOCAL_DIR"/*.webm; do
    [ -f "$file" ] || continue
    if timeout 300 rclone copy "$file" "${S3_REMOTE}/" --timeout 120s --retries 2; then
        rm -f "$file"
    fi
done
```

### Cron Job (Hermes)
```json
{
  "schedule": "every 5m",
  "script": "s3-upload-pending.sh",
  "no_agent": true,
  "deliver": "local"
}
```

## MinIO S3 Troubleshooting

### 503 ServiceUnavailable on PUT (but GET/listing works)

| Cause | Symptom | Fix |
|-------|---------|-----|
| Disk full on MinIO server | `503 ServiceUnavailable` | `df -h` on MinIO server, free space |
| MinIO process hung | `503` or `broken pipe` | Restart MinIO container/process |
| Tailscale MTU issue | `write: broken pipe` | Check `tailscale status`, direct connection |
| Bucket quota exceeded | `503` | Check bucket quota settings |

### Connection Check
```bash
# Quick health
curl -s http://<endpoint>:9000/minio/health/live

# Bucket listing (via rclone)
rclone ls rustfs:usadisk-videos/ --timeout 10s

# Upload test
dd if=/dev/urandom bs=1M count=1 of=/tmp/health.bin
rclone copy /tmp/health.bin rustfs:usadisk-videos/ --timeout 30s
```

## Complete Workflow Example

```bash
# 1. Download
yt-dlp -f "bestvideo[height<=720]+bestaudio/best[height<=720]" \
  --merge-output-format mp4 \
  -o "/tmp/youtube_%(id)s.mp4" \
  "URL"

# 2. Upload to S3 (or save locally if S3 down)
if rclone copy /tmp/youtube_*.mp4 rustfs:usadisk-videos/ --timeout 300s; then
    rm -f /tmp/youtube_*.mp4
    echo "✅ Uploaded to S3, cleaned local"
else
    mkdir -p /data/universe-videos
    mv /tmp/youtube_*.mp4 /data/universe-videos/
    echo "⚠️  S3 down, saved locally for retry"
fi
```

## Pitfalls

- **Korean/Unicode filenames**: rclone can hang on filenames with special chars. Always rename to simple ASCII before upload (e.g. `youtube_<id>.mp4`)
- **rclone copy progress loop**: `--progress` can cause infinite output and timeout. Use `--no-progress` or background mode
- **MinIO PUT 503**: This is a server-side error, not a client config issue. Retry later via cron
- **File size**: 30min 720p video ≈ 250-300MB. Ensure timeout > 300s for upload
