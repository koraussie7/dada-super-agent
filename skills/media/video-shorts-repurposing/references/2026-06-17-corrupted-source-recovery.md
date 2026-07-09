# Corrupted Source Recovery — 2026-06-17 Pipeline Run

## File

`킬잇__스타일_크리에이터_대전쟁_E6_720p.mp4` (151MB, downloaded via USADISK)

| Property | Reported | Actual Valid |
|----------|----------|-------------|
| Duration | 6099.9s (~101 min) | ~380s (~6 min) |
| Size | 151,158,784 bytes | 144,582,120 bytes (trimmed) |
| NAL corruptions | 9+ | All first 380s clean (4 benign decoder warnings) |
| Seeking boundary | — | All timestamps >380s produce empty output |

## Corruption Pattern

Unlike the "partial download" corruption documented in `usadisk-tv-pipeline`'s `source-corruption-recovery.md` (zero-padded tail), this file had **mid-file NAL unit corruption**:

```
[NULL @ ...] Invalid NAL unit size (110217 > 9625).
[NULL @ ...] missing picture in access unit with size 9671
[h264 @ ...] Error splitting the input into NAL units.
```

The file had:
- Valid `moov` box → `ffprobe` reports plausible 6100s duration
- Valid H.264 data from 0s to ~380s
- Corrupt H.264 NAL units from ~380s onward (entire mdat remainder)
- Valid AAC audio stream matching the video corruption pattern

## Detection Method

Binary search with `-ss before -i` seeking:

```bash
# Narrowing the corruption boundary
for t in 350 380 390 395 398 400; do
  ffmpeg -y -ss $t -i input.mp4 -t 2.0 -c copy -an /tmp/t.mp4 2>/dev/null
  echo "$t -> $(stat -c%s /tmp/t.mp4 2>/dev/null || echo 0)"
done
# 350 -> 894059  (valid)
# 380 -> 894059  (valid, boundary is actually slightly past this)
# 390 -> 262     (empty - corruption reached)
```

The `-ss` before `-i` approach (fast seeking by keyframe) is the fastest way to find the actual valid duration. Using `-c copy -an` avoids re-encoding, making each test ~instant.

## Trim Command

```bash
ffmpeg -y -i input.mp4 -t 380 -c copy -movflags +faststart trimmed.mp4
# → 144.6MB, 380.05s, 4 benign decoder warnings (same as source)
```

`-c copy` preserves the original encoding — no quality loss, ~instant completion.
`-movflags +faststart` moves the moov atom to the front for streaming-friendly output.

## Shorts Generation with Trimmed File

```bash
python3 drama_shorts_generator.py trimmed.mp4 --title "킬잇" --channel "TV" --shorts 3
```

3 shorts generated (7.7s each), all audio mix failures (silent video fallback — see Pitfall #10).

## Shifts observed in scene selection

With the trimmed 380s file, `detect_scenes()` generated 11 scene points (vs 29 for the false 6100s duration), and `pick_segments()` selected all clips from the valid first 380s range. This is the correct behavior — the pipeline mode would have picked clips at 3253s, 4039s, etc., all of which would have failed extraction.

## Upload Results

5 shorts uploaded to @kpopinmyanmar (3 new Killit + 2 backlog 누난 shorts):
- https://youtube.com/shorts/UZ9rtNeEt9o
- https://youtube.com/shorts/Mz8Ivb-uQAs
- https://youtube.com/shorts/UaT5aC4xpdE
- https://youtube.com/shorts/L5k7t3myoEg
- https://youtube.com/shorts/vrr7f9TTLwo
