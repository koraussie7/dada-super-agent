---
name: self-hosted-video-platform
description: >-
  Self-hosted video platform management — Loops (shorts) + PeerTube (full videos).
  Covers setup, HLS+P2P injection, video length limits, forking, and short-to-full
  video linking patterns.
---

# Self-Hosted Video Platform

## Overview

Two-tier video content system:

| Tier | Platform | Purpose | Max Length | P2P | License |
|:-----|:---------|:--------|:-----------|:----|:--------|
| Shorts | **Loops** | TikTok-style clips | 3 min (configurable) | ❌ (addable) | AGPL-3.0 |
| Full | **PeerTube** | YouTube-style videos | Unlimited | ✅ WebTorrent | AGPL-3.0 |

## Loops Architecture

- **Source**: [github.com/joinloops/loops-server](https://github.com/joinloops/loops-server) (AGPL-3.0)
- **Stack**: PHP (Laravel) + Vue.js + MySQL + Redis + Docker
- **Author**: Daniel Supernault (Pixelfed) — same ActivityPub/Fediverse ecosystem
- **Video playback**: `video.js` with direct MP4 source
- **No HLS or P2P by default**

### Default Video Limits

```
max_video_duration = 180 (seconds = 3 minutes)
max_video_size     = 100 MB
PHP upload_max     = 100M
Flutter timeout    = 120s
```

### Database Schema (key columns)

```
videos table:
  duration      smallint unsigned  (seconds, max 65535)
  size_kb       int unsigned
  has_hls       tinyint(1)         (false by default)
  vid            varchar(255)      (video file path)
  vid_optimized  text              (720p optimized version)
  thumbnail      varchar(255)
  status         tinyint           (2 = published)
  visibility     tinyint           (1 = public)
```

## HLS + P2P Media Loader Injection

To add adaptive streaming + P2P to Loops:

### Backend — HLS Conversion

Add to `app/Jobs/Video/VideoOptimizeJob.php`:

```php
// After existing 720p optimize, add HLS:
$hlsPath = str_replace('.720p.mp4', '.m3u8', $name);
FFMpeg::fromDisk('s3')->open($name)
    ->exportForHLS()
    ->addFormat($format)
    ->toDisk('s3')
    ->save($hlsPath);
$video->has_hls = true;
$video->save();
```

### Frontend — p2p-media-loader + hls.js

Replace video.js with Hls.js + p2p-media-loader via `HlsJsP2PEngine.injectMixin`:

```json
// package.json
{
  "hls.js": "^1.5.0",
  "p2p-media-loader-core": "^0.8.0",
  "p2p-media-loader-hlsjs": "^0.8.0"
}
```

```vue
<script>
import Hls from 'hls.js';
import { HlsJsP2PEngine } from 'p2p-media-loader-hlsjs';

const HlsWithP2P = HlsJsP2PEngine.injectMixin(Hls);
const hls = new HlsWithP2P({
  p2p: {
    core: {
      announceTrackers: ['wss://tracker.openwebtorrent.com'],
      rtcConfig: { iceServers: [{ urls: 'stun:stun.l.google.com:19302' }] }
    }
  }
});
hls.loadSource(hlsUrl);
hls.attachMedia(videoRef);
</script>
```

> ⚠️ Do NOT use `initHlsJsPlayer` — that function does not exist in p2p-media-loader-hlsjs. The correct API is `HlsJsP2PEngine.injectMixin(Hls)`. See `video-platform` skill for full integration details including video.js compatibility shim.
```

### Caddy HLS Serving Configuration

When serving HLS segments via Caddy `file_server`, the MIME types for `.ts` and `.m3u8` files MUST be explicitly set — Caddy's default MIME detection may return wrong types (e.g., `text/vnd.trolltech.linguist` for `.ts`), causing the browser to refuse playback.

#### Correct Caddy block (direct file_server for HLS):

```caddy
handle_path /hls/* {
    root * /data/universe-videos/hls

    # ── Critical: force correct MIME types for HLS ──
    @ts-file {
        path *.ts
    }
    header @ts-file Content-Type "video/mp2t"

    @m3u8-file {
        path *.m3u8
    }
    header @m3u8-file Content-Type "application/vnd.apple.mpegurl"

    header Cache-Control "public, max-age=3600"
    header Accept-Ranges "bytes"
    file_server
}
```

**Key details:**
- `.ts` segments → `Content-Type: video/mp2t` (NOT `video/MP2T` or `text/vnd.trolltech.linguist`)
- `.m3u8` playlists → `Content-Type: application/vnd.apple.mpegurl` (also called `audio/x-mpegurl` — both work)
- `Accept-Ranges: bytes` enables seeking in HLS segments
- The `@ts-file` matcher uses `path *.ts` — must be inside a `handle` or `route` block, or before `file_server`

#### Performance: direct file_server vs proxy layers

When deciding how to serve video files, benchmark the actual throughput:

| Serving method | Measured throughput | Latency |
|:---------------|:------------------:|:-------:|
| Caddy `file_server` (local disk) | **331 MB/s** (vda QEMU virtio) | ~0ms |
| rclone serve (S3 → HTTP proxy) | ❌ **Failed** (502, became bottleneck) | High |
| S3 API direct (via s3proxy client) | **8184 MB/s** (same server, raw S3) | ~1ms |

**Rule of thumb:** For video files under 10GB, serve directly from Caddy `file_server` on fast disk. Use S3 only for backup/archive. Avoid rclone or other proxy layers for video serving — they add latency and can become bottlenecks. If using S3 for origin storage, configure Caddy to reverse-proxy directly to the S3 API rather than through rclone.

#### Common Caddy `handle` / `route` ordering issues

When HLS routes are inside a Caddy domain with other routes, the ordering matters:

```caddy
universe.privseai.com {
    route {
        # Static assets first (long cache)
        handle /assets/* { file_server root /var/www/universe }

        # API routes with reverse_proxy
        handle_path /api/* { reverse_proxy localhost:3001 }

        # HLS segments
        handle_path /hls/* {
            root * /data/universe-videos/hls
            @ts-file { path *.ts }
            header @ts-file Content-Type "video/mp2t"
            file_server
        }

        # SPA fallback last
        root * /var/www/universe
        @spa { not file }
        rewrite @spa /index.html
        file_server
    }
}
```

Use `route` to ensure `handle` blocks are evaluated in order. Without `route`, Caddy's default HTTP handler may match a catch-all before the HLS route.

## Short → Full Video Linking (Loops → PeerTube)

Pattern for connecting short clips to full videos:

1. **LoopVideo model** — add `fullVideoUrl` field (or use `description`)
2. **LoopsPlayerScreen** — add "🎬 Full Video" button
3. **PeerTube** — host the full drama/movie
4. **Routing** — button opens PeerTube URL (in-app browser or external)

### Model Changes (Flutter)

```dart
class LoopVideo {
  // ... existing fields
  final String? fullVideoUrl;  // NEW: link to full video
  final String? contentType;   // 'drama', 'movie', etc.
}
```

### UI Button

```dart
// In LoopsPlayerScreen
if (v?.fullVideoUrl != null)
  ElevatedButton.icon(
    icon: Icon(Icons.play_circle_filled),
    label: Text(contentType == 'drama' 
      ? '🎬 풀드라마 보기' 
      : '🎬 풀영화 보기'),
    onPressed: () => openUrl(v!.fullVideoUrl!),
  );
```

## Forking Loops

1. **Fork**: `https://github.com/joinloops/loops-server` → fork to your GitHub
2. **Clone**: `git clone git@github.com:your-account/loops-server.git`
3. **Modify**: Video limits, HLS, P2P, linking features
4. **Deploy**: Docker Compose
5. **License note**: AGPL-3.0 requires source disclosure for network services

## Telegram Bot API as Free Video CDN

Use Telegram's infrastructure as a free CDN + storage backend for video content.

### Architecture

```
Video File (up to 2GB)
      ↓ (Bot API upload)
Telegram CDN (free, global, unlimited storage)
      ↓ (getFile → download URL)
Proxy Server (strips bot token from URL)
      ↓ (HLS or direct MP4)
Client (web browser, VLC, ExoPlayer, etc.)
```

### Key Details

| Feature | Value | Notes |
|---------|-------|-------|
| Max file size | **2 GB** per file | Telegram Bot API limit |
| Storage cost | **Free** | Unlimited |
| CDN quality | **Excellent** | Global Telegram infrastructure |
| Daily upload | ~100 GB/day | No hard limit, practical |
| Streaming | **HTTP Range supported** | Video seeking works |
| Token exposure | Bot token in URL | **Must use proxy server** |

### Proxy Server Pattern

```javascript
// Node.js proxy — strips bot token, streams through
app.get('/stream/:file_id', async (req, res) => {
  const { file_id } = req.params;
  const fileInfo = await fetch(
    `https://api.telegram.org/bot${BOT_TOKEN}/getFile?file_id=${file_id}`
  ).then(r => r.json());
  const tgUrl = `https://api.telegram.org/file/bot${BOT_TOKEN}/${fileInfo.result.file_path}`;
  const tgRes = await fetch(tgUrl);
  tgRes.body.pipe(res);
});
```

### Integration with Loops/PeerTube

1. Upload video → Telegram Bot API → save `file_id` in DB
2. Loops short video: store `file_id` alongside local file
3. PeerTube full video: store `file_id` for CDN-backed streaming
4. Proxy URL pattern: `https://privseai.com/stream/{file_id}`

### Channel-Based Workflow (Practical)

The bot must be added as **admin** to the target Telegram channel:

1. Create bot via `@BotFather`
2. Channel Info → Administrators → Add Admin → select bot
3. Bot needs at least "Post Messages" permission

Once admin, the bot can:
- **Upload**: `sendVideo` to `chat_id="@channel"` → returns `file_id`
- **List**: `getUpdates` with `offset` → read all channel posts
- **Read**: `getChat` → channel info

### NewPipe / Android Player Integration

**Can we embed Telegram videos in NewPipe?** ❌ No, not directly.

| Approach | Feasibility | Effort |
|----------|-------------|--------|
| NewPipe Extractor plugin | Technically possible (open source) | High — fork + custom extractor |
| ExoPlayer app (standalone) | ✅ Easy | Low — proxy URL directly feeds ExoPlayer |
| VLC / MX Player | ✅ Trivial | Zero — "Open URL" → paste proxy stream |
| Web browser | ✅ Trivial | Zero — `<video>` tag or hls.js |

**Recommendation for Android**: Build a minimal app with ExoPlayer (same engine NewPipe uses internally) that:
1. Fetches video list from Telegram channel via Bot API
2. Plays selected video through proxy server
3. Uses ExoPlayer's native `MediaItem.fromUri()` — supports HTTP Range for seeking

```kotlin
// Minimal ExoPlayer setup for Telegram-proxied video
val player = ExoPlayer.Builder(context).build()
val mediaItem = MediaItem.fromUri("https://proxy/stream/{file_id}")
player.setMediaItem(mediaItem)
player.prepare()
player.play()
```

### Scaling to ~100 GB/day

| Factor | Limit | Strategy |
|--------|-------|----------|
| File size | 2 GB per file | Split episodes if >2GB |
| Daily upload | ~100 GB/day | Single bot handles this practically |
| Rate limits | ~30 msg/sec | Sequential uploads, ~30s per 1.5GB file |
| Storage | Unlimited | Files persist as long as channel exists |
| CDN | Global | Telegram infrastructure handles distribution |

### Limits & Considerations

- **Bot token in URL**: anyone with `getFile` URL can control the bot — **always proxy**
- **Rate limits**: ~30 messages/second per bot — use multiple bots or queue for bulk
- **ToS**: Telegram may not intend bot API for bulk CDN use — keep reasonable traffic patterns
- **Redundancy**: save local copy as backup; Telegram is not an SLA-backed service
- **Must proxy**: never expose `https://api.telegram.org/file/bot<TOKEN>/...` to clients

## IPFS Hybrid HLS — PeerTube Integration (Production-Ready)

Production-grade hybrid streaming: first N minutes served from **IPFS** (fast, cached), remainder from **PeerTube origin**.

### Architecture (Fragmented MP4 + Byte Ranges)

PeerTube transcodes to a single fragmented MP4 with `#EXT-X-BYTERANGE` segments — no individual .ts files:

```
Player → Hybrid Proxy
  ├── seg_001~045 (=first 3 min) → IPFS Gateway ← byte-range fetch
  └── seg_046~159 (=rest) → PeerTube ← byte-range fetch
```

**Key insight**: The entire video is one file on IPFS. The HLS playlist uses `#EXT-X-BYTERANGE` directives so the player requests byte ranges from the same file. The proxy translates these into byte-range HTTP requests to either IPFS gateway or PeerTube.

## PeerTube Docker Deployment (VPS3 / 15.204.211.233)

### Docker Compose Stack

- **Path**: `/opt/peertube/` with `docker-compose.yml`
- **Containers**: peertube (port 9000, 1935), postgres (5432), redis (6379), postfix (25)
- **SSH**: `ssh -p 2222 ubuntu@15.204.211.233` (password in Obsidian vault)
- **Admin**: root / password = `jaxizifekubusemevotu` (from .env `PEERTUBE_INITIAL_ROOT_USER_PASSWORD`)
- **Fork**: `koraussie7/PeerTube` (PeerTube v3.4.0)
- **Domain**: peertube.kbizhub.com (Cloudflare DNS-only)
- **Direct access**: `http://15.204.211.233:9000`
- **Storage**: `/opt/peertube/docker-volume/data/`

### ActivityPub Federation Configuration

To enable PeerTube federation with Mastodon and other Fediverse servers, configure the PUBLIC hostname:

**Step 1 — Set environment variables in `.env` (`/opt/peertube/.env`):**

```bash
# Change from IP-based to domain-based
PEERTUBE_WEBSERVER_HOSTNAME=peertube.kbizhub.com   # NOT the IP address
PEERTUBE_WEBSERVER_PORT=443                         # Standard HTTPS port (PeerTube omits :443 from URLs)
PEERTUBE_WEBSERVER_HTTPS=true                       # Must be true for federation
PEERTUBE_FEDERATION_ENABLED=true                    # Ensure enabled
```

**Step 2 — Recreate containers (restart does NOT reload .env):**

```bash
cd /opt/peertube && docker compose up -d
```

**Step 3 — Update stale database URLs:**

If PeerTube was started with the wrong hostname (IP address), the actor URLs are stored in the database and must be updated:

```bash
docker exec peertube-postgres-1 psql -U peertube -d peertube -c "
UPDATE actor SET \"url\" = REPLACE(\"url\", 'https://OLD_IP:9000', 'https://peertube.kbizhub.com');
UPDATE actor SET \"inboxUrl\" = REPLACE(\"inboxUrl\", 'https://OLD_IP:9000', 'https://peertube.kbizhub.com');
UPDATE actor SET \"outboxUrl\" = REPLACE(\"outboxUrl\", 'https://OLD_IP:9000', 'https://peertube.kbizhub.com');
UPDATE actor SET \"sharedInboxUrl\" = REPLACE(\"sharedInboxUrl\", 'https://OLD_IP:9000', 'https://peertube.kbizhub.com');
UPDATE actor SET \"followersUrl\" = REPLACE(\"followersUrl\", 'https://OLD_IP:9000', 'https://peertube.kbizhub.com');
UPDATE actor SET \"followingUrl\" = REPLACE(\"followingUrl\", 'https://OLD_IP:9000', 'https://peertube.kbizhub.com');
"
```

Also flush Redis cache:

```bash
docker exec peertube-redis-1 redis-cli FLUSHALL
```

**Step 4 — Verify federation endpoints:**

```bash
# WebFinger (should show domain, not IP)
curl -s "https://peertube.kbizhub.com/.well-known/webfinger?resource=acct:root@peertube.kbizhub.com" \
  -H "Accept: application/jrd+json" | python3 -m json.tool

# NodeInfo (must show domain, not IP:9000)
curl -s "https://peertube.kbizhub.com/.well-known/nodeinfo" | python3 -m json.tool

# ActivityPub actor (returns 403 without HTTP Signatures — this is CORRECT)
curl -s -o /dev/null -w "HTTP %{http_code}" "https://peertube.kbizhub.com/accounts/root" \
  -H "Accept: application/activity+json"

# Followers/Following endpoints (should return 200)
curl -s -o /dev/null -w "HTTP %{http_code}" "https://peertube.kbizhub.com/accounts/root/followers" \
  -H "Accept: application/activity+json"
```

**Expected WebFinger output:**
```json
{
    "subject": "acct:root@peertube.kbizhub.com",
    "aliases": ["https://peertube.kbizhub.com/accounts/root"],
    "links": [
        {"rel": "self", "type": "application/activity+json", "href": "https://peertube.kbizhub.com/accounts/root"},
        {"rel": "http://ostatus.org/schema/1.0/subscribe", "template": "https://peertube.kbizhub.com/remote-interaction?uri={uri}"}
    ]
}
```

**Pitfall:** If WebFinger still shows old IPs after database update, flush Redis and recreate containers. PeerTube caches WebFinger responses in Redis.

### Cloudflare ActivityPub Note

**PeerTube behind Cloudflare proxy (orange cloud) will break ActivityPub federation.** Cloudflare terminates TLS and modifies headers, which invalidates the HTTP Signatures that ActivityPub requires. Set the DNS record to **DNS-only (gray cloud)** for any domain serving ActivityPub traffic.

See `cloudflare` skill's "ActivityPub / Fediverse Federation" section for details and API commands.

### OAuth Client — Database Query (Working Method)

`GET /api/v1/oauth-clients/local` returns **403 Forbidden** in Docker. Instead, query PostgreSQL directly:

```bash
docker exec peertube-postgres-1 sh -c \
  "PGPASSWORD=peertube_test_pass_2024 psql -U peertube -d peertube \
   -c 'SELECT \"clientId\", \"clientSecret\" FROM public.\"oAuthClient\" LIMIT 1;'"
```

Use the returned `clientId` and `clientSecret` for password grant token acquisition.

### PeerTube API Upload Workflow

```bash
# 1. Get access token (bypass OAuth client registration — query DB instead)
TOKEN=$(curl -s http://PEERTUBE:9000/api/v1/users/token \
  -d "grant_type=password" \
  -d "client_id=$(from_db)" \
  -d "client_secret=$(from_db)" \
  -d "username=root" \
  -d "password=$(ADMIN_PW)" | python3 -c "import json,sys; print(json.load(sys.stdin).get('access_token',''))")

# 2. Upload video (direct to VPS3 IP, no domain needed)
curl -X POST http://15.204.211.233:9000/api/v1/videos/upload \
  -H "Authorization: Bearer $TOKEN" \
  -F "videofile=@video.mp4" \
  -F "name=Title" -F "channelId=1" \
  -F "privacy=1" -F "nsfw=false"

# Response: {"video":{"id":3,"shortUUID":"tU85zWRP...","uuid":"e1edc850-..."}}
# Watch URL: /videos/watch/{shortUUID}
```

### Public URL

```bash
# Access via direct IP:
http://15.204.211.233:9000/videos/watch/{shortUUID}

# Or via domain (if Cloudflare + origin working):
https://peertube.kbizhub.com/videos/watch/{shortUUID}
```

### Pitfalls

- **Caddyfile.peertube exists but is NOT imported** — On the 225 server, `/etc/caddy/Caddyfile.peertube` defines the reverse proxy for `peertube.kbizhub.com` but is **NOT imported** in the main Caddyfile (`grep import /etc/caddy/Caddyfile`). Without the import, Caddy doesn't route traffic. Fix: add `import /etc/caddy/Caddyfile.peertube` to the main Caddyfile and reload: `caddy reload --config /etc/caddy/Caddyfile`.

- **OAuth client registration endpoint returns empty** — `POST /api/v1/oauth-clients` returns `Content-Length: 0`. Always query the DB directly.
- **POST from outside Docker gets Connection reset** — Some POST requests fail on the public interface. Execute curl **inside** the `peertube` container or access via Docker internal IP (172.18.0.42).
- **Initial root password changes** after first setup — the `.env` `PEERTUBE_INITIAL_ROOT_USER_PASSWORD` is only used on first run. Check Obsidian vault for the actual password if `.env` password doesn't work.
- **Cloudflare 525 error** — means origin server isn't responding to Cloudflare. Check if VPS3 is reachable and PeerTube is listening.

### Enable HLS Transcoding

```bash
# 1. GET current config
curl -s http://PEERTUBE:9000/api/v1/config/custom \
  -H "Authorization: Bearer $TOKEN" > config.json

# 2. Modify: set transcoding.resolutions.480p=true,
#    transcoding.webVideos.enabled=true, transcoding.hls.enabled=true
#    transcoding.originalFile.keep=true

# 3. PUT back (requires ALL fields — GET first, modify, PUT)
curl -s -X PUT http://PEERTUBE:9000/api/v1/config/custom \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d @config.json

# 4. Monitor transcoding progress
curl -s http://PEERTUBE:9000/api/v1/jobs?state=active \
  -H "Authorization: Bearer $TOKEN"

# 5. Get HLS playlist URL when done
curl -s http://PEERTUBE:9000/api/v1/videos/$ID \
  -H "Authorization: Bearer $TOKEN" | python3 -c \
  "import json,sys; print(json.load(sys.stdin).get('streamingPlaylists',[{}])[0].get('playlistUrl',''))"
```

### Full Workflow

```
1. Upload video to PeerTube
2. Enable 480p HLS transcoding via API
3. Wait for "new-resolution-to-hls" job to complete (monitor via /api/v1/jobs)
4. Download the fragmented MP4 from PeerTube over HTTP
5. Upload to IPFS: ipfs add frag.mp4 → get CID → ipfs pin add $CID
6. Parse the 480p HLS playlist → extract byte ranges + segment count
7. Build hybrid playlist: seg 0~N (=3 min) → IPFS CID, rest → PeerTube origin
8. Start hybrid proxy serving the modified playlist
9. (Optional) Expose via localhost.run tunnel for public testing
```

### Calculating 3-Minute Cutoff

The PeerTube HLS playlist has `#EXTINF` (duration) + `#EXT-X-BYTERANGE` (offset@length) lines:

```python
segments = [(4.0, "208365@1395"), (4.433, "349257@209760"), ...]
total_time = 0
for i, (dur, br) in enumerate(segments):
    total_time += dur
    if total_time >= 180:  # 3 minutes
        cutoff = i + 1
        break
# segs 0..cutoff → IPFS, rest → PeerTube
```

### Building the Hybrid Playlist Python Logic

```python
output = ['#EXTM3U\n#EXT-X-VERSION:7\n...']  # header
output.append(f'#EXT-X-MAP:URI="{IPFS_GATEWAY}/{CID}",BYTERANGE="1395@0"')
for seg in segments[:cutoff]:
    output.append(f'#EXTINF:{seg.duration},')
    output.append(f'#EXT-X-BYTERANGE:{seg.byterange}')
    output.append(f'{IPFS_GATEWAY}/{CID}')
for seg in segments[cutoff:]:
    output.append(f'#EXTINF:{seg.duration},')
    output.append(f'#EXT-X-BYTERANGE:{seg.byterange}')
    output.append(f'{PEERTUBE}/static/.../{seg.filename}')
output.append('#EXT-X-ENDLIST')
```

### Hybrid Proxy (Python, serve_playlist + proxy_ipfs + proxy_peertube)

A lightweight Python HTTP server that serves the modified playlist and proxies segment requests:

```python
import http.server, urllib.request

class HybridHandler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/hybrid.m3u8":
            self.serve_playlist()
        elif self.path.startswith("/ipfs/"):
            self.proxy_ipfs()
        elif self.path.startswith("/peertube/"):
            self.proxy_peertube()

    def serve_playlist(self):
        with open("/tmp/hybrid_playlist.m3u8") as f:
            content = f.read()
        # Rewrite URLs: Cloudflare → proxy, PeerTube → proxy
        scheme = "https" if "lhr.life" in self.headers.get("Host","") else "http"
        host = self.headers.get("Host", "localhost")
        content = content.replace("https://cloudflare-ipfs.com/ipfs/$CID",
            f"{scheme}://{host}/ipfs/$CID")
        self.send_header("Content-Type", "application/vnd.apple.mpegurl")
        self.send_header("Cache-Control", "no-store, must-revalidate")

    def proxy_ipfs(self):
        req = urllib.request.Request(f"http://127.0.0.1:8082{self.path}")
        if range_h := self.headers.get("Range"):
            req.add_header("Range", range_h)
        with urllib.request.urlopen(req) as resp:
            self.send_response(resp.status)
            for k in ["Content-Type","Content-Length","Content-Range"]:
                if v := resp.headers.get(k): self.send_header(k, v)
            self.end_headers()
            self.wfile.write(resp.read())
```

Run: `python3 hybrid_proxy.py 8877` (background). Segment requests get byte-ranges proxied to either IPFS gateway or PeerTube.

### Public Tunnel (Testing)

```bash
# Expose local proxy via localhost.run
ssh -R 80:localhost:8877 nokey@localhost.run
# → https://xxxx.lhr.life/hybrid.m3u8
```

### Common Pitfalls

- **`#EXT-X-MAP:URI`** must point to the IPFS file for byte-range segments — keep one EXT-X-MAP for IPFS segments; PeerTube segments reuse their own map from origin
- **HTTPS/Localhost mismatch** — generate playlist with https:// when player page is HTTPS (detect `lhr.life` or `X-Forwarded-Proto`)
- **PeerTube config PUT requires ALL fields** — GET /api/v1/config/custom first, modify, PUT back (don't craft from scratch)
- **HLS not created after upload** — enable `transcoding.resolutions.480p` + `transcoding.webVideos.enabled` + `transcoding.hls.enabled` in config
- **SSH to server blocked** — work through HTTP API (port 9000) and set up proxy locally with tunnel
- **IPFS gateway port 8080 taken** (e.g. by Apache) — use different port: `ipfs config Addresses.Gateway "/ip4/0.0.0.0/tcp/8082"`

### HLS Segment Validation

```bash
# Check if fragmented MP4 has both video + audio streams
ffprobe -v quiet -show_streams fragmented.mp4 | grep -E "codec_type|codec_name"
# Expected: codec_name=h264 / codec_type=video
# Expected: codec_name=aac / codec_type=audio
```

## Video Portal with Umami Analytics

See [`references/video-portal-umami.md`](references/video-portal-umami.md) for the combined Loops + USADISK listing page with Umami visit tracking. Auto-refreshed via cron every 15 minutes, served at `/videos/` under the Mastodon domain.

---

## Loops Vue SPA Blank Page / White Screen Debugging

When `loops.privseai.com` shows a completely white (blank) page, the Vue.js SPA failed to initialize. Most common cause: **wrong `APP_URL` in `.env`**, which feeds into `window.appConfig.app.url`, which the axios plugin uses as `baseURL` for ALL API calls.

### Diagnostic Flow

```
1. curl -s https://loops.privseai.com | grep "appConfig"
   → Check window.appConfig.app.url value

2. docker exec loops-app printenv | grep APP_URL
   → Check actual env in the running container

3. Check .env file: grep APP_URL /root/loops-fork/.env
   → If changed, container must be RECREATED (not just restarted)
```

### Fix Sequence

```bash
# 1. Edit .env
sed -i 's|APP_URL=.*|APP_URL=https://loops.privseai.com|' /root/loops-fork/.env

# 2. Recreate container (restart does NOT reload .env!):
cd /root/loops-fork && docker compose up -d loops

# 3. Clear all caches inside container:
docker exec loops-app php artisan config:clear
docker exec loops-app php artisan cache:clear

# 4. Verify:
curl -s https://loops.privseai.com | grep "app.url"
# → Must show the correct domain
```

### Key Insight: `restart` vs `recreate`

| Command | Reloads .env? | Clears config cache? | Effect |
|---------|:-:|:-:|--------|
| `docker compose restart` | ❌ No | ❌ No | Container keeps old env snapshot |
| `docker compose up -d` | ✅ Yes | Depends on AUTORUN | Container re-reads .env file |
| + `config:clear` | N/A | ✅ Yes | Forces fresh `config('app.url')` reads |

After `.env` changes, always `docker compose up -d` (recreate), NOT `restart`.

### Root Cause Chain

```
.env APP_URL=https://api.privseai.com
  → docker env APP_URL=https://api.privseai.com
    → config('app.url') = https://api.privseai.com
      → window.appConfig.app.url = https://api.privseai.com
        → axios baseURL = https://api.privseai.com
          → ALL API calls go to wrong domain
            → Flutter HTML returned instead of JSON
              → Vue app crashes → white screen
```

### Additional Checks

- **SESSION_DOMAIN** — must match the actual domain (`.privseai.com` for the Loops instance)
- **APP_URL consistency** — also affects `Storage::url()` and S3 URL generation
- **Browser JS console** — empty exception messages may indicate Vite chunk load failures; check `transferSize` on JS resources via `performance.getEntriesByType('resource')`

## OG / Twitter Card Meta Verification (Loops Video Embeds)

When Mastodon doesn't show a video player for Loops links, verify the card meta tags.

### The Correct Video URL

**IMPORTANT:** The route `v/{hashId}` uses `hashid()` (e.g., `fFpbgVyx18`), NOT the `vid` field (e.g., `0GNICYjMxJQ`). Using the wrong identifier silently falls back to the SPA welcome page — you'll see generic OG tags instead of video-specific ones.

```bash
# WRONG — returns SPA page, no video metas:
curl https://loops.privseai.com/v/0GNICYjMxJQ

# CORRECT — returns video OG/twitter card page:
curl https://loops.privseai.com/v/fFpbgVyx18
```

### Required Meta Tags (Verified Working)

```html
<meta property="og:type" content="video" />
<meta property="og:image" content="https://...s3.../thumbnail.jpg" />
<meta property="og:video" content="https://...s3.../video.mp4" />
<meta name="twitter:card" content="player" />               <!-- NOT "summary" -->
<meta name="twitter:player" content="https://...s3.../video.mp4" />
<meta name="twitter:player:width" content="1280" />
<meta name="twitter:player:height" content="704" />
```

### Verification Commands

```bash
# 1. Fetch video card page:
curl -s https://loops.privseai.com/v/{HASHID} | grep -E "og:|twitter:"

# 2. Verify asset URLs return 200:
THUMB=$(curl -s https://loops.privseai.com/v/{HASHID} | grep -oP 'og:image.*?content="\K[^"]+')
curl -sI $THUMB | grep "HTTP/.*200"

VIDEO=$(curl -s https://loops.privseai.com/v/{HASHID} | grep -oP 'twitter:player.*?content="\K[^"]+')
curl -sI $VIDEO | grep "HTTP/.*200"
```

### Common Failures

| Symptom | Likely Cause | Fix |
|---------|-------------|-----|
| `og:type` = "website" (not "video") | Using wrong URL — `v/{vid}` instead of `v/{hashid}` | Use `v/{hashid}` (e.g. `v/fFpbgVyx18`, NOT `v/0GNICYjMxJQ`) |
| `twitter:card` ignored / falls back to `summary` | `twitter:card` tag has missing quote: `name="twitter:card content="player"` (missing `"` after `card`) | Fix: `name="twitter:card" content="player"` — close the `name` attribute before `content` |
| OG tags show generic app name only | `$videoData` is null (profile status check failed) | Check `profile.status` = 1 (active) |
| Images/videos return 404 | S3 URL path mismatch | See S3/MinIO section below |
| Mastodon iOS shows card image but video won't play | `twitter:player` points to direct MP4 URL — iOS iframes can't play MP4 | Create a player page, point `twitter:player` there |

### Pitfall: `twitter:card` missing-quote syntax error

In `video.blade.php`, the `twitter:card` tag had a missing closing quote after `card`:
```php
{{-- BROKEN --}}
<meta name="twitter:card content="player" />
{{-- FIXED --}}
<meta name="twitter:card" content="player" />
```
This syntax error silently causes Twitter/Mastodon to ignore the card type and fall back to `summary`. Always check for balanced quotes in meta tags.

## iOS Mastodon Card Player Page

Mastodon on iOS (and Twitter/X on mobile) **cannot play direct MP4 URLs inside `<iframe>` embeds** — AVPlayer requires a proper `<video>` element. When `twitter:player` points to a direct MP4, Mastodon creates an `<iframe src="MP4_URL">` which iOS Safari can't render as playable video.

### Fix: Dedicated SSR Player Page

Replace `twitter:player` with a minimal HTML page that has a native `<video>` tag:

**1. Create `player.blade.php`** (minimal, no Vue, no CSS framework):

```php
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
    <title>{{ $videoTitle }}</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        html, body { width: 100%; height: 100%; background: #000; overflow: hidden; }
        video { width: 100%; height: 100%; object-fit: contain; }
    </style>
</head>
<body>
    <video src="{{ $videoSrc }}" poster="{{ $thumb }}" controls playsinline
           webkit-playsinline preload="metadata"
           style="width:100%;height:100%;object-fit:contain"></video>
    <script>
        var v = document.querySelector('video');
        v.muted = true;
        v.play().catch(function(){});
        document.addEventListener('click', function() { v.muted = false; }, { once: true });
        document.addEventListener('touchstart', function() { v.muted = false; }, { once: true });
    </script>
</body>
</html>
```

Key attributes for iOS:
- `playsinline` / `webkit-playsinline` — prevent fullscreen takeover
- `controls` — show play button
- `preload="metadata"` — don't download entire video
- Muted autoplay + unmute on first tap — satisfies iOS autoplay policy

**2. Create controller method** (in `ObjectController`):

```php
public function showVideoPlayer(Request $request, $hashId)
{
    $id = HashidService::safeDecode($hashId);
    $video = Video::whereStatus(2)->findOrFail($id);

    $s3Base = rtrim(config('filesystems.disks.s3.url'), '/');
    $vidKey = $video->vid_optimized ?: $video->vid;
    if ($vidKey && !str_contains($vidKey, '/') && !str_contains($vidKey, '.')) {
        $vidKey = 'videos/' . $vidKey . '.mp4';
    }
    $videoSrc = $s3Base . '/app/public/' . $vidKey;

    // Thumbnail
    $thumb = $s3Base . '/app/public/videos/' . $video->vid . '.jpg';
    if ($video->thumbnail && str_starts_with($video->thumbnail, 'http')) {
        $thumb = $video->thumbnail;
    } elseif ($video->thumbnail_path) {
        $thumb = $s3Base . '/app/public/' . $video->thumbnail_path;
    }

    $videoTitle = $video->caption
        ? \Illuminate\Support\Str::limit($video->caption, 60)
        : 'Loops Video';

    return view('player', compact('videoSrc', 'thumb', 'videoTitle'));
}
```

**3. Add route** (BEFORE the catch-all):

```php
Route::get('p/{hashId}', [ObjectController::class, 'showVideoPlayer']);
```

**4. Update `video.blade.php`** — change `twitter:player` from direct MP4 to player page:

```php
{{-- BEFORE: direct MP4 (doesn't play on iOS Mastodon) --}}
<meta name="twitter:player" content="{{ $videoCdnUrl }}" />

{{-- AFTER: player page with <video> tag --}}
<meta name="twitter:player" content="{{ url('/p/' . ($videoData['hid'] ?? '')) }}" />
```

**5. Clear caches & restart:**

```bash
docker exec loops-app php artisan route:clear
docker exec loops-app php artisan route:cache
docker exec loops-app php artisan cache:clear
```

### How Mastodon Consumes It

Mastodon fetches the video page (`/v/{hashid}`), reads `twitter:player` pointing to `/p/{hashid}`, creates an iframe to the player page. The player page has a native `<video>` element that iOS AVPlayer can handle. The autoplay (muted) + tap-to-unmute pattern satisfies iOS's autoplay restrictions.

### Verification

```bash
# 1. Check video page has correct twitter:player URL
curl -s https://loops.privseai.com/v/fFpbgVyx18 | grep "twitter:player"
# → content="https://loops.privseai.com/p/fFpbgVyx18"

# 2. Check player page renders <video> tag
curl -s https://loops.privseai.com/p/fFpbgVyx18 | grep "<video"
# → <video src="..." poster="..." controls playsinline ...

# 3. Verify Mastodon card type is "video"
curl -s https://social.privseai.com/api/v1/statuses/{id} \
  -H "Authorization: Bearer ..." | python3 -c "import json,sys; d=json.load(sys.stdin)['card']; print(d['type'], d['html'][:100])"
# → video <iframe src="https://loops.privseai.com/p/fFpbgVyx18"...
```

## S3/MinIO URL Path Troubleshooting

When videos fail to play (404 or broken), the most common cause is an **S3 URL path mismatch** — the generated URL in the API response doesn't match where the file actually lives in the bucket.

### Diagnostic Flow

```
1. Get a video ID from the API (e.g., /api/web/feed)
2. Extract media.src_url from the response
3. curl -s -o /dev/null -w "%{http_code}" <src_url>
4. If 404 → list the S3 bucket to find the actual file location
5. Compare DB `vid` column with the actual S3 key path
6. Verify AWS_URL matches the bucket structure
```

### Root Cause Patterns

| Pattern | DB `vid` value | File in S3 bucket | Fix |
|---------|---------------|-------------------|-----|
| Short imported ID | `g8NbPZta6MI` | `app/public/videos/g8NbPZta6MI.mp4` | Normalize in VideoService: prepend `videos/`, append `.mp4` |
| Full upload path | `videos/.../.../x.mp4` | `app/public/videos/.../.../x.mp4` | Add `app/public` to AWS_URL |
| Both at once | Mixed | Mixed | Both fixes needed simultaneously |

### Fix Steps

1. **Update `AWS_URL`** in `.env` / Docker environment to include the storage root:
   ```
   AWS_URL=https://your.domain/s3/loops/app/public     # if files at app/public/...
   ```

2. **Normalize short vids** in `VideoService::getMediaData()`:
   ```php
   $normalizeKey = function ($key) {
       if ($key && !str_contains($key, '/') && !str_contains($key, '.')) {
           return 'videos/' . $key . '.mp4';
       }
       return $key;
   };
   $mediaUrl = Storage::disk('s3')->url($normalizeKey($vidKey));
   ```

3. **Restart Docker containers** — Docker Compose `env_file: .env` resolves at START time:
   ```bash
   cd /path/to/docker-compose.yml && docker compose up -d
   ```

4. **Clear Laravel config cache** inside the container:
   ```bash
   docker exec <container> php artisan config:clear
   docker exec <container> php artisan cache:clear
   ```

### Verification

```bash
curl -s /api/web/feed | python3 -c "import json,sys; print(json.load(sys.stdin)['data'][0]['media']['src_url'])"
curl -s -o /dev/null -w "%{http_code}" <src_url>
```

### Docker Env Pitfalls

- **Docker .env changes don't take effect until restart** — Even though the host's `.env` file is edited, Docker Compose `env_file: .env` reads the file at container START time. The running container has its own env var snapshot. After changing `.env`, always run `docker compose up -d` to recreate containers. Check live value: `docker exec <container> env | grep AWS_URL`.
- **Laravel config cache persists old values** — `AUTORUN_LARAVEL_CONFIG_CACHE=true` bakes ALL config values into `bootstrap/cache/config.php` at startup. `config()` calls return cached values until `config:clear` runs. Delete the config cache file or mount it as a bind volume for easy cleanup during debugging.

## S3/MinIO Management from PHP Web Apps

Loops stores videos in MinIO S3 (port 9000). When PHP-FPM (`www-data`) needs to read/write/delete S3 files, **do NOT rely on s3fs FUSE** — it has fundamental issues:

### s3fs Pitfalls

| Issue | Symptom | Root Cause |
|-------|---------|-----------|
| `realpath()` fails | `deleted_count: 0` even though file exists | `realpath(full_file_path)` returns `false` on deep s3fs paths |
| `unlink()` returns "Is a directory" | File won't delete from PHP | Some S3 objects appear as directories in s3fs (objects with child prefixes) |
| Permission denied | `is_file()` returns `false` for www-data | `#user_allow_other` must be uncommented in `/etc/fuse.conf` |
| Permission denied | Can't write as www-data | s3fs needs `-o umask=000 -o uid=$UID -o gid=$GID` |

### PHP → Python Bridge Pitfalls

| Pitfall | Symptom | Fix |
|---------|---------|-----|
| **Double slash in S3 key** | `deleted_count: 0` even though boto3 succeeds | `$s3prefix` from `str_replace()` already has trailing `/`; append filename with `ltrim($fname, '/')`, NOT `'/' . ltrim(...)` |
| **Python script permissions** | `shell_exec()` returns NULL | `chmod 755 script.py` — www-data needs execute permission |
| **Script path escape** | Injection risk | Always use `escapeshellcmd()` + `escapeshellarg()` |
| **script not found** | `Permission denied` from `sh` | Use absolute path to script; verify with `sudo -u www-data php -r 'shell_exec(...)'` |

### Dynamic S3 Prefix Derivation

When the S3 prefix can change (e.g., different storage scopes), derive it from the mount path:

```php
$dir = '/mnt/loops-s3/app/public/videos/';
$s3prefix = ltrim(str_replace('/mnt/loops-s3/', '', $dir), '/');
// Result: "app/public/videos/"
```

Then construct the key: `$s3key = $s3prefix . ltrim($fname, '/');`

### Fix: Direct S3 API via Python boto3

For reliable S3 operations from PHP web apps, bypass s3fs and use Python boto3 directly:

```python
import boto3
client = boto3.client(
    's3',
    endpoint_url='http://127.0.0.1:9000',
    aws_access_key_id='...',
    aws_secret_access_key='...',
    region_name='us-east-1',
    config=boto3.session.Config(signature_version='s3v4')
)
client.delete_object(Bucket='loops', Key=key)
```

**PHP → Python bridge pattern:**
```php
$cmd = escapeshellcmd("/path/to/s3_delete.py") . " " . escapeshellarg($s3key);
$output = shell_exec($cmd);
$result = json_decode($output, true);
```

Script must be `chmod 755` for www-data execution.

### s3fs Mount Fix

```bash
sed -i 's/^#user_allow_other$/user_allow_other/' /etc/fuse.conf
umount /mnt/loops-s3
s3fs loops /mnt/loops-s3 \
  -o url=http://127.0.0.1:9000 \
  -o use_path_request_style \
  -o allow_other \
  -o umask=000 \
  -o uid=$(id -u www-data) \
  -o gid=$(id -g www-data)
```

### Manually Adding a Video to Loops Feed

To make an uploaded video appear on `loops.privseai.com`:

**Step 1 — Place files in S3 at the correct path:**
```bash
# Video file
mc cp upload.mp4 localminio/loops/app/public/videos/{VID}.mp4

# Thumbnail (first frame)
ffmpeg -i upload.mp4 -vframes 1 -q:v 2 thumbnail.jpg -y
mc cp thumbnail.jpg localminio/loops/app/public/videos/{VID}.jpg
```

The S3 key must match `app/public/videos/{VID}.mp4` — `VideoService::getMediaData()` normalizes short `vid` values (no `/` or `.`) by prepending `videos/` and appending `.mp4`.

**Step 2 — Insert DB record (`status = 2` is required):**
```sql
INSERT INTO videos 
  (profile_id, vid, status, visibility, duration, size_kb, caption, is_local, 
   has_thumb, has_processed, is_approved, has_audio, created_at, updated_at, 
   processing_status, thumbnail_path)
VALUES 
  (280817193543094273, '{VID}', 2, 1, {duration_sec}, {size_kb}, '#shorts #korea', 1,
   1, 1, 1, 1, NOW(), NOW(), 
   'finished', 'videos/{VID}.jpg');
```

**Critical fields for FeedService::getPublicVideoFeed():**
- `status = 2` (published) — scope `published()` requires status 2
- `is_sensitive = false` (default)
- `is_local = true`
- `created_at` within last 93 days

**Step 3 — Clear cache (inside Docker):**
```bash
docker exec loops-app php artisan cache:clear
```

The video will appear on the homepage sorted by likes descending (new videos start with 0 likes, so they appear at the bottom).

**Pitfall:** The `vid` must match the S3 filename without extension. If `vid = 'g8NbPZta6MI'`, the file must be at `app/public/videos/g8NbPZta6MI.mp4`. The `VideoService::getMediaData()` `$normalizeKey` function converts short vids to `videos/{vid}.mp4`.

### Full Video Deletion Workflow

Deleting videos from Loops requires **two separate steps** — S3 storage + database:

```bash
# 1. Delete files from S3
mc rm --recursive --force localminio/loops/app/public/videos/

# 2. Delete records from MySQL DB
docker exec loops-db mysql -uloops_admin -ploops_admin_pass loops_server -e "
  DELETE FROM video_likes;
  DELETE FROM video_reposts;
  DELETE FROM video_bookmarks;
  DELETE FROM video_hashtags;
  DELETE FROM video_caption_edits;
  DELETE FROM comments;
  DELETE FROM comment_likes;
  DELETE FROM comment_replies;
  DELETE FROM comment_reply_likes;
  DELETE FROM comment_reposts;
  DELETE FROM comment_reply_reposts;
  DELETE FROM video_sounds;
  DELETE FROM video_topics;
  DELETE FROM videos;
"
```

## Automated Upload Pipeline (PHP → Python Bridge)

For uploading videos via a web form that automatically appear on the Loops feed, build a PHP → Python bridge pipeline:

### Architecture

```
Web Upload (server.php)
    │ move_uploaded_file → /mnt/loops-s3/app/public/videos/{VID}.mp4
    ▼
Python Script (loops_upload.py)
    ├── 1. Copy video to /tmp (s3fs has read issues with ffmpeg)
    ├── 2. ffprobe → duration, size, resolution
    ├── 3. ffmpeg → thumbnail (first frame, 720x1280 crop)
    ├── 4. boto3 → upload thumbnail to S3
    └── 5. docker exec → INSERT INTO videos (status=2)
```

### PHP → Python Bridge Pattern

```php
$uploadDir = '/mnt/loops-s3/app/public/videos/';
$vid = substr(str_shuffle('abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'), 0, 11);
$destPath = $uploadDir . $vid . '.' . $ext;

if (move_uploaded_file($file['tmp_name'], $destPath)) {
    $cmd = escapeshellcmd('/path/to/loops_upload.py') . ' ' .
           escapeshellarg($destPath) . ' ' .
           escapeshellarg($originalName);
    $output = shell_exec($cmd);
    $result = $output ? json_decode($output, true) : null;
}
```

### Critical Requirements

| Requirement | Reason | Implementation |
|-------------|--------|---------------|
| **Copy video to /tmp before ffmpeg** | s3fs FUSE causes ffmpeg exit code 251 on direct reads | `shutil.copy2(s3_filepath, tmp_video)` before `ffprobe`/`ffmpeg` |
| **www-data in docker group** | PHP-FPM runs as www-data, needs `docker exec` for MySQL writes | `usermod -aG docker www-data` |
| **Script executable by www-data** | PHP's `shell_exec` needs execute permission | `chmod 755 /path/to/script.py` |
| **`status = 2` in DB** | `FeedService::getPublicVideoFeed()` requires published status | Set `status = 2` in INSERT |
| **Thumbnail at correct S3 path** | `getMediaData()` constructs URL from `thumbnail_path` | Set `thumbnail_path = 'videos/{VID}.jpg'` |

### Pitfalls

- **s3fs + ffmpeg read issue**: ffmpeg returns exit code 251 when reading from s3fs. Always copy to `/tmp` first.
- **Double slash in S3 key**: Derive prefix with `ltrim(str_replace('/mnt/loops-s3/', '', $dir), '/')` and append filename with `ltrim($fname, '/')`.
- **`/tmp/loops_upload/` ownership**: If owned by root, www-data can't write. Create as www-data or `os.chmod(0o777)` with `os.access()` check.
- **Docker compose env changes**: After `.env` updates, `docker compose up -d` recreates containers with new env; `restart` does NOT reload `.env`.
- **Lost S3 bucket after rustfs restart**: RustFS may lose the `loops` bucket. Recreate with `mc mb localminio/loops` and re-upload files.

## S3/MinIO URL Path Troubleshooting

| DB `vid` column | Actual S3 key |
|----------------|---------------|
| `g8NbPZta6MI` (short) | `app/public/videos/g8NbPZta6MI.mp4` |
| Full upload path | `app/public/videos/import/video.mp4` |

The S3 storage path prefix is always `app/public/` relative to the bucket root.

## Fork & Deployment (koraussie7/loops-server)

The Loops fork is at **`github.com/koraussie7/loops-server`** (AGPL-3.0).  
Local clone: **`/root/loops-fork/`** on the 225 server (privseai/Caddy).

### Loops Current Deployment (225 server: 185.55.243.225)

**Migrated from 110 server on 2026-05-27.** See `references/loops-110-to-225-migration.md`.

| Container | Image | Port | Purpose |
|-----------|-------|------|---------|
| loops-app | loops-fork-loops | 225→8080 | Main Laravel app |
| loops-db | mysql:9 | 3306 | Metadata |
| loops-redis | redis/redis-stack-server:7.4.0 | 6379 | Cache/queue |
| loops-scheduler | loops-fork-scheduler | — | Cron jobs |
| loops-horizon | loops-fork-horizon | — | Queue worker |

**Volumes:** `/root/loops-fork/storage:/var/www/html/storage:rw` — video files at S3 (RustFS port 9000)
**Config:** `.env` at `/root/loops-fork/.env` (env_file in docker-compose). `APP_URL=https://loops.privseai.com`
**Storage:** S3 (RustFS/MinIO at `http://127.0.0.1:9000`). `FILESYSTEM_DISK=s3` in `.env`.
**Caddy route:** `handle_path /loops/* { reverse_proxy localhost:225 }` (in Caddyfile.part)
**Healthcheck:** `curl http://127.0.0.1:225/healthcheck` or `https://privseai.com/loops/healthcheck`

### HLS Modification (committed)

Commit `d71e819f` to `koraussie7/loops-server` (push: `cd /root/loops-fork && git push origin main`):

**`VideoOptimizeJob.php`** — After 720p MP4, generates HLS: `.m3u8` playlist + `.ts` segments via `FFMpeg::exportForHLS()` with `-hls_time 6`. Sets `has_hls = true`. Non-fatal on failure.

`VideoResource.php` already constructs HLS URL: `if ($this->has_hls) { $res['media']['hls'] = $mediaUrl.'.m3u8'; }`

### Flutter Integration

Feed: `https://privseai.com` → Caddy → local backend. The old feed endpoint `https://muhantube.com/loops/feed` is **dead** (returns 200 with plain text, not JSON). See pitfall below.

Upload timeout: 120s. Upload: `POST /loops/upload` with `{video: base64, caption: string}`.

### Deployment Flow (225 server)

#### Option A — Full Docker Rebuild (for any code change)

1. Edit `/root/loops-fork/`, commit & push to GitHub
2. On 225: pull fork, rebuild Docker, restart
3. Caddy reload: `caddy reload --config /etc/caddy/Caddyfile`

#### Option C — Volume Mount for Build Assets (recommended for dev)

Instead of `docker cp` after every build (which doesn't survive container restart), mount the build directory as a host volume in `docker-compose.yml`:

```yaml
services:
  loops:
    volumes:
      - /root/loops-fork/public/build:/var/www/html/public/build
      # ... existing volumes (storage, bootstrap/cache)
```

Then any `npm run build` on the host is immediately picked up. Just restart the container:
```bash
cd /root/loops-fork && npm run build && docker restart loops-app
```

**Use case:** Frontend-only development where you iterate rapidly on Vue/CSS changes.
**⚠️ Only for frontend changes.** PHP/backend changes still need Option A.

For frontend-only changes (Vue components, CSS, JS), deploy without rebuilding Docker:

```bash
# 1. Build Vite assets on the host (Node.js v24+ must be available)
cd /root/loops-fork && npm run build

# 2. Copy built assets into the running container
docker cp /root/loops-fork/public/build/. loops-app:/var/www/html/public/build/

# 3. Restart container (clears opcache/views caches)
docker restart loops-app
```

**Use case:** TikTok-style layout conversions, component modifications, CSS tweaks, route changes.
**Time savings:** ~15s vs ~5min for full Docker rebuild.
**⚠️ Only for frontend changes.** PHP/backend changes (routes, controllers, configs) still need Option A.

## TikTok-Style Layout Conversion (Loops)

Two approaches depending on how pervasive the sidebar/nav should be.

### Approach A — Per-Page Layout Replacement (lightweight)

Replace only the feed pages with a new `TikTokLayout.vue`. Best when only the feed/video pages need the sidebar.

| File | Change |
|------|--------|
| `resources/js/layouts/TikTokLayout.vue` | **Create** — full-screen 100dvh, sidebar + overlay bottom nav (64px, `backdrop-filter: blur`) |
| `resources/js/pages/index.vue` | Replace `FeedLayout` → `TikTokLayout` |
| `resources/js/pages/explore.vue` | Replace grid layout → `SnapScrollFeed` + `TikTokLayout` |
| `resources/js/pages/feed/for-you.vue` | Replace `FeedLayout` → `TikTokLayout` |
| `resources/js/pages/feed/following.vue` | Replace `FeedLayout` → `TikTokLayout` |
| `resources/js/app.js` | Register `TikTokLayout` component |
| `SnapScrollFeed.vue` | Remove `mobile-navbar-padding` class (nav is overlay, not spacer) |

### Approach B — Global Sidebar via App.vue (recommended for full TikTok experience)

Modify `App.vue` (the root Vue component) to include the sidebar `<aside>` element globally. This way **every page** gets the sidebar automatically without per-page layout changes.

**Key architecture:**

```vue
<!-- App.vue — global sidebar -->
<template>
  <div class="min-h-screen bg-white dark:bg-slate-950">
    <!-- Desktop Sidebar (conditionally hidden on admin/auth pages) -->
    <aside v-if="showGlobalSidebar && !isMobileView" class="fixed left-0 top-0 h-full z-40 global-tiktok-sidebar">
      <router-link to="/"><img src="/nav-logo-80.webp" width="36" /></router-link>
      <nav>
        <router-link to="/"><i class="bx bx-home"></i><span>Home</span></router-link>
        <router-link to="/explore"><i class="bx bx-compass"></i><span>Explore</span></router-link>
        <!-- ... more nav items ... -->
      </nav>
    </aside>

    <!-- Content area (offset by sidebar width) -->
    <div :class="showGlobalSidebar && !isMobileView ? 'ml-[72px] w-[calc(100%-72px)]' : 'w-full'">
      <router-view v-slot="{ Component }">
        <Suspense><component :is="Component" /></Suspense>
      </router-view>
    </div>

    <!-- Mobile Bottom Nav -->
    <nav v-if="showGlobalSidebar && isMobileView" class="fixed bottom-0 left-0 right-0 z-50 ...">
      <!-- nav items -->
    </nav>
  </div>
</template>
```

```vue
<script setup>
const showGlobalSidebar = computed(() => {
  const path = route.path
  if (path.startsWith('/admin')) return false
  if (path.startsWith('/login') || path.startsWith('/register') || path.startsWith('/auth/')) return false
  return true
})
</script>
```

**Benefits over Approach A:**
- All pages (profile, search, notifications, tag, sounds, etc.) get the sidebar without modifying each page
- Sidebar hidden on admin/auth pages via `showGlobalSidebar` computed property
- Mobile bottom nav is global and consistent
- `TikTokLayout.vue` can be simplified to a bare wrapper (no sidebar) for feed pages

**Frontend-only deploy** (no Docker rebuild needed):
```bash
cd /root/loops-fork && npm run build

# Option 1: docker cp into running container
docker cp /root/loops-fork/public/build/. loops-app:/var/www/html/public/build/
docker cp /root/loops-fork/public/build/manifest.json loops-app:/var/www/html/public/build/manifest.json

# Option 2: mount public/build as a host volume (persistent across restarts)
# In docker-compose.yml, add:
# volumes:
#   - /root/loops-fork/public/build:/var/www/html/public/build
```

**Sidebar nav item pattern** (BoxIcons + text label):
```html
<router-link to="/explore" class="tiktok-nav-icon"
  :class="isActive('/explore') ? 'text-white' : 'text-white/60'">
  <div class="flex flex-col items-center gap-0.5">
    <i class="text-2xl" :class="isActive('/explore') ? 'bx bxs-compass' : 'bx bx-compass'"></i>
    <span class="text-[10px] font-medium">Explore</span>
  </div>
</router-link>
```

**CSS for the sidebar:**
```css
.global-tiktok-sidebar {
    width: 72px;
    background: rgba(0, 0, 0, 0.9);
    border-right: 1px solid rgba(255, 255, 255, 0.08);
    display: flex;
    flex-direction: column;
    align-items: center;
}
.tiktok-nav-icon {
    width: 64px;
    padding: 8px 0;
    border-radius: 12px;
    transition: all 0.2s ease;
}
.tiktok-nav-icon:hover { background: rgba(255, 255, 255, 0.1); }
```

**Known issues:**
- Existing layouts (`MainLayout`, `FeedLayout`, `TikTokLayout`) that previously had their own sidebar or nav need cleanup to avoid double-nav — strip the sidebar from those layouts and let App.vue handle it globally.
- Empty feed on first load → check Passport keys: `php artisan passport:keys --force`
- Blank page after `docker cp` → `docker restart loops-app` or use volume mount (Option 2)

### Extended Pattern: External Links in Sidebar + Mobile Nav

Add an external site (e.g., e-commerce store) to both the desktop sidebar and mobile bottom nav using `<a>` tags (not `<router-link>`):

**Desktop sidebar — between Search and divider:**
```html
<a href="https://k-store.privseai.com" target="_blank" class="tiktok-nav-icon">
  <div class="flex flex-col items-center gap-0.5">
    <svg class="w-5 h-5 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
        d="M3 9a2 2 0 012-2h.93a2 2 0 001.664-.89l.812-1.22A2 2 0 0110.07 4h3.86a2 2 0 011.664.89l.812 1.22A2 2 0 0018.07 7H19a2 2 0 012 2v9a2 2 0 01-2 2H5a2 2 0 01-2-2V9z" />
      <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
        d="M15 13a3 3 0 11-6 0 3 3 0 016 0z" />
    </svg>
    <span class="text-[10px] font-medium">찍고팔고</span>
  </div>
</a>
```

**Mobile bottom nav — between Upload and Notifications:**
```html
<a href="https://k-store.privseai.com" target="_blank"
   class="flex flex-col items-center justify-center flex-1 h-full relative">
  <div class="w-10 h-10 rounded-full bg-gradient-to-br from-purple-500 to-pink-500
              flex items-center justify-center shadow-lg">
    <svg class="w-5 h-5 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <!-- camera icon paths -->
    </svg>
  </div>
</a>
```

**Key differences from `<router-link>`:**
- Uses `<a href="..." target="_blank">` — opens in new tab
- Camera icon via inline SVG (not BoxIcons, which has no camera icon)
- Gradient background (purple to pink) for visual distinction on mobile

## SwarmCloud/CDNBye P2P CDN Integration

> ⚠️ **API Update (June 2026):** The correct SDK is `@swarmcloud/hls` v2.18, NOT `@swarmcloud/media`. See [`references/swarmcloud-hls-sdk-v2-api.md`](references/swarmcloud-hls-sdk-v2-api.md) for the verified correct API (`P2PEngineHls` class, `p2p-engine.min.js` CDN URL, Clappr plugin, and P2P stats). The old docs below referencing `HlsjsP2PEngine`, `injectMixin`, and `@swarmcloud/media` are for v1/v0.x and may not work with current releases.

To offload CDN bandwidth via WebRTC peer-to-peer. Two integration paths depending on video delivery format:

### HLS Streams (hls.js-based players)

```bash
npm install @swarmcloud/hls
```

```js
import { HlsjsP2PEngine } from '@swarmcloud/hls'
const HlsWithP2P = HlsjsP2PEngine.injectMixin(Hls)
const hls = new HlsWithP2P({
    p2p: { core: { /* token from swarmcloud.net */ } }
})
```

### MP4/MP3 Direct Files (video.js / direct `<video>` — Service Worker approach)

Loops serves videos as direct MP4 files. For these, use `@swarmcloud/media` with a Service Worker:

```bash
npm install @swarmcloud/media
```

**Step 1 — Create Service Worker** at `public/sw.js`:
```js
// ── SwarmCloud P2P Media Proxy Service Worker ──
self.importScripts('https://cdn.jsdelivr.net/npm/@swarmcloud/media/media-proxy.js');
```

**Step 2 — Register SW** in `welcome.blade.php` (or equivalent entry template):
```html
<script>
if ('serviceWorker' in navigator) {
    navigator.serviceWorker.register('/sw.js');
}
</script>
```

**Step 3 — Proxy video URLs in VideoPlayer** (Laravel/Vue or any frontend):
```js
import P2PEngineMedia from '@swarmcloud/media'

