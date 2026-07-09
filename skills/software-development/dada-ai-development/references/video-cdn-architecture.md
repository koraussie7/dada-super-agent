# Video CDN Architecture (110 Direct-Connect)

## Context

User wants a YouTube-like experience: users upload videos → algorithm-driven feed → auto-play in app.
Originally videos were synced via rsync (30min cron) from 110→225, then served by 225. This was:
- Not real-time (30-min delay)
- All bandwidth through 225 server (bottleneck)
- Not scalable for user-uploaded content

## Solution: 110 as dedicated video server

110 server (185.55.240.110) handles all video storage + streaming directly.
225 server handles API, auth, algorithm, metadata only.

### Architecture

```
Flutter App
    │
    ├── GET /loops/feed ──→ 225 API (returns video_url pointing to 110)
    │                           ↓
    │                       video_url = "http://185.55.240.110:8081/tiktok/xxx.mp4"
    │
    └── Play video ──────→ 110 Caddy:8081 (direct streaming)
```

### Setup on 110 server

- **Web server:** Caddy 2.11.3, HTTP-only on port 8081
  - Reason: Nginx already uses 80/443 for other sites
  - Caddyfile: `http://185.55.240.110:8081 { root * /root/loops/storage/app/public; file_server }`
  - Caddy runs as root (override systemd via `/etc/systemd/system/caddy.service.d/override.conf`)
- **Storage root:** `/root/loops/storage/app/public/` (bind-mounted from loops-app Docker container)
- **TikTok videos:** `/root/loops/storage/app/public/tiktok/` (~1.5GB, 120+ files)
- **Video URL pattern:** `http://185.55.240.110:8081/tiktok/{filename}`

### Upload pipeline

1. User uploads via Flutter → `POST /loops/upload` → 225 server
2. 225 saves file to `/root/liberty-web/uploads/`
3. 225 copies file to 110 via scp: `scp {file} root@185.55.240.110:/root/loops/storage/app/public/tiktok/{name}`
4. File immediately available for streaming from 110

### Key files

- `/root/scripts/sync_tiktok_to_225.sh` (DEPRECATED — old rsync cron, removed)
- `/root/.ssh/id_225to110` — SSH key for 225→110 auth (used by upload pipeline)
- `/etc/caddy/Caddyfile` on 110 — video server config
- `/etc/systemd/system/caddy.service.d/override.conf` — runs Caddy as root

### pitfall: Caddy fails to start

**Symptom:** `systemctl is-active caddy` returns `failed`
**Causes & fixes:**
1. Port 80 conflict with nginx → use `http://` prefix in Caddyfile (disables auto-HTTPS, prevents port 80 bind attempt)
2. `/root/` permissions (700) → Caddy user can't read files → run Caddy as root via systemd override
3. Log file permission → use `log { output discard }` or ensure log dir is writable by Caddy user

### pitfall: Feed returns files not on CDN

**Symptom:** App shows video metadata (title, thumbnail placeholder) but video never loads / shows blank player.

**Root cause:** After switching video URLs to point to 110, the feed API was still listing files from the 225 server's local `/root/youtube_shorts/` directory. That directory contained files (YouTube shorts, `.part` downloads, non-TikTok videos) that don't exist on the 110 CDN server.

**Fix:** The feed endpoint must only return files that actually exist on the CDN server. Two approaches:
1. **Real-time listing** (used in `platform_routes.py` `/loops/feed`): SSH into 110 server and `ls` the storage directory: `ssh root@110 "ls /root/loops/storage/app/public/tiktok/*.mp4 | xargs -n1 basename"` 
2. **Prefix filtering** (used in `legacy_routes.py` `/home/feed`): If the CDN only stores certain file types, filter by naming pattern: `f.startswith("kpop_") or f.startswith("tiktok_")`.

**Prevention:** When setting up a CDN server, always verify that the feed's file list matches the CDN's actual file list BEFORE declaring the migration complete. The mismatch is invisible from the API response — every URL looks valid until the app tries to play it.

### pitfall: Files spread across multiple directories

**Symptom:** Some video URLs return 404 even though the files exist on the CDN server.

**Root cause:** TikTok/Kpop files may live in `/root/loops/tiktok/` (standalone kpop downloads) while other TikTok files live in `/root/loops/storage/app/public/tiktok/` (Pixelfed storage). The Caddy root only covered one directory.

**Fix options (pick one):**
1. Copy files between directories: `cp /root/loops/tiktok/*.mp4 /root/loops/storage/app/public/tiktok/`
2. Add multiple Caddy routes: `route /tiktok/* { root * /root/loops/storage/app/public; file_server }` + `route /kpop/* { root * /root/loops/tiktok; file_server }`
3. Create a unified directory structure with symlinks

**Prevention:** When designing multi-server architecture, audit all file source directories upfront. Don't assume all video files live in one place.

### pitfall: Tailscale serves on port 443

