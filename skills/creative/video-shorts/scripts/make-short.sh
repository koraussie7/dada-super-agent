#!/usr/bin/env bash
# make-short.sh — copy and edit per task
# Takes source video, extracts segments at 2× speed, outputs vertical 9:16 short
set -euo pipefail

INPUT="${1:?Usage: $0 <input.mp4> [output.mp4]}"
OUTPUT="${2:-short_output.mp4}"

# Probe source
echo "=== SOURCE ==="
ffprobe -v error -show_entries stream=width,height,duration,codec_name:format=duration -of json "$INPUT"

# --- EDIT THESE ---
# Array of [start_seconds end_seconds] pairs
STARTS=(0 10 20)
ENDS=(5 15 25)
SPEED=2.0
# ---

TMPDIR=$(mktemp -d)
trap 'rm -rf "$TMPDIR"' EXIT

SCALE_FILTER="scale=1080:1920:force_original_aspect_ratio=1,pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=#0a0a1a,setsar=1"

echo "=== PROCESSING SEGMENTS ==="
for i in "${!STARTS[@]}"; do
  seg="$TMPDIR/seg_$i.mp4"
  echo "  Segment $i: ${STARTS[$i]}s → ${ENDS[$i]}s (${SPEED}× speed)"
  ffmpeg -y -i "$INPUT" \
    -ss "${STARTS[$i]}" -to "${ENDS[$i]}" \
    -vf "$SCALE_FILTER,setpts=$(python3 -c "print(1/$SPEED)")*PTS" \
    -af "atempo=$SPEED" \
    -c:v libx264 -preset fast -crf 23 \
    -c:a aac -b:a 128k \
    -pix_fmt yuv420p \
    "$seg" 2>/dev/null
done

# Build concat list
for f in "$TMPDIR"/seg_*.mp4; do
  echo "file '$f'" >> "$TMPDIR/concat.txt"
done

echo "=== CONCATENATING ==="
ffmpeg -y -f concat -safe 0 -i "$TMPDIR/concat.txt" -c copy "$OUTPUT"

echo "=== OUTPUT ==="
ffprobe -v error -show_entries stream=width,height,duration,codec_name -of csv "$OUTPUT"
echo "✅ $OUTPUT ($(stat -c%s "$OUTPUT" 2>/dev/null || stat -f%z "$OUTPUT" 2>/dev/null) bytes)"