let p2pUrl = originalVideoUrl
try {
    const engine = new P2PEngineMedia({
        // token: '...',  // Register at https://oms.cdnbye.com for production
        // swFile: '/sw.js'
    })
    const proxied = await engine.getProxiedUrl(originalVideoUrl)
    if (proxied) p2pUrl = proxied
} catch (e) {
    console.warn('SwarmCloud P2P init failed, using direct URL:', e)
}
```

**Step 4 — Set proxied URL as video source** (after video.js or native player init):
```js
player.src({ src: p2pUrl, type: 'video/mp4' })
```

**CORS requirements** — Add to the video-serve endpoint:
```
Access-Control-Allow-Methods: GET, OPTIONS
Access-Control-Allow-Headers: Range
```

Without CORS headers, the Service Worker cannot intercept Range requests needed for P2P.

## Video Player Migration: video.js → @clappr/player

### When to Migrate

| video.js | @clappr/player | Benefit |
|---------|----------------|---------|
| ~130KB bundle | ~60KB | Smaller payload |
| HLS via plugin | Native hls.js support | Better adaptive streaming |
| Complex CSS setup | Minimal CSS (bundled in JS for v0.11+) | Less style conflicts |
| `player.src()` API | `source:` on init | Simpler initialization |

### Basic Migration Pattern

**Step 1 — Install:**
```bash
npm uninstall video.js @types/video.js
npm install @clappr/player
```

**Step 2 — Replace imports (Vue):**
```diff
-import videojs from 'video.js'
-import 'video.js/dist/video-js.css'
+import Clappr from '@clappr/player'
```

**Step 3 — Replace `<video>` element with `<div>` container:**
```diff
-<video ref="videoRef" class="video-js ..."></video>
+<div ref="playerContainer" class="clappr-wrapper"></div>
```

**Step 4 — Replace initialization:**

```js
// BEFORE (video.js):
player = videojs(videoRef.value, { controls: false, autoplay: false, preload: 'auto', loop: true, fluid: true, muted: true })
player.on('ready', () => { player.src({ src: p2pUrl, type: 'video/mp4' }) })
player.on('loadedmetadata', () => { const el = player.tech({IWillNotUseThisInPlugins:true}).el(); videoWidth.value = el.videoWidth })