On the 225 server, Tailscale's `serve` feature binds port 443 before Caddy can start.
**Fix:** `tailscale serve off` then restart caddy. Tailscale serve proxied OpenClaw (18789).
If Tailscale serve is needed, reconfigure Caddy to listen on an alternate port and proxy, or change Tailscale's port.

### Alternative: 225 Direct Serving (Current)

After the 110-direct approach, we encountered persistent playback issues with the Flutter web app. The architecture was changed to have the 225 server serve video files directly via Caddy's `file_server`, eliminating the 110 dependency for video streaming.

### Architecture

```
110 Server (185.55.240.110)
  └── Raw MP4 storage (rsync source)

225 Server (185.55.243.225)
  ├── Caddy file_server /videos/tiktok/* → /root/youtube_shorts/
  ├── DADA API (port 8000) — returns relative video_urls
  └── Flutter web app — plays via video_player + chewie
```

### Sync: rsync cron from 110 → 225

```bash
# /root/scripts/sync_tiktok_to_225.sh — runs every 30min via cron
rsync -avz --remove-source-files \
  root@185.55.240.110:/root/loops/storage/app/public/tiktok/ \
  /root/youtube_shorts/
```

Sync script at `/root/scripts/sync_tiktok_to_225.sh`.

### Why direct serving works better than 110 proxy

| Factor | 110 Direct (reverse_proxy) | 225 Direct (file_server) |
|--------|---------------------------|--------------------------|
| Latency | +1 network hop (225→110) | Local file read |
| Complexity | Caddy proxy + SSH tunnel + MySQL tunnel | Just Caddy file_server |
| CDN/caching | Cloudflare caches errors | Same-domain, no cross-origin issues |
| Flutter web | CSP/cross-origin issues | Same-origin, no CSP problems |
| Reliability | Depends on 110 uptime | Single-server, more predictable |

## Architecture Comparison: 4 Video-Serving Approaches

| Feature | rsync cron (110→225) | 110 Direct (reverse_proxy) | 225 Direct (file_server) | Loops Platform (joinloops) |
|---------|---------------------|---------------------------|--------------------------|---------------------------|
| **Real-time?** | ❌ 30min delay | ✅ Near real-time | ✅ Near real-time (depends on rsync) | ✅ Via upload API |
| **Complexity** | Low (cron + rsync) | Medium (Caddy proxy) | Low (file_server) | High (PHP 8.3+, MySQL, Redis, S3, Horizon) |
| **Bandwidth** | 110→225 only at sync | Client→110 directly | Client→225 then 110→225 | Client→225 (S3 storage) |
| **Flutter web compat** | ✅ | ⚠️ CSP + CORS issues | ✅ Same-origin | ✅ iframe embed |
| **Scalability** | Limited (225 disk) | Good (110 is CDN) | Limited (225 disk) | Good (S3 backend) |
| **S3 required?** | No | No | No | **Yes** — no local storage! |
| **New deps?** | rsync + SSH key | None | None | PHP 8.3, MySQL 8, Redis, Composer, Node 18+, FFmpeg |
| **Disk overhead** | ~same as video count | None on 225 | ~same as video count | Heavy (MySQL + Redis + app) |
| **Federation** | No | No | No | ✅ ActivityPub |
| **Ready to deploy?** | ✅ | ✅ | ✅ | ❌ S3 required, PHP not installed |

### When to use each approach

- **rsync cron**: Best for batch-downloaded content (TikTok bulk, YouTube shorts) that doesn't need instant availability. Low effort, works.
- **110 Direct**: Good when 225 resources are limited and 110 has better bandwidth/disk. Best for user-uploaded content. But adds cross-origin complexity for Flutter web.
- **225 Direct**: Best for single-server setup where Flutter web needs same-origin video. Current active approach. Bottleneck if disk fills up.
- **Loops Platform**: Best if you want a full TikTok-like UI with federation, user accounts, likes/comments/shares, and S3-compatible object storage. Overkill for just serving MP4 files.

## Pitfall: Caddy `handle_path` + `reverse_proxy` keeps the prefix path

**Symptom:** Video URLs return 404 even though the upstream server has the file. When the app requests `https://domain/videos/tiktok/video.mp4`, the upstream receives `GET /videos/tiktok/video.mp4` and doesn't find the file (it expects `GET /tiktok/video.mp4`).

**Root cause:** Caddy's `handle_path /videos/*` block matches the path but does NOT strip the matched prefix before forwarding to `reverse_proxy`. The upstream server receives the full original path, including the `/videos` prefix.

**Fix — `uri strip_prefix` before `reverse_proxy`:**

```caddyfile
handle_path /videos/* {
    reverse_proxy 185.55.240.110:8081 {
        # This does NOT strip /videos — the upstream still gets the full path
    }
}

# Fix: strip the prefix first
handle /videos/* {
    uri strip_prefix /videos
    reverse_proxy 185.55.240.110:8081
}
```

**Alternative fix — use `file_server` instead (no prefix issue):**

```caddyfile
handle /videos/* {
    root * /root/youtube_shorts
    file_server
}
```

