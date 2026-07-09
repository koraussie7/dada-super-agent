---
name: social-media-card-debugging
description: Debug and fix Open Graph (OG) and Twitter Card metadata for video embeds on Mastodon, Twitter/X, and other social platforms. Covers meta tag syntax, S3/CDN URL correctness, CORS, range requests, and Mastodon card API verification.
version: 1.0.0
author: Hermes Agent
tags: [mastodon, twitter, opengraph, cards, video, debugging, SEO]
---

# Social Media Card Debugging

Debug OG/Twitter card metadata so external platforms (Mastodon, Twitter/X, Telegram, Discord) render rich previews — especially video embeds.

## Architecture: How Cards Work

```
Social Platform (Mastodon/Twitter)
    ↓
Requests page URL (e.g. https://site.com/v/abc123)
    ↓
Parses <meta> tags from HTML <head>
    ↓
Constructs preview card (image, video, player)
    ↓
Renders in feed/timeline
```

Mastodon supports these `twitter:card` types:
- `summary` — small thumbnail + title + description
- `summary_large_image` — large image + title + description
- `player` — video/audio player (needs `twitter:player` URL)

## Essential Meta Tags for Video

```html
<!-- OG tags (fallback for most platforms) -->
<meta property="og:type" content="video" />
<meta property="og:title" content="Video Title" />
<meta property="og:description" content="Description" />
<meta property="og:image" content="https://.../thumbnail.jpg" />
<meta property="og:video" content="https://.../video.mp4" />
<meta property="og:video:width" content="1280" />
<meta property="og:video:height" content="704" />
<meta property="og:video:type" content="video/mp4" />

<!-- Twitter Card (used by Mastodon for inline video) -->
<meta name="twitter:card" content="player" />
<meta name="twitter:title" content="Video Title" />
<meta name="twitter:description" content="Description" />
<meta name="twitter:image" content="https://.../thumbnail.jpg" />
<meta name="twitter:player" content="https://.../video.mp4" />
<meta name="twitter:player:width" content="1280" />
<meta name="twitter:player:height" content="704" />
```

### CRITICAL: Syntax Check

```
<!-- ❌ BROKEN — missing quote after "card" -->
<meta name="twitter:card content="player" />

<!-- ✅ CORRECT -->
<meta name="twitter:card" content="player" />
```

Missing quotes silently break card parsing — Mastodon falls back to `summary` type.

## Mastodon-Specific Behavior

Mastodon reads `twitter:card` type FIRST:
- `player` + MP4 `twitter:player` URL → inline video player (AVPlayer on iOS, <video> on web)
- Direct MP4 URL in `twitter:player` → Mastodon wraps it in an iframe
- For iOS, Mastodon's AVPlayer may require H.264/AAC codec (not H.265/HEVC)

Mastodon caches cards server-side. Verify via API:

```bash
# Post a status with the video link
curl -X POST "https://mastodon.instance/api/v1/statuses" \
  -H "Authorization: Bearer $TOKEN" \
  -F "status=Test https://yoursite.com/v/video123" \
  -F "visibility=unlisted"

# Then check the card data
curl -s "https://mastodon.instance/api/v1/statuses/$STATUS_ID" \
  -H "Authorization: Bearer $TOKEN" | python3 -c "
import json,sys
d = json.load(sys.stdin)
card = d.get('card')
if card:
    print(f'Type: {card.get(\"type\")}')
    print(f'Title: {card.get(\"title\")}')
    print(f'Width: {card.get(\"width\")} x {card.get(\"height\")}')
    print(f'HTML: {card.get(\"html\")[:200]}')
    print(f'Image: {card.get(\"image\")}')
else:
    print('No card yet — Mastodon may need time to fetch')
"
```

Expected: `"type": "video"` and `"html"` containing an `<iframe>` with the player URL.

## Verification with curl

### 1. Check Raw Meta Tags

```bash
curl -s "https://yoursite.com/v/video123" | grep -E "og:|twitter:" | head -20
```

### 2. Verify Thumbnail/Video URLs Return 200

```bash
# Check content-type and status
curl -sI "https://cdn.example.com/thumb.jpg" | head -5
curl -sI "https://cdn.example.com/video.mp4" | head -5
```

### 3. Check CORS Headers

```bash
curl -sI "https://cdn.example.com/video.mp4" | grep -i "access-control"
```

If `Access-Control-Allow-Origin` is restrictive, `<video>` tags still work (GET doesn't need CORS), but JavaScript fetch/XHR may fail.

### 4. Check Range Request Support (iOS seeking)

```bash
curl -sI -H "Range: bytes=0-1023" "https://cdn.example.com/video.mp4" | grep -i "206\|content-range"
```

Expected: `HTTP/2 206` + `content-range: bytes 0-1023/<total>`.

## Common Issues

| Symptom | Likely Cause | Fix |
|---------|-------------|-----|
| Mastodon shows `summary` card instead of `player` | `twitter:card` value is wrong or syntax error | Check tag syntax, ensure `content="player"` |
| Card shows generic app name/location | `$videoData` is null — video not found or wrong route | Check route param (e.g. `v/{HID}` vs `v/{VID}`) |
| Thumbnail 404 or wrong image | Thumbnail URL in DB is relative, not absolute | Prepend CDN/S3 base URL in backend |
| Video doesn't play on iOS | MP4 codec not H.264, or too large | Re-encode to H.264/AAC, keep <10MB |
| Card shows but no video player | `twitter:player` missing or points to wrong URL | Ensure `twitter:player` has full absolute URL |
| Iframe shows blank | Direct MP4 URL in iframe — browser can't render | Create a player HTML page, put that URL in `twitter:player` |

## S3/CDN URL Construction

When using MinIO/S3-compatible storage:

```
s3Base = config('filesystems.disks.s3.url')   # e.g. https://api.example.com/s3/bucket
path   = '/app/public/'                        # MinIO storage prefix
thumb  = s3Base + '/app/public/' + relative_path
video  = s3Base + '/app/public/' + video_key
```

**Watch out for `$variable used before definition` bugs** — if `$s3Base` is computed AFTER it's used in a URL construction, the URL will be broken (e.g. `'undefined' + '/app/public/...'`).

## Laravel/Vue SPA Config Chain

In a Laravel+Vue SPA where the API base URL comes from `window.appConfig.app.url`:

```
.env: APP_URL=https://yoursite.com
  → config/app.php: 'url' => env('APP_URL')
    → SettingsFileService::generatePublicConfig(): 'url' => config('app.url')
      → welcome.blade.php: window.appConfig = @json(FrontendService::getAppData())
        → resources/js/plugins/axios.js: baseURL: appConfig.app.url
```

Change `APP_URL` in `.env` → `docker compose up -d` (not `restart`) → clear cache → verify.

## References

- `references/loops.md` — Loops video platform specific card metadata implementation (VideoService, routing, Caddy)