// AFTER (Clappr.js):
player = new Clappr.Player({ source: p2pUrl, parentId: playerContainer.value, width: '100%', height: '100%', autoPlay: false, mute: true, loop: true })
player.on('ready', () => { playerReady.value = true })
player.on('container:loadedmetadata', () => { const el = player.el().querySelector('video'); videoWidth.value = el.videoWidth })
```

### API Method Mapping

| video.js | @clappr/player | Notes |
|---------|----------------|-------|
| `player.play()` | `player.play()` | Same |
| `player.pause()` | `player.pause()` | Same |
| `player.paused()` | `player.isPlaying()` | Inverted |
| `player.muted(bool)` | `player.mute()` / `player.unmute()` | No boolean param |
| `player.dispose()` | `player.destroy()` | Cleanup |
| `player.load()` | Not needed | Clappr loads on init |
| `player.one(event, fn)` | `player.on(event, fn)` | No one-time listener |

### Event Mapping

| video.js event | Clappr event | Notes |
|---------------|-------------|-------|
| `ready` | `ready` | Same |
| `play` / `pause` | `play` / `pause` | Same |
| `error` | `error` | Same |
| `loadedmetadata` | `container:loadedmetadata` | Prefix with `container:` |
| `timeupdate` | `container:timeupdate` | Prefix with `container:` |
| `ended` | `container:end` | Prefix |
| `waiting` | `container:waiting` | Prefix |
| `canplay` | `container:canplay` | Prefix |

### 🔴 Pitfalls

1. **No CSS import for @clappr/player v0.11+** — The package does NOT include a CSS file. Remove any `import '@clappr/player/dist/clappr.min.css'` or Vite will fail with `Rollup failed to resolve import`. Player UI styling is bundled in JS.

2. **`parentId` accepts DOM element, not CSS selector** — Passing a Vue template ref (`playerContainer.value`) works directly. No need to convert to a selector string.

3. **`mute()` has no boolean param** — Unlike video.js's `player.muted(true)`, Clappr uses `player.mute()` and `player.unmute()` as separate methods.

4. **`isPlaying()` is inverted** — `player.isPlaying()` returns `true` when playing. video.js's `player.paused()` returns `true` when paused. Check your conditional logic.

5. **`destroy()` instead of `dispose()`** — Clappr's cleanup method is `player.destroy()`, not `player.dispose()`.

### Clappr.js + SwarmCloud P2P

Both video.js and Clappr.js work identically with SwarmCloud's P2P — the P2P layer operates at the URL level, not the player level:

```js
import P2PEngineMedia from '@swarmcloud/media'
let p2pUrl = originalUrl
try {
    const engine = new P2PEngineMedia({})
    const proxied = await engine.getProxiedUrl(originalUrl)
    if (proxied) p2pUrl = proxied
} catch (e) { console.warn('P2P failed, using direct URL:', e) }