With `file_server`, Caddy serves the file directly from the local filesystem — no prefix forwarding issue since there's no upstream server. The path `/videos/tiktok/video.mp4` is resolved to `/root/youtube_shorts/tiktok/video.mp4`.

**Testing the difference:**

```bash
# Test through reverse_proxy
curl -sk https://domain.com/videos/tiktok/video.mp4 -o /dev/null -w "HTTP %{http_code}, Size: %{size_download}\\n"

# Compare with upstream directly
curl -sk http://185.55.240.110:8081/tiktok/video.mp4 -o /dev/null -w "HTTP %{http_code}, Size: %{size_download}\\n"
```

If the direct upstream returns a large file but the proxy returns 0 bytes or 404, the prefix forwarding is the issue.

## Pitfall: Cloudflare caches 0-byte proxy error responses

**Symptom:** After fixing the Caddy proxy configuration (e.g., the prefix path above), videos still don't play. Checking the browser shows the video request returns a 0-byte or empty response with `cf-cache-status: HIT`. Curling directly to the backend works fine.

**Root cause:** When the Caddy proxy was broken (returning 0-byte responses or error pages), Cloudflare cached those responses. Even after the backend is fixed, Cloudflare serves the cached error for the cache TTL duration.

**Fix — cache-bust with query parameter:**

```bash
# Force cache-bust by appending a timestamp
curl -sk "https://domain.com/videos/tiktok/video.mp4?ts=$(date +%s)"
```

In the Flutter app's `video_url`, add a timestamp parameter:

```dart
final url = '${video.videoUrl}?ts=${DateTime.now().millisecondsSinceEpoch}';
```

For a permanent fix, purge the Cloudflare cache for the video path prefix:

1. Cloudflare Dashboard → Speed → Purge Cache → Custom Purge
2. Enter: `https://domain.com/videos/*`
3. Or use the API for the zone

**Verification:** After cache-bust, the response should show `cf-cache-status: MISS` or `DYNAMIC`, and the video should play.

```bash
curl -skI "https://domain.com/videos/tiktok/video.mp4?ts=1234" | grep -i 'cf-cache-status'
# → cf-cache-status: MISS  ← Not cached anymore
```

**Prevention:** Set Cache-Control headers on video paths to prevent aggressive Cloudflare caching:

```caddyfile
handle /videos/* {
    root * /root/youtube_shorts
    file_server
}
header /videos/* Cache-Control "no-cache, must-revalidate"
```

## Pitfall: Flutter web video_player with Caddy file_server

**Symptom:** Flutter web app's `video_player` + `chewie` shows loading spinner indefinitely, or shows error icon. The video URL returns HTTP 200 with correct `Content-Type: video/mp4` when tested via curl.

**Root cause:** This is NOT a server-side issue (the MP4 is served correctly). The issue is in Flutter web's video rendering:

1. **Flutter web HTML renderer** uses `<video>` element via dart:html. It works well with `file_server`
2. **Flutter web CanvasKit renderer** may have issues with certain video formats or cross-origin content
3. **CSP `media-src`** must include the video serving domain

**Fix — ensure CSP allows video:

```caddyfile
# Ensure media-src includes 'self' or the video domain
header {
    Content-Security-Policy "... media-src 'self' https: ..."
}
```

**Alternative — use iframe for video in Flutter web:**

Instead of `video_player` + `chewie`, embed the video as an HTML `<video>` tag via `HtmlElementView`:

```dart
import 'package:flutter/material.dart';
import 'dart:html' as html;
import 'package:flutter/services.dart';

class VideoIframeWidget extends StatelessWidget {
  final String videoUrl;
  const VideoIframeWidget({required this.videoUrl});

  @override
  Widget build(BuildContext context) {
    // Register the HTML element view factory
    final viewId = DateTime.now().millisecondsSinceEpoch.toString();
    // Note: This requires platformViewRegistry in main()
    
    return HtmlElementView(viewType: viewId);
  }
}
```

**Pros of iframe approach:**
- ✅ Browser's native `<video>` tag — no Flutter rendering layer issues
- ✅ Same-origin simplification if served from same domain
- ✅ No CSP `media-src` complexity (just `frame-src 'self'`)
- ✅ Full HTML5 video API support

**Cons:**
- ❌ WASM builds (`--wasm`) don't support `dart:html`
- ❌ Cross-platform code doesn't work (web-only)
- ❌ Limited control over playback from Dart code

**Flutter web CSP requirements for video:**

| Directive | Purpose |
|-----------|---------|
| `media-src 'self'` | Allow videos from same origin |
| `media-src https:` | Allow videos from any HTTPS source (less secure) |
| `frame-src 'self'` | Required if using iframe approach |

## Future scalability

- Add a domain (e.g. `cdn.privseai.com` → 110 IP, DNS-only on Cloudflare) for HTTPS video serving
- Add more storage nodes behind the same API for horizontal scaling
- Implement signed URLs for access control
- Migrate to Loops platform when S3 storage + federation becomes necessary (not just for serving MP4s)
