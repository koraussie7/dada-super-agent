#!/usr/bin/env bash
# S3 Pending Upload Retry Script
# Checks MinIO health and uploads any pending files from /data/universe-videos/
set -euo pipefail

S3_REMOTE="rustfs:usadisk-videos"
LOCAL_DIR="/data/universe-videos"
LOG_FILE="/root/.hermes/scripts/s3-upload.log"

echo "[$(date '+%Y-%m-%d %H:%M:%S')] Checking MinIO health..." | tee -a "$LOG_FILE"

# Test S3 health via rclone (small write test)
TMPFILE=$(mktemp)
echo "ok" > "$TMPFILE"
if ! timeout 15 rclone copy "$TMPFILE" "${S3_REMOTE}/" --timeout 10s --retries 1 --low-level-retries 1 2>/dev/null; then
    echo "  ⚠️ MinIO unavailable (503). Will retry later." | tee -a "$LOG_FILE"
    rm -f "$TMPFILE"
    exit 0
fi
# Clean up health check file
timeout 10 rclone deletefile "${S3_REMOTE}/.s3_health_check" --timeout 5s --retries 1 2>/dev/null || true
rm -f "$TMPFILE"

echo "  ✅ MinIO is UP! Uploading pending files..." | tee -a "$LOG_FILE"

# Upload all .mp4 and .webm files
for file in "$LOCAL_DIR"/*.mp4 "$LOCAL_DIR"/*.webm; do
    [ -f "$file" ] || continue
    fname=$(basename "$file")
    echo "  ☁️  Uploading $fname..." | tee -a "$LOG_FILE"
    if timeout 300 rclone copy "$file" "${S3_REMOTE}/" --timeout 120s --retries 2 2>>"$LOG_FILE"; then
        echo "  ✅ $fname uploaded successfully!" | tee -a "$LOG_FILE"
        rm -f "$file"
        echo "  🗑️  Deleted local: $fname" | tee -a "$LOG_FILE"
    else
        echo "  ❌ $fname upload failed" | tee -a "$LOG_FILE"
    fi
done

echo "[$(date '+%Y-%m-%d %H:%M:%S')] Done." | tee -a "$LOG_FILE"