const player = new Clappr.Player({ source: p2pUrl, parentId: container })
```

### Caddy Requirements for SwarmCloud P2P

SwarmCloud P2P requires specific Caddy configuration at the edge:

1. **Service Worker cache policy** — `/sw.js` must be served with `max-age=0, must-revalidate` so the SW can be updated quickly. Without this, nginx's default `max-age=31536000` caches the SW for a year, making P2P updates impossible.

2. **CORS headers** — The P2P engine's Service Worker needs `Access-Control-Allow-Origin: *` to intercept cross-origin Range requests for video files.

3. **Byte-range support** — P2P requests use byte ranges. Ensure `Accept-Ranges: bytes` is passed through.

4. **Cache headers for video files** — Set `max-age=31536000, immutable` for `/storage/*` and other video paths to enable Cloudflare edge caching (reduces origin load even when P2P peers aren't available).

### 🔴 Service Worker Behind Cloudflare

Even after setting `max-age=0` in Caddy, Cloudflare may hold a cached copy with the old `max-age=31536000` TTL. The cached copy persists until manually purged or the TTL naturally expires. **After configuring Caddy for `/sw.js`, immediately purge Cloudflare cache:**

```bash
curl -s -X POST "https://api.cloudflare.com/client/v4/zones/$ZONE_ID/purge_cache" \
  -H "Authorization: Bearer $CF_TOKEN" \
  -H "Content-Type: application/json" \
  --data '{"files":["https://yourdomain.com/sw.js"]}'
```

Without a Cloudflare API token, the cached SW with wrong TTL will persist for the duration of the old max-age (potentially a year).

### 🔴 Caddy header APPENDS to upstream nginx headers

When Caddy reverse-proxies to a Docker container with embedded nginx (like `serversideup/php` images), nginx sets its own `add_header Cache-Control` for static assets. Caddy's `header Cache-Control` then appends a SECOND value instead of replacing it. Result: the browser sees both `max-age=31536000` (from nginx) and `max-age=0` (from Caddy), making SW updates unreliable.

**Fix:** Strip Cache-Control from nginx and let Caddy control it at the edge:

```bash
docker exec <container> sed -i '/add_header Cache-Control/d' /etc/nginx/server-opts.d/performance.conf
docker exec <container> nginx -s reload
```

Make permanent in Dockerfile: `RUN sed -i '/add_header Cache-Control/d' /etc/nginx/server-opts.d/performance.conf`

See `web-server` skill → "Upstream Docker Container Response Header Conflict" for the complete fix pattern.

See `web-server` skill → "Edge/CDN Caching & Header Configuration" for the canonical Caddy CDN block. See also "Upstream Docker Container Response Header Conflict" for resolving header duplication between Caddy and the Loops container's embedded nginx.

### Multi-Engine Player Test Page

When developing or debugging video playback, create a standalone test page at the actual serving URL (e.g., `https://domain/hls-test.html`) so both player functionality AND UI can be tested simultaneously in the real deployment environment.

#### Test Page Features

A comprehensive test page should support:

1. **Multiple player engines** switchable at runtime for comparison:
   - ⚡ hls.js (plain — baseline reference)
   - 🌐 SwarmCloud P2P (CDN SDK)
   - 🎮 Clappr.js (standalone)
   - 🎮 Clappr + SwarmCloud P2P (combined)

2. **Seek testing** — buttons at 10s / 30s / 1m / 2m / 5m / 10m + custom input + progress bar click. Verify forward-seeking works (the main advantage of HLS over MP4).

3. **Engine state indicators** — current engine name, P2P peer count, P2P ratio, play/pause status, buffering status.

4. **Auto-fallback** — SwarmCloud → hls.js → MP4 direct. If the P2P engine fails, the page automatically falls back to the next available engine.

5. **Video library** — list all available HLS and MP4 sources. Click to load. Highlight which ones have HLS (P2P-ready) vs MP4-only.

6. **Debug log** — collapsible panel showing load events, errors, seek timing, and engine switches.

#### Placement

Place the test page at the same domain serving the videos so CORS, Referer, and cookie policies match the production environment. The file goes in the web root alongside the SPA:

```bash
cp hls-test.html /var/www/universe/hls-test.html
```

#### CDN scripts for test page

Load engines from CDN (no build step needed):

```html
<!-- hls.js (plain) -->
<script src="https://cdn.jsdelivr.net/npm/hls.js@latest"></script>

<!-- SwarmCloud P2P HLS -->
<script src="https://cdn.jsdelivr.net/npm/@swarmcloud/hls@latest/dist/swarmcloud-hls.min.js"></script>

<!-- Clappr.js -->
<script src="/static/clappr.min.js"></script>
```

`clappr.min.js` can be served from project `node_modules` — copy to the web root's static directory:

```bash
cp node_modules/clappr/dist/clappr.min.js /var/www/universe/static/clappr.min.js
```

#### Engine Switching Pattern

```js
function switchEngine(engine) {
  destroyPlayer();
  playerContainer.innerHTML = engine.startsWith('clappr')
    ? '<div id="clappr-player"></div>'
    : '<video id="video" controls autoplay muted playsinline></video>';

  if (engine === 'hlsjs') loadHlsjs(url);
  else if (engine === 'swarmcloud') loadSwarmcloud(url);
  else if (engine === 'clappr') loadClappr(url, false);
  else if (engine === 'clappr-p2p') loadClappr(url, true);
}
```

#### SwarmCloud Init with Fallback

```js
function loadSwarmcloud(url) {
  if (typeof SwarmCloudHls !== 'undefined') {
    const hls = new SwarmCloudHls({
      p2pConfig: { debug: true /* token: 'YOUR_TOKEN' */ }
    });
    hls.loadSource(url);
    hls.attachMedia(video);
    hls.on(Hls.Events.ERROR, (ev, data) => {
      if (data.fatal) {
        // Auto-fallback to plain hls.js
        loadHlsjs(url);
      }
    });
  } else {
    // SwarmCloud not loaded — use plain hls.js
    loadHlsjs(url);
  }
}
```

### Token Registration

Production domains need registration at **https://oms.cdnbye.com** to obtain a token for SwarmCloud. Localhost is always whitelisted for testing without a token.

Expected offload: 40–70% during peak. See `swarmcloud.net/docs`.

## Pitfalls

- **Laravel Passport "Invalid key supplied" (LogicException)** — The `api/web/feed` endpoint and any endpoint using `auth('web')` or `auth('api')` guards throws `LogicException: Invalid key supplied` when Passport encryption keys are missing. The Docker image does NOT include these keys. Fix: `docker exec loops-app php artisan passport:keys --force`. This generates `storage/oauth-*.key` files. (These are not in git because `storage/` is in `.gitignore` — they must be regenerated after each fresh deployment or volume wipe.)
- **Horizon Redis DNS resolution failure** — On some Docker hosts, Horizon intermittently fails with `php_network_getaddresses: getaddrinfo for redis failed: Temporary failure in name resolution`. This causes queue jobs (video processing) to silently fail. The container health check passes but Horizon cannot connect to Redis. Moving the Loops stack to a different Docker host or adjusting Docker DNS settings resolves this.
- **`muhantube.com` feed endpoint is dead** — The domain `muhantube.com` returns HTTP 200 with **plain text** `muhantube.com`, not JSON. Any Flutter/Dart code calling `https://muhantube.com/home/feed` or `https://muhantube.com/loops/feed` will get a JSON decode error and return empty data. Replace with `https://privseai.com` (local backend) or remove the dependency entirely.
- **max_video_duration** enforced at upload (default 180s). **post_max_size** >= **upload_max_filesize** (both 100M)
- **nginx** `client_max_body_size` (50m) may need increase
- **S3 not configured** — patch `Storage::disk('s3')` → `Storage::disk('public')` in `VideoService.php` and `VideoResource.php` if deploying without S3. When using S3 (RustFS/MinIO), verify the endpoint is accessible from the container — use `http://<host_ip>:9000` or `http://127.0.0.1:9000` depending on Docker network setup.
- **Flutter base64 upload** doubles bandwidth; consider multipart for production
- HLS conversion CPU-intensive — use queue workers
- P2P needs WebTorrent trackers or signaling server
- Video.js → hls.js loses existing video.js plugins
- Remember to **push fork commit** before rebuilding Docker
- **DB migration between servers** — When moving Loops between Docker hosts: (a) dump DB with `mysqldump --databases loops_server`, (b) copy to target, (c) stop target's existing Loops stack, (d) drop+recreate target's DB, (e) import dump, (f) update `.env` with correct passwords (imported DB preserves old user credentials), (g) verify S3/object storage is accessible from new host, (h) restart stack. The MySQL user password on the volume may differ from what `.env` specifies — test both old and new passwords if the container can't connect.

