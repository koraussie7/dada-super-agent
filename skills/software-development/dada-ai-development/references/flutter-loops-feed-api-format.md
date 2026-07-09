# Flutter Loops Feed — Expected API Response Format

> Created: 2026-05-19 | Applies to: DADA-AI `platform_routes.py` → `/loops/feed` endpoint and `/home/feed` endpoint

## Problem

The Flutter app (Loops video player page) shows **"Untitled"** and a **"Retry"** button when the `/loops/feed` API returns the wrong field names. The app expects specific JSON keys that differ from what earlier API versions returned.

## Root Cause

The Flutter app's compiled `main.dart.js` reads these exact field names from the JSON response:

| Flutter Expects | Wrong Value (caused "Untitled") | Correct Value |
|----------------|-------------------------------|---------------|
| `title` | `caption` (not recognized → shows "Untitled") | `"title": "비디오 #xxx"` |
| `description` | (missing) | `"description": "🔥 한국 핫 쇼츠 🔥..."` |
| `thumbnail_url` | `thumb` (not recognized → no thumbnail) | `"thumbnail_url": "/videos/tiktok/xxx.jpg"` |
| `video_url` | ✅ Same | `"video_url": "/videos/tiktok/xxx.mp4"` |
| `view_count` | (missing) | `"view_count": 0` |
| `reward_points` | (missing) | `"reward_points": 15` |
| `creator` | (missing) | `"creator": "DADA-AI"` |

## Correct Response Shape

```json
{
    "id": "tiktok_7640000760880663829",
    "title": "비디오 #tiktok_7",
    "description": "🔥 한국 핫 쇼츠 🔥 #shorts #korea #trending",
    "video_url": "/videos/tiktok/tiktok_7640000760880663829.mp4",
    "thumbnail_url": "/videos/tiktok/tiktok_7640000760880663829.jpg",
    "view_count": 0,
    "reward_points": 15,
    "likes": 0,
    "comments": 0,
    "creator": "DADA-AI",
    "source": "110"
}
```

## Implementation (`platform_routes.py`)

```python
local_items.append({
    "id": vid,
    "title": f"비디오 #{vid[:8]}",
    "description": "🔥 한국 핫 쇼츠 🔥 #shorts #korea #trending",
    "video_url": f"{storage_base}/tiktok/{fname}",
    "thumbnail_url": f"{storage_base}/tiktok/{vid}.jpg",
    "view_count": 0,
    "reward_points": 15,
    "likes": 0, "comments": 0,
    "creator": "DADA-AI",
    "source": "110" if from_110 else "local",
})
```

## Dual Endpoints

The Flutter app calls **both** of these endpoints:
- `/loops/feed` — Loops video feed (the main one)
- `/home/feed` — Home screen feed (same data, separate endpoint)

Both must return the same JSON shape. The `/home/feed` endpoint is a simple wrapper:

```python
@router.get("/home/feed")
async def home_feed(page: int = 1, limit: int = 20):
    return await loops_feed(page=page, limit=limit)
```

Make sure **both** are proxied through Caddy to the FastAPI server:
```caddy
handle /loops/* { reverse_proxy localhost:8000 }
handle /home/*  { reverse_proxy localhost:8000 }
```

## Pitfalls

1. **Field names are NOT flexible** — The Flutter app is a compiled JS bundle. You cannot change what fields it reads without rebuilding the Flutter app. The API must match exactly.

2. **Both `video_url` and `thumbnail_url` should be relative paths** (`/videos/tiktok/...`) not full HTTP URLs — the app runs on HTTPS. See `references/110-video-proxy.md` for the proxy infrastructure.

3. **`view_count` and `reward_points` can be zero on initial load** — The Flutter app doesn't crash on zero values but expects these fields to exist. Missing fields can cause undefined behavior.

4. **`source` field is optional extra** — Not consumed by Flutter but useful for debugging in logs.

5. **Hardcoded demo videos exist in the Flutter bundle** — The app also has demo entries using Google's sample video CDN URLs (from `gtv-videos-bucket`). These serve as fallback if the API returns empty data.
