# 110 Server Direct Video URLs

> Added: 2026-05-19 during loops video direct-link integration

## Video Source

110 server (185.55.240.110) stores loops videos at `/root/loops/storage/app/public/tiktok/*.mp4` (127 files as of May 2026).

## Direct URL Pattern

```
http://185.55.240.110:8080/storage/tiktok/{filename}
```

Env var: `LOOPS_110_STORAGE` (default: `http://185.55.240.110:8080/storage`)

## Implementation

In `platform_routes.py` (`/loops/feed` endpoint):

- Videos sourced via SSH from 110 server → use `LOOPS_110_STORAGE`
- Fallback to local `/root/youtube_shorts` → use `VIDEO_HOST`
- API response includes `"source": "110"` vs `"source": "local"`

## Verification

| Asset | Status |
|-------|--------|
| MP4 video | `HTTP 200, video/mp4` ✅ |
| JPG thumbnail | `HTTP 200, text/html` (no JPGs in tiktok/) ❌ |

## Thumbnail Issue

No `.jpg` files exist in `tiktok/` directory on the 110 server. The `videos/` directory has hash-named MP4s. Consider generating thumbnails server-side or using video first-frame in the Flutter app.