## Loops IPFS Auto-Upload Integration

Full pipeline: after HLS is generated, a host-side worker uploads the `.m3u8` + `.ts` segments to IPFS and stores the CID. See [`references/loops-ipfs-auto-upload.md`](references/loops-ipfs-auto-upload.md) for the complete architecture, worker script, and pitfalls.

Key architecture: Docker container cannot reach host IPFS daemon → host-side Python worker queries MySQL via `docker exec`, downloads HLS from MinIO, uploads to IPFS, updates DB. Cron: every 5 minutes.

### Frontend Build Troubleshooting

**Missing Vue component on build** — Vite fails with ENOENT when a `.vue` file is imported but doesn't exist:
```
[vite:load-fallback] Could not load /resources/js/components/Profile/ProfilePlaylists.vue
  (imported by resources/js/pages/profile/index.vue): ENOENT
```
→ Create the missing `.vue` component (simple stub with `<template>` + `<script setup>`) or remove the import from the parent file.

**Build directory permission error (EACCES)** — when building as `www-data` inside Docker, the build fails if `public/build/` is owned by `root`:
```
[vite:prepare-out-dir] EACCES, Permission denied: /var/www/html/public/build/assets
```
→ The container's `docker exec` defaults to the `USER` from the Dockerfile (usually `www-data` for PHP images). A previous build or manual operation as `root` leaves root-owned files. Fix:
```bash
# Clean the build directory as root
docker exec -u root <container> rm -rf /var/www/html/public/build

# Then rebuild as the app user
docker exec -u www-data -w /var/www/html <container> npm run build
```

