# Worked Example: Video Playback Debugging (Non-Security)

## Context
DADA-AI Flutter app (TikTok-style video feed). Videos stopped playing on mobile. User reported error icon in video player.

## Step 1: Context Mapping

| Layer | What | Input Source | Constraint |
|-------|------|-------------|------------|
| Flutter App | VideoPlayer loads URL | API response `video_url` field | Network: HTTPS URL |
| API (FastAPI) | Returns feed JSON with URLs | `/loops/feed` endpoint | Source: 110 or local |
| Caddy | Reverse proxy + file_server | Config at `/etc/caddy/Caddyfile` | Routes: `/videos/*`, `/api/*` |
| Cloudflare | SSL termination + caching | DNS: `privseai.com` | Requires Caddy TLS cert |
| Filesystem | MP4 video files | `/root/youtube_shorts/` | Names: `tiktok_*.mp4` |

## Step 2: Trace Data Flow

```
Flutter → GET /loops/feed
  → API returns: { video_url: "https://dada.privseai.com/videos/tiktok/xxx.mp4" }
  → Browser/Player resolves HTTPS to dada.privseai.com
  → Cloudflare → Caddy → read file from /root/youtube_shorts/xxx.mp4
  → Serve as video/mp4
```

## Step 3: Boundary Verification

Check each layer boundary:

| Layer | Check | Result |
|-------|-------|--------|
| API | Does `/loops/feed` return valid JSON? | ✅ 200, valid data |
| API | Is `video_url` populated? | ✅ `https://dada.privseai.com/videos/...` |
| Cloudflare | Does `dada.privseai.com` resolve? | ✅ DNS OK (188.114.96.3) |
| Cloudflare→Caddy | TLS handshake success? | ❌ **HTTP 525 (SSL handshake failed)** |
| Caddy config | Is `dada.privseai.com` defined? | ❌ **Missing from Caddyfile!** |
| Caddy → filesystem | Does the MP4 file exist? | ✅ File exists, h264 codec |
| Caddy → filesystem | Does the thumbnail JPG exist? | ❌ **tiktok_*.jpg = 0 files** |

**Root causes identified:**
1. `dada.privseai.com` block missing from Caddyfile → 525
2. No thumbnails generated for tiktok videos → 404

## Step 4: Pattern Match

- **CWE-20 (Input Validation)**: Caddy config was missing the domain entry — like a missing default case in a switch
- **Missing Resource**: API referenced `.jpg` thumbnails that didn't exist on disk — API/filesystem mismatch pattern

## Step 5: PoC (Repair + Verify)

```bash
# 1. Add dada.privseai.com to Caddyfile with file_server
# 2. Reload Caddy
sudo caddy reload --config /etc/caddy/Caddyfile

# 3. Verify video URL
curl -sI "https://dada.privseai.com/videos/tiktok/tiktok_xxx.mp4"
# → HTTP/2 200, content-type: video/mp4 ✅

# 4. Generate missing thumbnails
ls tiktok_*.mp4 | while read f; do
  jpg="${f%.mp4}.jpg"
  [ -f "$jpg" ] && continue
  ffmpeg -y -i "$f" -vframes 1 -q:v 3 -update 1 "$jpg" 2>/dev/null
done

# 5. Verify thumbnail
curl -sI "https://privseai.com/videos/tiktok/tiktok_xxx.jpg"
# → HTTP/2 200, 41KB ✅
```

## Step 6: Label Decision

**Root cause**: `dada.privseai.com` missing from Caddyfile → HTTP 525 because Cloudflare couldn't complete TLS handshake with origin. Flutter VideoPlayer caught the 525 error and displayed the error state.

**Fix**: ✅ Verified — both video and thumbnail serving 200.

## Takeaway for Similar Issues

When debugging multi-component media serving:

1. **Always verify each layer independently**: curl the API → curl the video URL → check the filesystem
2. **Caddyfile domain blocks are like server blocks in nginx** — missing one means that domain gets no TLS
3. **API/filesystem mismatch** is a common bug pattern: the API references files that don't exist
4. **Use curl with the exact URL the app would use** (not localhost shortcuts) to catch Cloudflare/CDN issues