## Pixelfed NSFW Configuration

Pixelfed supports NSFW/sensitive content. Key settings for an adult-content-friendly instance:

### `PF_HIDE_NSFW_ON_PUBLIC_FEEDS` (in .env)
```env
PF_HIDE_NSFW_ON_PUBLIC_FEEDS=false  # Default — NSFW visible on public feeds
```
Keep `false` for adult-friendly operation. NSFW content will appear in public/local/network timelines.

### Other Relevant Settings
```env
OPEN_REGISTRATION=false        # Control who can join
ENFORCE_EMAIL_VERIFICATION=true # Recommended even for adult content
INSTANCE_DISCOVER_PUBLIC=true   # Allow instance discovery
```

### Federation with Mastodon + Loops

All three services use ActivityPub. Domain config (Caddy):
```
pics.privseai.com → reverse_proxy localhost:8088    # Pixelfed
loops.privseai.com → reverse_proxy localhost:225     # Loops
privseai.com → reverse_proxy localhost:3000           # Mastodon (root domain)
```

### Docker Compose Pitfalls

- **vips/ffi PHP extensions** are NOT available for PHP 8.4 via `install-php-extensions`. Remove them from Dockerfile and add `--ignore-platform-req=ext-vips --ignore-platform-req=ext-ffi` to composer install
- **`--no-cache` builds** take 10-15min due to apt + composer + npm
- **`.env` changes** require `docker compose up -d` (recreate), NOT `restart`
- **Port conflicts**: check ports (8088 for Pixelfed, 225 for Loops) before starting
- **Nginx `fastcgi_buffers` syntax error** — The `serversideup/php:8.4-fpm-nginx` image may ship with invalid nginx config: `fastcgi_buffers 88k;` instead of `fastcgi_buffers 8 8k;`. This causes `nginx: [emerg] invalid number of arguments` and the container stays unhealthy. Fix: `sed -i 's/fastcgi_buffers 88k;/fastcgi_buffers 8 8k;/' /etc/nginx/site-opts.d/http.conf && docker restart <container>`. If this is a recurring issue, add the fix to the Dockerfile's RUN commands.
- **`composer install --ignore-platform-req`** — Removing `vips`/`ffi` extensions causes composer to warn about missing required extensions. Add `--ignore-platform-req=ext-vips --ignore-platform-req=ext-ffi` to the `composer install` command in Dockerfile.
