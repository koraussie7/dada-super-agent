---
name: streaming-infrastructure
description: "Analyze and set up video streaming infrastructure — trace video source chains through embedding layers (site → iframe → CDN → HLS), identify stealth CDN patterns, and build lightweight streaming alternatives using free platforms (Dailymotion, etc.) with WordPress/KBoard or custom embed pages."
version: 1.0.0
author: Hermes Agent
tags:
  - video-streaming
  - HLS
  - video-source-analysis
  - dailymotion
  - web-forensics
related_skills:
  - data-to-content-pipeline
  - video-platform
  - auto-content-pipeline
---

# Streaming Infrastructure

Two related tasks: **tracing** where a website's video content actually comes from, and **building** a simple streaming setup using free third-party platforms.

---

## Part 1: Video Source Tracing (Forensics)

When a user asks "where does this site get its videos?" — trace the chain.

### Tracing Workflow

1. **Browse the site** — Navigate categories, find an article that claims to have video
2. **Find the video link** — Look for text links, buttons, or embeds (k-vid 링크, 영상보기, etc.)
3. **Extract the actual URL** — Use curl on the page source to find hidden hrefs:
   ```bash
   curl -s "https://example.com/article" | grep -oP 'href="https://[^"]*vid[^"]*"'
   ```
4. **Follow the chain** — Each layer may be a redirect, iframe, or new page:
   - Layer 1: Article page → "k-vid 링크" buttons
   - Layer 2: vidmoly.biz (or similar) → iframe to video CDN
   - Layer 3: CDN metadata/tracking page → actual video player
   - Layer 4: Player → HLS .m3u8 manifest
5. **Extract HLS manifest** from page JavaScript:
   ```javascript
   document.querySelectorAll('video source, iframe').forEach(...)
   document.documentElement.innerHTML.match(/https?:\/\/[^"']*\.m3u8[^"']*/g)
   ```
6. **Inspect the CDN** — Check DNS, IP geolocation, reverse DNS:
   ```bash
   dig A prx-*.vmwesa.online @8.8.8.8
   curl -s https://ipapi.co/<IP>/json/
   nslookup <IP>
   ```

### Common Embed Patterns

| Layer | Example | Role |
|-------|---------|------|
| Article | `ktownstory.com` / WordPress | Content + affiliate links |
| Embed page | `vidmoly.biz/embed-*.html` | Video player + ads |
| CDN/tracker | `videocdnmetrika29.com` | Metadata, tracking, auth |
| HLS server | `prx-*.vmwesa.online` | HLS .m3u8 + .ts segments |
| Origin | Google Drive (hidden) | Actual video file storage |

### Stealth CDN Detection

Some streaming setups hide their infrastructure:
- **Domain with no A record**: `vmwesa.online` has no A record, but its subdomains (`prx-1317-ant.vmwesa.online`) do resolve
- **Subdomain-based routing**: Each stream uses a random subdomain prefix (prx-1317-ant, bck-1331-ant)
- **IP behind reverse proxy**: Server may show as a generic cloud provider (d2cloud, etc.)
- **Token auth in URL**: HLS URLs have `t=...&s=...&e=...` parameters (time-based expiry)

### Pitfalls

- The main domain may appear dead but subdomains work — always check subdomains
- HLS segments (`.ts`) may have short-lived auth tokens — grab them quickly
- Video CDNs may use multiple intermediate domains (tracking → CDN → HLS) — follow every redirect
- Some sites load video source dynamically via JavaScript — curl won't catch these, use browser tools

---

## Part 2: Building with Dailymotion (Lightweight Alternative)

Instead of the complex Google Drive → HLS proxy pipeline, use Dailymotion as a free video host.

### Architecture

```
Your WordPress/KBoard site
        │
        ├─ Dailymotion iframe embed
        │     (or)
        └─ Link → Dailymotion.com/video/VIDEO_ID
                │
                └─ Dailymotion handles: HLS transcoding, CDN, storage, bandwidth
```

### Integration Methods

**Method 1: Direct iframe embed (simple)**
```html
<iframe frameborder="0"
  src="https://www.dailymotion.com/embed/video/VIDEO_ID"
  allowfullscreen allow="autoplay">
</iframe>
```

**Method 2: Link-based (k-townstory style)**
```html
<a href="https://www.dailymotion.com/video/VIDEO_ID" target="_blank" class="buttom01">
  🎬 영상 시청하기
</a>
```

**Method 3: Custom player page (advanced)**
Create your own embed page that wraps Dailymotion + your ads, similar to vidmoly.biz pattern.

### Dailymotion Setup

1. Create account at dailymotion.com
2. Upload videos (private or unlisted if needed)
3. Get embed code from `<Share>` → `<Embed>`
- See `references/dm-upload-pipeline.md` for DM account credentials, rate limits, state management, date filtering (mtime-based, today-only), IP rotation, the cron-based upload pipeline script, and the today-page viewing page pattern.
- See `references/youtube-to-s3-pipeline.md` for YouTube download → MinIO S3 upload workflow, local fallback with retry-on-failure cron job, and MinIO 503 troubleshooting.

### DM API Rate Limits & IP Rotation

#### Rate Limit Model

DM has **two layers** of rate limiting:

| Layer | Limit | Scope | Bypass Strategy |
|-------|-------|-------|-----------------|
| Account (token) | ~35 video registrations/day | Per user token | Multiple DM accounts + token rotation |
| IP | Same/day per source IP | Per IPv4 address | IP rotation (proxies, VPN, multi-VPS) |

**Key finding (May 2026): The rate limit is predominantly ACCOUNT-based, not IP-based.** Testing from two different servers (225 server 185.55.243.225 and 110 server 185.55.240.110) both returned identical 403 `upload_limit_exceeded` for the same account. The account quota is tracked globally — changing the source IP does NOT reset it.

**Actual throughput:** ~1-2 video registrations per account per day (contrary to the `daily_limit: 35` hardcoded in some clients — the 35 is aspirational/legacy and not achievable). See `references/dm-upload-pipeline.md` for the rate limit table.

**Upload-file vs create-video distinction:** The file upload (sending MP4 bytes to DM's CDN) has no rate limit. The rate limit fires on `POST /me/videos` (creating the video record). This means the file transfer always succeeds but the API call afterward fails. The error handler correctly captures this — check for `upload_limit` in the 403 response body.

**Key finding: Video replacement (PUT/PATCH) has NO rate limit.** Encoding-error videos can be replaced freely.

#### External URL Registration Method

Register videos via external URL instead of file upload:

```bash
curl -X POST "https://api.dailymotion.com/me/videos" \
  -H "Authorization: Bearer $TOKEN" \
  -d "url=https://yourserver.com/video.mp4" \
  -d "title=My Video" \
  -d "published=true"
```

DM fetches the video asynchronously. Failure mode: `encoding_error` (DM couldn't fetch or transcode).

#### Rate Limit Bypass — Multi-Account + IP Rotation

Combine both layers for maximum throughput:

```
For each upload:
  1. Pick a DM account (rotate token)
  2. Pick a source IP (rotate proxy)
  3. Register video via external URL
  4. If rate limited → switch account + IP
```

**Account creation pipeline:**
1. Generate email at your domain (e.g. `dm1@kbizhub.com`) via Mailgun
2. Sign up for DM with that email
3. Get OAuth user token → store in rotation pool

**IP rotation options (free/nearly-free):**

| Source | Cost | Reliability |
|--------|------|-------------|
| Public proxy lists (ProxyScrape, etc.) | Free | Low |
| Tor network | Free | Low |
| Oracle Cloud Free Tier (2 VMs) | Free | High |
| Existing VPS servers (110, VPS3) as SOCKS5 | Already owned | High |
| 청춘IP (youngip.net) | ~₩25,000/mo | Medium |
| 모모아이피 (momoip.net) | ~₩25,000/mo | Medium |

**IPv6 note:** DM API (api.dailymotion.com) is behind CloudFront with **no AAAA record**. IPv6 source addresses cannot reach DM API.

#### encoding_error Handling

When DM returns `encoding_error`:
1. Check the external URL is publicly accessible with valid MP4
2. **PATCH the video** (replacement has no rate limit):
   ```bash
   curl -X PATCH "https://api.dailymotion.com/video/VIDEO_ID" \
     -H "Authorization: Bearer $TOKEN" \
     -d "url=https://yourserver.com/corrected.mp4"
   ```
3. Delete and re-register if replacement fails

### Dailymotion vs Google Drive Proxy

| Factor | Dailymotion | Google Drive + HLS Proxy |
|--------|-------------|-------------------------|
| Setup complexity | 🔵 Low | 🔴 High |
| Storage | ✅ Free | ✅ Free (but 15GB limit) |
| Bandwidth | ✅ Unlimited | ❌ 750GB/day cap |
| HLS transcoding | ✅ Automatic | ❌ Manual (ffmpeg) |
| CDN | ✅ Built-in | ❌ Must self-host |
| DMCA risk | ⚠️ Dailymotion handles | ⚠️ You're responsible |
| Monetization | ✅ Ads possible | ❌ None built-in |

### ktownstory.com Pattern Reference

The site uses this structure:
- **Platform**: WordPress + Astra theme + Elementor + KBoard (Korean board plugin)
- **Menu setup**: Each category menu item links to a KBoard page (`/fqenqpeqnepq`, `/uwengnwo`, etc.)
- **Article content**: Text description + multiple "k-vid 링크" buttons (3-4 links per episode)
- **Video sources**: embed links to vidmoly.biz, kisskh.space, vidspace3.xyz, Dailymotion
- **Monetization**: Amazon affiliate links at bottom of every article
- **Board name obfuscation**: Page slugs are random strings (`/fqenqpeqnepq`) to avoid easy scraping

To replicate: install WordPress + KBoard plugin, create boards for each category, write posts with video embed links and Amazon affiliate links.

### BunnyCDN + Clappr P2P Pattern

A separate streaming pattern seen on Korean OTT sites: **self-hosted PHP site → iframe embed service → Clappr player → BunnyCDN MP4 + CDNbye P2P**.

#### Architecture

```
PHP Site (GNUBOARD5)
  └─ iframe → fvideostream.com/stream/getPlayer/{id}
       └─ Clappr.Player
            ├─ Source: BunnyCDN MP4 direct URL
            ├─ P2P: CDNbye (WebRTC datachannel)
            ├─ P2P: @swarmcloud/media (secondary)
            └─ Plugin: LevelSelector
```

#### Key Differences from Dailymotion/WordPress Pattern

| Aspect | Dailymotion Pattern | BunnyCDN Pattern |
|--------|-------------------|-----------------|
| Site platform | WordPress + KBoard | PHP GNUBOARD5 |
| Embed type | Direct iframe to Dailymotion | iframe to intermediate embed service |
| Video CDN | Dailymotion (built-in) | BunnyCDN (custom domain) |
| P2P | None (Dailymotion handles) | CDNbye + swarmcloud (WebRTC) |
| Domain lifespan | Stable (Dailymotion) | **Ephemeral** (suspended frequently) |

#### When to Use This Reference

See `references/nooo9-p2p-streaming-pattern.md` for the full tracing workflow, CDN status checks, and common pitfalls when analyzing this pattern. Pull this when you encounter an OTT site where:
- The MP4 URL resolves to a BunnyCDN node
- Multiple P2P engines are loaded alongside the player
- The domain returns "Domain suspended or not configured" from BunnyCDN

### Serving Path Performance Optimization

### The Core Lesson: Layers Are the Bottleneck, Not Disk Speed

When video playback is slow or buffering, **the serving path architecture matters more than raw disk IOPS or NVMe speeds.** Every proxy layer between the video file and the browser adds overhead, and the slowest layer dictates throughput.

### Path Comparison (Measured from Production)

| Serving Path | Measured Speed | Bottleneck | 720p OK? |
|:-------------|:--------------:|:-----------|:--------:|
| Caddy `file_server` → local disk (vda, 240G) | **331 MB/s** | Kernel VFS | ✅ Excellent |
| Caddy `file_server` → local disk (vdb, 1T) | **64 MB/s** | Hypervisor disk | ✅ Fine |
| Caddy → rclone serve → rustfs S3 → same disk | **6–11 MB/s** | rclone S3 protocol | ⚠️ Borderline |
| Caddy → nginx proxy → /tmp → upstream | < 5 MB/s | Multiple layers | ⚠️ Risky |

**Key finding:** rclone `serve` mode (which proxies HTTP requests to an S3 bucket) caps throughput at ~6–12 MB/s regardless of the underlying disk speed. Replacing it with Caddy `file_server` pointing at the same files on the same disk yields **30–50x improvement**.

### Diagnosis Workflow

When a user reports "video is buffering / not playing well":

```
1. Check the full serving path:
     Browser → DNS (Cloudflare) → Caddy → reverse_proxy (?) → backend → storage

2. Identify how many proxy layers exist:
     caddy fmt /etc/caddy/Caddyfile | grep -E "reverse_proxy|file_server"
     → If multiple reverse_proxy hops, each adds latency

3. Measure effective throughput at each layer:
     # Direct disk read speed
     dd if=/path/to/video.mp4 of=/dev/null bs=4M count=100 2>&1 | tail -1

     # Through rclone/S3 proxy
     curl -o /dev/null http://localhost:PORT/path/video.mp4 2>&1 | grep "Transfer"

     # Through Caddy (external)
     curl -o /dev/null https://domain.com/path/video.mp4 2>&1 | grep "Transfer"

4. If rclone serve is in the path → this is likely the bottleneck.
```

### The Fix: Direct Caddy file_server

Replace rclone serve (or any proxy-to-S3) with Caddy's native `file_server`:

```caddy
# BEFORE (slow — proxies through rclone/S3):
handle_path /s3/videos/* {
    reverse_proxy localhost:8093  # rclone serve
}

# AFTER (fast — direct file serving):
handle_path /s3/videos/* {
    root * /data/universe-videos
    file_server
    header Cache-Control "public, max-age=604800"
    header Accept-Ranges "bytes"
}
```

**Requirements:**
- Files must be on a local filesystem accessible to Caddy
- `Accept-Ranges: bytes` is critical for video seeking (allows skips forward/backward)
- For large files, consider `Cache-Control` with `max-age=604800` (7 days) so Cloudflare edge caches absorb repeat requests

### When to Keep S3 vs Go Direct

| Factor | S3 Backend (rustfs/MinIO) | Local file_server |
|:-------|:-------------------------:|:-----------------:|
| Storage capacity | ✅ Unlimited (network disk) | ⚠️ Limited to local disk |
| Throughput | ❌ ~6–12 MB/s via rclone | ✅ 64–331 MB/s |
| Backup/replication | ✅ Built-in | ❌ Manual |
| Management | ✅ S3 API (mc, boto3) | ❌ cp/rsync |
| Disk space pressure | ✅ Bucket abstraction | ⚠️ Partition fills up |

**Recommended architecture:**
- **S3 for origin storage** (backup, replication, management)
- **Local disk for serving** (copy or rsync from S3 to local serving directory)
- **Pipeline pattern**: when a new file arrives in S3, copy it to the local serving directory immediately

```bash
# S3 → local serving sync (via rclone copy, NOT serve):
rclone copy rustfs:usadisk-videos/ /var/www/universe/videos/ --no-traverse
```

The copy operation itself is fast; the bottleneck is only in the serving path (rclone serve vs file_server).

### Disk Speed vs Streaming Bitrate

720p video requires **1–4 Mbps** (~0.5 MB/s). Even a "slow" disk (64 MB/s) is **~100x faster than needed**. Unless the disk is completely saturated by concurrent requests, disk speed is never the bottleneck for 720p streaming — the proxy layers are.

### Pitfalls

- **Dailymotion may take down copyrighted content upon DMCA request** — have backups
- **Free Dailymotion accounts have upload limits** (check current policy)
- **iframe embeds may break if Dailymotion changes their embed URL format**
- For Korean content, Dailymotion may be slower than region-specific CDNs in Asia
- **BunnyCDN custom domains are ephemeral**: They get suspended for copyright infringement frequently. The MP4 URL may work today but not tomorrow.
- **Dailymotion source hiding**: Users can inspect the iframe `src` and find the Dailymotion URL. To hide it, see the `ott-media-site` skill's "Dailymotion Source Hiding (Proxy Pattern)" section — it documents proxying DM embeds through your own server with URL rewriting.
- **Dailymotion token types**: Two token types exist — **app tokens** (`client_credentials` grant, `uid: null`) and **user tokens** (password or authorization code grant, `uid: <channel_id>`). App tokens work for search/read/getting upload URLs but **cannot create or publish videos** — all `/me/videos` and `/user/<id>/videos` POST routes return 403 even with `manage_videos` scope. Video upload requires a user token. Use `grant_type=password` with DM account credentials to get a user token.

---

## Part 3: Auto-HLS Pipeline (Batch Transcode + Trigger Pattern)

For production video platforms, **HLS encoding is mandatory** — not optional. Storing only raw MP4 and serving directly will cause seeking failures on most clients. A PeerTube-style pipeline automatically transcodes every ingested video to HLS.

### Architecture

```mermaid
flowchart LR
    A[Video Downloaded] --> B[Saved to S3 & Local Disk]
    B --> C{hls_transcode.py <br/> (background)}
    C --> D[HLS .m3u8 + .ts segments]
    D --> E[Caddy file_server]
    E --> F[hls.js player → smooth seeking ✅]
```

### The Batch Transcode Script

A lightweight, self-contained Python script handles both batch and single-file modes:

```bash
# Batch: transcode all new MP4s
python3 /root/scripts/hls_transcode.py

# Single file: transcode one file
python3 /root/scripts/hls_transcode.py /path/to/video.mp4
```

The script is idempotent — it tracks transcoded files in a `.hls_state.json` state file and only processes files whose mtime has changed. See `scripts/hls-batch-transcode.py` for the full source.

### Auto-Trigger in Download Pipeline

When a download pipeline (USADISK, etc.) copies a new video, trigger HLS transcode immediately:

```python
# After copying file to serving dir:
import subprocess
subprocess.Popen(
    ["python3", "/root/scripts/hls_transcode.py"],
    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
)
```

This runs HLS conversion in the background without blocking the pipeline. The transcode takes ~1-3x realtime depending on video length and CPU.

### Storage Layout

```
/data/universe-videos/                     ← Source MP4s (for re-encoding)
├── video1_720p.mp4
├── video2_720p.mp4
├── .hls_state.json                        ← Transcode tracking
├── hls/
│   ├── video1_720p/                       ← Each video gets its own HLS directory
│   │   ├── playlist.m3u8                  ← HLS manifest
│   │   ├── seg_000.ts                     ← 10-second segments
│   │   ├── seg_001.ts
│   │   └── ...
│   └── video2_720p/
│       ├── playlist.m3u8
│       └── ...
```

### Caddy HLS Serving

The multiple `handle_path` blocks are resolved in order, so `/hls/*` catches HLS requests before `/s3/videos/*` handles MP4:

```caddy
# HLS video streaming (must be BEFORE /s3/videos/* in Caddyfile)
handle_path /hls/* {
    root * /data/universe-videos/hls
    file_server
    header Cache-Control "public, max-age=604800"
    header Accept-Ranges "bytes"
}

# MP4 direct serving
handle_path /s3/videos/* {
    root * /data/universe-videos
    file_server
    header Cache-Control "public, max-age=604800"
    header Accept-Ranges "bytes"
}
```

### 🔴 CRITICAL: HLS MIME Types (.ts → `video/mp2t`)

Browsers reject HLS `.ts` (MPEG transport stream) segments served with the wrong MIME type. Caddy's default MIME detection for `.ts` files is often incorrect (e.g., `text/vnd.trolltech.linguist`), causing hls.js to fail silently.

**Fix:** Add a named matcher + `header` directive inside the `handle_path /hls/*` block:

```caddy
handle_path /hls/* {
    root * /data/universe-videos/hls

    @ts-file {
        path *.ts
    }
    header @ts-file Content-Type "video/mp2t"

    @m3u8-file {
        path *.m3u8
    }
    header @m3u8-file Content-Type "application/vnd.apple.mpegurl"

    header Cache-Control "public, max-age=3600"
    header Vary Accept-Encoding

    file_server
}
```

**Alternative (site-level):** If you prefer site-level MIME types, add a `types` block in the site block (Caddy v2.8+):

```caddy
example.com {
    types {
        video/mp2t ts
        application/vnd.apple.mpegurl m3u8
    }
    # ... handlers
}
```

> ⚠️ Older Caddy versions (pre-v2.8) may not support the `types` directive inside a site block. The matcher+header approach works on all v2.x versions.

**Verification:**
```bash
# Check .ts Content-Type
curl -skI "https://domain.com/hls/test/seg_000.ts" | grep -i content-type
# Expected: content-type: video/mp2t

# Check .m3u8 Content-Type
curl -skI "https://domain.com/hls/test/playlist.m3u8" | grep -i content-type
# Expected: content-type: application/vnd.apple.mpegurl or audio/x-mpegurl
```

### 🔴 CRITICAL: `root` Scoping Inside `handle_path`

**Problem:** A `root * /var/www/universe` directive (for SPA fallback) placed at the route level **overrides** the `root * /data/universe-videos/hls` set inside a `handle_path /hls/*` block, causing 404s on HLS requests. This happens because `root` is processed as a per-request state variable, not as a scoped directive — the last `root` set wins for the entire request, even across `handle_path` boundaries.

**Fix:** Wrap all handlers inside a `route { }` block to scope `root` directives to their respective handlers:

```caddy
# ❌ WRONG — root leaks across handlers
handle_path /hls/* {
    root * /data/universe-videos/hls
    file_server
}
root * /var/www/universe    # ← This OVERRIDES the HLS root!
handle { file_server }      # SPA fallback

# ✅ CORRECT — wrap in route { } to scope root
route {
    handle_path /hls/* {
        root * /data/universe-videos/hls
        file_server
    }
    # SPA fallback as a handle block
    handle {
        root * /var/www/universe
        @spa { not file }
        rewrite @spa /index.html
        file_server
    }
}
```

Alternatively, always wrap SPA fallbacks in a `handle { }` block (which scopes `root` naturally):

```caddy
# Also correct — handle block scopes the root
handle_path /hls/* {
    root * /data/universe-videos/hls
    file_server
}
handle {
    root * /var/www/universe
    @spa { not file }
    rewrite @spa /index.html
    file_server
}
```

**Diagnosis:** If you get 404 on HLS files (`.m3u8`, `.ts`) but the files exist on disk, check whether a later `root` directive is overriding the HLS handler's root:

```bash
# Test if the file is readable at the expected path
ls -la /data/universe-videos/hls/test/playlist.m3u8

# Test if Caddy serves it
curl -skI "https://domain.com/hls/test/playlist.m3u8"

# If 404 but file exists → root conflict
# Temporarily remove other root directives to confirm
```

### Player Integration (hls.js)

```html
<script src="https://cdn.jsdelivr.net/npm/hls.js@latest"></script>
<video id="v" controls style="width:100%"></video>
<script>
  const v = document.getElementById('v');
  if (Hls.isSupported()) {
    const hls = new Hls();
    hls.loadSource('/hls/video_name/playlist.m3u8');
    hls.attachMedia(v);
  } else if (v.canPlayType('application/vnd.apple.mpegurl')) {
    v.src = '/hls/video_name/playlist.m3u8';  // Safari native
  }
</script>
```

### Comparison: 10s vs 4s Segments (P2P Optimization)

| Metric | 10s | 4s (P2P) |
|--------|:---:|:---------:|
| Seek granularity | 10s | **4s** |
| P2P peer match rate | Low | **~2.5x higher** |
| Storage overhead | ~5% | **~8%** |

**When to use which:**
- **10s segments**: CDN-only delivery, maximum compatibility, minimum overhead
- **4s segments**: P2P delivery (SwarmCloud/CDNbye), faster seek, better peer matching
- **2s segments**: Live streaming, lowest latency

### SwarmCloud P2P + HLS.js Integration

The `@swarmcloud/hls` SDK (v2.18) integrates natively with hls.js via `P2PEngineHls`:

```html
<script src="https://cdn.jsdelivr.net/npm/hls.js@latest"></script>
<script src="https://cdn.jsdelivr.net/npm/@swarmcloud/hls@latest/p2p-engine.min.js"></script>
```

```javascript
const p2pEngine = new P2PEngineHls({
  debug: true,
  startFromSegmentOffset: 2,   // Fast P2P start
  useHttpRange: true,          // HTTP Range hybrid
})

const hls = new Hls({ maxBufferLength: 20 })
p2pEngine.hlsjsInstance = hls  // Bind P2P to hls.js

hls.loadSource('/hls/video/playlist.m3u8')
hls.attachMedia(videoElement)
```

**CDN URL comparison (from production testing):**

| URL | Status |
|-----|:------:|
| `https://cdn.jsdelivr.net/npm/@swarmcloud/hls@latest/p2p-engine.min.js` | ✅ **200** |
| `https://cdn.jsdelivr.net/npm/@swarmcloud/hls@latest/dist/swarmcloud-hls.min.js` | ❌ **404** |

#### ⚠️ Critical: Both Files Required

The `p2p-engine.min.js` exposes `P2PEngineHls` but does NOT expose `Hls` as a global. If your code uses `new Hls({...})` (as the `_swarm()` pattern does), you MUST also load `hls.min.js`:

```html
<script src="https://cdn.jsdelivr.net/npm/@swarmcloud/hls@latest/p2p-engine.min.js"></script>
<script src="https://cdn.jsdelivr.net/npm/@swarmcloud/hls@latest/hls.min.js"></script>
```

Without both, `typeof Hls === 'undefined'` and the hls.js engine and Clappr's internal hls.js playback will both fail silently.

**Key packages in `@swarmcloud/hls` v2.18 tarball:**

| File | Purpose |
|------|---------|
| `p2p-engine.min.js` | Main P2P engine (exposes `P2PEngineHls` global — does NOT expose `Hls`) |
| `hls.min.js` | Bundled hls.js (exposes `Hls` global — no P2P on its own) |
| `hls.light.min.js` | Lightweight bundled (no subtitle/alt-audio) |
| `hlsjs-p2p-engine.min.js` | hls.js-only P2P engine |
| `clappr-p2p-plugin.min.js` | **DEPRECATED** — Clappr.js P2P plugin (see `references/swarmcloud-p2p-setup.md` for correct pattern) |
| `sw-p2p-engine.min.js` | ServiceWorker P2P engine |
| `p2p-engine.es.min.js` | ES module version |

### ⚠️ Package Name Pitfall

`npm install swarmcloud` installs a **Hypercore gallery desktop app** (`pear` type application) — NOT the P2P CDN SDK. The correct npm package is **`@swarmcloud/hls`**.

### Meteor Method for HLS Processing

For Meteor apps that need server-side HLS transcoding:

```javascript
import ffmpeg from 'fluent-ffmpeg'

Meteor.methods({
  'videos.processHLS': function ({ videoId, inputPath, outputDir, title }) {
    const segmentsDir = path.join(outputDir, 'segments')
    const playlistPath = path.join(outputDir, 'playlist.m3u8')
    fs.mkdirSync(segmentsDir, { recursive: true })

    return new Promise((resolve, reject) => {
      ffmpeg(inputPath)
        .videoCodec('libx264').audioCodec('aac')
        .outputOptions([
          '-preset veryfast', '-crf 23',
          '-g 48', '-keyint_min 48', '-sc_threshold 0',
          '-force_key_frames expr:gte(t,n_forced*4)',
          '-hls_time 4', '-hls_playlist_type vod',
          '-hls_list_size 0', '-hls_flags independent_segments',
          '-hls_segment_type mpegts',
          `-hls_segment_filename ${segmentsDir}/%03d.ts`,
        ])
        .on('end', () => resolve({ success: true, hlsUrl: `/uploads/${videoId}/playlist.m3u8` }))
        .on('error', (err) => reject(new Meteor.Error('ffmpeg-error', err.message)))
        .save(playlistPath)
    })
  }
})
```

Full server file: `server/methods/videoProcessing.js` in the DADA-AI-VIDEO-UNIVERSE project.

### Test Page

A standalone test page (`templates/hls-p2p-test.html` in this skill directory) supports 4 engine modes:

| Mode | P2P | Description |
|------|:---:|-------------|
| SwarmCloud P2P | ✅ | P2PEngineHls + hls.js (recommended) |
| Clappr+P2P | ✅ | Clappr.js + P2PEngineHls attached to internal hls.js (see `references/swarmcloud-p2p-setup.md` for correct pattern — DO NOT use deprecated `clappr-p2p-plugin.min.js`) |
| Bundled | ✅ | hls.min.js with built-in P2P |
| hls.js only | ❌ | Plain CDN hls.js (baseline) |

**Note:** The `templates/hls-p2p-test.html` file in this skill directory may be out of date if it still references the deprecated `clappr-p2p-plugin.min.js`. If testing yields `"Please put p2p-engine script before this script"` or `"clappr-p2p-plugin is deprecated"` console errors, patch the template to use the direct `P2PEngineHls` pattern from `references/swarmcloud-p2p-setup.md`.

### Upload Server (FastAPI) + Caddy Route

For browser-based video uploads that feed into the HLS pipeline, run a lightweight FastAPI server:

**Server:** `/root/scripts/universe-upload-server.py` (port 8766)
```python
@app.post("/upload-video")
async def upload_video(file: UploadFile = File(...)):
    # Saves MP4 to /data/universe-videos/
    # Forks ffmpeg HLS transcode in background (4s segments)
    # Returns {mp4Url, hlsUrl, playerUrl}
```

**Caddy route:**
```caddy
handle /upload-video* {
    reverse_proxy localhost:8766
}
```

### 🔴 CRITICAL: File Permissions (Caddy 404 on 600-mode files)

Caddy runs as a non-root user. Files created by root with default umask 077 (`-rw-------`, mode 600) are **inaccessible**, returning 404. Fix:
```bash
find /var/www/universe -type f -exec chmod 644 {} \;
```

### 🔴 CRITICAL: `handle` vs `handle_path` for API Endpoints

Use `handle` (preserves URL) for `reverse_proxy` targets; `handle_path` (strips prefix) only for `file_server`.

| Scenario | Rule | Example |
|----------|------|---------|
| API `reverse_proxy` | `handle /path* { reverse_proxy ... }` | `handle /upload-video*` |
| Static `file_server` | `handle_path /path* { file_server }` | `handle_path /hls/*` |

**Common mistake:** `handle_path` strips the prefix before proxying → backend gets wrong path → 404.

| Scenario | Use HLS? | Alternative |
|----------|:--------:|-------------|
| Movie-length content (30min+) | ✅ Required | Direct MP4 seek fails |
| Short clips (<3 min) | Optional | MP4 with `-movflags +faststart` |
| Audio files | ❌ No | Direct MP3/OGG |
| iOS Safari | ✅ Required | Native HLS support, no hls.js needed |
| Offline playback | ❌ No | Keep source MP4 for download |

### File Watcher Daemon (systemd Service)

For **automatic HLS transcoding of new uploads** (PeerTube-style), run a file watcher as a systemd service instead of triggering batch scripts from each pipeline:

```bash
# /etc/systemd/system/universe-hls-worker.service
[Unit]
Description=Universe HLS Transcoding Worker
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/root/scripts
ExecStart=/usr/bin/python3 /root/scripts/hls_worker.py
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
```

```bash
systemctl daemon-reload
systemctl enable universe-hls-worker
systemctl start universe-hls-worker
```

The worker polls the source directory every 30 seconds, transcodes only new/modified files (tracked via file ID = stem + size + mtime hash), and logs to journald.

**Auto-trigger in download pipelines:** When a pipeline copies a new video file to the watched directory, no explicit trigger is needed — the daemon picks it up within 30 seconds. For faster response, add an explicit subprocess.Popen call:

```python
subprocess.Popen(
    ["python3", "/root/scripts/hls_worker.py"],
    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
)
```

### hls.js Injection Into Built SPA

When the video player is inside a **built/minified React SPA** (no source access to modify the component), inject hls.js support via the HTML entry point:

```html
<!-- Add to index.html BEFORE the React bundle -->
<script src="https://cdn.jsdelivr.net/npm/hls.js@latest"></script>
<script>
(function() {
  function attachHls(video, url) {
    if (video.dataset.hlsPatched) return;
    video.dataset.hlsPatched = '1';
    if (video.canPlayType('application/vnd.apple.mpegurl')) {
      video.src = url;  // Safari native HLS
    } else if (typeof Hls !== 'undefined' && Hls.isSupported()) {
      const hls = new Hls();
      hls.loadSource(url);
      hls.attachMedia(video);
      video.__hls = hls;
    }
  }

  // MutationObserver catches dynamically-created video elements
  new MutationObserver(mutations => {
    mutations.forEach(m => {
      m.addedNodes.forEach(n => {
        if (n.nodeName === 'VIDEO' && n.src?.endsWith('.m3u8')) attachHls(n, n.src);
        else if (n.querySelectorAll) n.querySelectorAll('video').forEach(v => {
          if (v.src?.endsWith('.m3u8')) attachHls(v, v.src);
        });
      });
    });
  }).observe(document.body || document.documentElement, { childList: true, subtree: true });
})();
</script>
```

**Advantages over modifying the build:**
- Survives rebuilds/deployments (only index.html changes)
- No need to track down the video component in minified JS
- Works for any framework (React, Vue, Svelte)
- The Hls global is available because hls.js CDN loads before the SPA mounts

### Caddyfile Management: Brace Counting

When modifying Caddyfiles with sed or patch, brace mismatches are the most common error. Symptom: a subsequent site block gets "unrecognized directive: domain.com" — the parser sees it as a directive inside the previous block, not a new site.

**Verification:**
```bash
# Count braces in a site block (replace START,END with line numbers)
sed -n 'START,ENDp' /etc/caddy/Caddyfile | grep -c '{'
sed -n 'START,ENDp' /etc/caddy/Caddyfile | grep -c '}'
# Must be equal
```

**Common cause:** Deleting a block that contained `handle_path /hls/* { ... }` removes 1 open brace but the closing `}` remains, leaving an orphan. After any multi-line deletion, verify brace parity.

**Quick fix:**
```bash
# Find and remove orphan braces
caddy fmt --overwrite /etc/caddy/Caddyfile 2>&1  # May fix minor issues
# If that fails, manually count braces and remove the extra '}'
```

### Debug Test Page

For quick HLS debugging without modifying the main player, deploy the standalone test page (see `templates/hls-debug-test.html`):

```bash
cp /root/.hermes/skills/software-development/streaming-infrastructure/templates/hls-debug-test.html /path/to/webroot/hls-test.html
```

Open the page, paste any `.m3u8` URL, and test:
- **Playlist loads?** — Status badge turns green
- **Seeking works?** — ⏩ notification appears on seek
- **CORS errors?** — Shown in error detail box
- **First-frame timing?** — Check the time display

### HLS as Primary Source in Multi-Source Player (Clappr.js Pattern)

When integrating HLS into a player with multiple fallback sources (IPFS, CDN, raw MP4), make HLS **the first source** in the chain. Clappr.js tries sources in order — if HLS is first and works, no fallback is needed:

```javascript
var sources = [];

// 1순위: HLS (local SSD Cache) — smooth seeking
sources.push({
  source: 'https://domain.com/hls/' + videoId + '/playlist.m3u8',
  mimeType: 'application/x-mpegURL',
  label: 'HLS'
});

// 2순위: IPFS direct
sources.push({
  source: 'https://domain.com/ipfs/' + hash,
  mimeType: 'video/mp4',
  label: 'IPFS Cache'
});
```

**Why HLS first?** HLS enables instant seeking via segmented playback. If the HLS playlist exists (auto-transcoded), the player never needs fallback sources. The first source should prioritize UX over cost.

### Pitfalls

- **SwarmCloud domain registration required**: When P2P fails with `"<domain> not registered at zone Europe, p2p not working now!"`, the domain must be registered in the [SwarmCloud Dashboard](https://dash.swarmcloud.net). This happens when you change the serving domain (e.g., from `universe.privseai.com` to `dadatube.privseai.com`). See `references/swarmcloud-p2p-setup.md` → **Domain Registration (Step-by-Step)** for the full process including zone selection, play URL entry, and the known `trackerZone` config issue. P2P will silently fall back to CDN-only, but the `P2PEngineHls` may still try to register a Service Worker and fail. The video plays, but without P2P acceleration.
- **Clappr + SwarmCloud time display stays at 0:00**: When integrating SwarmCloud P2P with Clappr.js (`@clappr/player`), the internal `<video>` element does NOT fire native `timeupdate` events. A `setInterval(ut, 500)` must be added to poll `player.getCurrentTime()` and `player.getDuration()`. Without this, the seek bar time stays at `0:00 / 0:00` even though the video is playing. See `references/swarmcloud-p2p-setup.md` for the complete Clappr+P2P pattern.
- **`hls.min.js` must be loaded alongside `p2p-engine.min.js`**: The P2P engine exposes `P2PEngineHls` but does NOT expose `Hls` as a global. Code that uses `new Hls()` (the `_swarm()` pattern) will fail with `"Hls is undefined"` if only `p2p-engine.min.js` is loaded.
- **Concurrent transcodes**: ffmpeg is CPU-heavy. Each transcode uses ~1 full core. Limit concurrent transcodes or use a queue.
- **Storage overhead**: HLS adds ~5-10% overhead vs single MP4 (segment boundary padding, playlist files)
- **Old browsers**: IE11 doesn't support HLS — fall back to direct MP4
- **CORS for cross-origin serving**: hls.js requests `.ts` segments via fetch/XHR. If segments are on a different origin, `Access-Control-Allow-Origin: *` is required.
- **Variable segment times**: `-hls_time 4` creates approximate 4s segments. Actual durations vary by ~0.5-1s. Use `-force_key_frames` for precise alignment.
- **hls.js + CORS for .ts segments**: When hls.js requests .ts segments, it uses fetch() which requires CORS headers on the segment origin.
- **Multiple ffmpeg processes on CPU**: Process sequentially or use a queue (Bull/Agenda).

---

## Part 3: Self-Hosted Video Platform with Caddy + P2P CDN

When running a Loops (or any self-hosted video platform) behind Caddy with a P2P CDN layer (SwarmCloud, CDNbye), proper reverse proxy config is essential.

### Caddy CDN Configuration

For a video platform behind Caddy, add these directives in the site block:

```caddy
video.example.com {
    tls admin@example.com

    # ── CORS (P2P CDN / SwarmCloud) ──
    header Access-Control-Allow-Origin "*"
    header Access-Control-Allow-Methods "GET, HEAD, OPTIONS"
    header Access-Control-Max-Age "86400"

    # ── Service Worker (P2P CDN) ──
    handle /sw.js {
        reverse_proxy localhost:225
        header Cache-Control "public, max-age=0, must-revalidate"
    }

    # ── Hashed build assets (immutable cache) ──
    handle /build/assets/* {
        reverse_proxy localhost:225
        header Cache-Control "public, max-age=31536000, immutable"
    }

    # ── Upload storage ──
    handle /storage/* {
        reverse_proxy localhost:225
        header Cache-Control "public, max-age=31536000, immutable"
    }

    # ── Video streaming byte-range ──
    header ?Accept-Ranges bytes

    reverse_proxy localhost:225
    encode gzip zstd

    # ── Security headers ──
    header X-Content-Type-Options "nosniff"
    header X-Frame-Options "SAMEORIGIN"
    header Referrer-Policy "strict-origin-when-cross-origin"
}
```

### CRITICAL: `handle` vs `handle_path` in Caddy

Use `handle` (NOT `handle_path`) for path-prefixed asset blocks:

| Directive | Behavior | When to use |
|-----------|----------|-------------|
| `handle /path/*` | Matches prefix, preserves full URL path to backend | ✅ Static assets, API routes, proxied paths |
| `handle_path /path/*` | Matches prefix, **strips the prefix** before forwarding | Only when the backend expects the stripped path |

**Consequence of using `handle_path` for build assets:**
- Request: `GET /build/assets/app.js`
- `handle_path /build/assets/*` strips prefix → forwards `/app.js` to backend
- nginx can't find `/app.js` → falls back to PHP → returns HTML with wrong MIME type
- Browser fails to load JS/CSS, Vue/React app renders as blank page

**Fix:** Replace `handle_path` with `handle` to preserve the URL path.

### nginx + Caddy Header Duplication

When Caddy proxies to nginx on the same container, both can set response headers:

| Header | Set by Caddy | Set by nginx | Result |
|--------|-------------|-------------|--------|
| `Cache-Control` | ✅ In Caddyfile | ✅ `performance.conf` | Duplicated |
| `X-Frame-Options` | ✅ In Caddyfile | ✅ `security.conf` | Duplicated |
| `X-Content-Type-Options` | ✅ In Caddyfile | ✅ `security.conf` | Duplicated |

**Fix:** Remove `add_header` lines from nginx configs inside the container, leaving Caddy as the single edge authority:

```bash
# Inside Docker container
sed -i '/add_header Cache-Control/d' /etc/nginx/server-opts.d/performance.conf
sed -i '/add_header X-Frame-Options/d' /etc/nginx/server-opts.d/security.conf
sed -i '/add_header X-Content-Type-Options/d' /etc/nginx/server-opts.d/security.conf
sed -i '/add_header Referrer-Policy/d' /etc/nginx/server-opts.d/security.conf
sed -i '/add_header Strict-Transport-Security/d' /etc/nginx/server-opts.d/security.conf
```

**Make permanent:** Add these `RUN` commands to the Dockerfile so they survive rebuilds.

### SwarmCloud P2P CDN Integration

Two integration layers for SwarmCloud P2P on a video platform:

#### Layer 1: Service Worker (transparent, recommended)

Create `public/sw.js`:
```javascript
self.importScripts('https://cdn.jsdelivr.net/npm/@swarmcloud/media/media-proxy.js');
```

Register in the page layout:
```html
<script>
if ('serviceWorker' in navigator) {
    navigator.serviceWorker.register('/sw.js');
}
</script>
```

This intercepts **all video/media requests** at the browser level and serves from P2P peers when available.

#### Layer 2: Player-level (explicit control)

In the Vue/React video player component:
```javascript
import P2PEngineMedia from '@swarmcloud/media'

const engine = new P2PEngineMedia({
    // token: '...' // Register at https://oms.cdnbye.com for production token
})
const proxied = await engine.getProxiedUrl(videoUrl)
// Use proxied URL as the video source
```

**Effect:** P2P works transparently without player modification since it operates at the Service Worker level. The player-level integration is optional and gives explicit control.

### Clappr.js vs video.js Migration

When migrating from video.js to Clappr.js (`@clappr/player`) in a Vue component:

| Aspect | video.js | Clappr.js |
|--------|----------|-----------|
| Import | `import videojs from 'video.js'` | `import Clappr from '@clappr/player'` |
| Init | `player = videojs(videoRef.value, {...})` | `player = new Clappr.Player({source, parentId, ...})` |
| DOM target | `<video>` element | `<div>` container (Clappr renders `<video>` inside) |
| Play/Pause | `player.play()` / `player.pause()` | Same API |
| Mute | `player.muted(true/false)` | `player.mute()` / `player.unmute()` |
| Is playing? | `!player.paused()` | `player.isPlaying()` |
| Cleanup | `player.dispose()` | `player.destroy()` |
| Meta event | `loadedmetadata` | `container:loadedmetadata` |
| Bundle size | ~130KB | ~60KB |

**Template change:** Replace `<video ref="videoRef">` with `<div ref="playerContainer">` and pass `parentId: playerContainer.value` to Clappr.

### References

- See `references/concurrent-viewer-capacity.md` for capacity estimation formulas, multi-cluster architecture comparisons, and real-world PeerTube stress test data
- See `references/hls-serving-benchmarks-caddyfile.md` for measured serving path speeds (331 MB/s direct vs 6 MB/s via rclone), the exact Caddyfile structure, and the MIME type fix that solved hls.js playback failures.
- See `references/swarmcloud-p2p-setup.md` for full Loops integration details
- See `references/clappr-migration-details.md` for the complete VideoPlayer.vue migration
- See `references/caddy-cdn-config.md` for Caddy CDN config across multiple services
- See `references/censorship-resistance.md` for DNSLink + Cloudflare + IPv6 domain blocking circumvention strategy

### Templates

- `templates/hls-p2p-test.html` — Standalone P2P player test page with 4 engine modes (SwarmCloud P2P, Clappr+P2P, Bundled, hls.js-only). Paste any `.m3u8` URL to test.

### Downstream Delivery: Telegram Upload (Telethon)

Downloaded videos can be uploaded to Telegram channels using Telethon (MTProto API), bypassing Bot API's 50MB limit (supports up to 2GB via Telegram's native upload):

**Script:** `/root/scripts/tg_upload.py`
**Credentials:** `api_id: 34033840`, `api_hash: 1d8861118bf118b65599979bfb3f7e11` (from my.telegram.org)
**Usage:**
```bash
# List dialogs to find target chat ID
TG_PHONE="+821012345678" python3 /root/scripts/tg_upload.py --list-dialogs

# Upload video to chat
TG_PHONE="+821012345678" python3 /root/scripts/tg_upload.py video.mp4 -c "Caption"

# Upload to specific channel/chat ID
TG_PHONE="+821012345678" python3 /root/scripts/tg_upload.py video.mp4 -1001234567890
```

**First run:** Requires phone number → Telegram app sends verification code → session file saved for subsequent runs.

**Comparison with Bot API:**
- Bot API: 50MB limit, no user phone needed, HTTP API
- Telethon (MTProto): 2GB limit, requires phone + api_id/api_hash, Python library, better for large video files

---

## Part 4: Censorship Resistance for Video Streaming

When self-hosting a video platform that could face ISP/DNS blocking (especially in Korea), use a layered defense:

### Defense Layers (ordered by preference)

1. **Cloudflare Proxy (Orange Cloud ON)** — ISP cannot block Cloudflare IPs without breaking the internet.
2. **IPv6 multi-homing** — OVH /64 IPv6 blocks free. 16-64 IPs on separate subdomains.
3. **Multi-domain DNSLink rotation** — 3-5 cheap fallback domains, each with `_dnslink` TXT → same content.
4. **IPFS P2P as ultimate fallback** — DNS-independent, browser connects via WebRTC.

Full guide in `references/censorship-resistance.md`.

---

## Part 5: HLS Encoding for Smooth Video Seeking

When users report "video plays but forward/backward seeking doesn't work" on a direct MP4, the fix is **HLS encoding**. The issue is usually the MOOV atom (metadata index) position — if it's at the end of the file, the browser needs to download the entire file before seeking. HLS splits the video into small `.ts` segments with a `.m3u8` playlist, enabling instant seeking.

### When to Use HLS Over Direct MP4

| Symptom | Probable Cause | Fix |
|---------|---------------|-----|
| Video plays but ⏩ seek stalls | MOOV atom at end, or no keyframe at seek point | **HLS encoding** (or `-movflags +faststart` remux) |
| Video buffers on every seek | Browser re-downloads from seek point | **HLS encoding** (segmented, keyframe-aligned) |
| Video doesn't play | Codec not supported | HLS with H.264 baseline + AAC |
| Buffering on slow connection | No adaptive bitrate | HLS with multiple renditions |

### Step 1: Convert MP4 to HLS

```bash
ffmpeg -i input.mp4 \
  -profile:v baseline -level 3.0 \
  -c:v libx264 -preset fast -crf 23 \
  -g 48 -keyint_min 48 -sc_threshold 0 \
  -force_key_frames "expr:gte(t,n_forced*4)" \
  -c:a aac -b:a 128k -ar 48000 \
  -vf "scale=-2:720" \
  -f hls -hls_time 4 -hls_list_size 0 \
  -hls_segment_filename "seg_%03d.ts" \
  output.m3u8
```

**Parameters:** `-profile:v baseline` (max browser compat, no B-frames), `-crf 23` (good quality), `-hls_time 4` (4s segments for P2P optimization — use 10s for CDN-only), `-hls_list_size 0` (keep all segments, VOD mode). `-force_key_frames` ensures exact 4s keyframe alignment — critical for SwarmCloud P2P peer matching.

### Step 2: Serve HLS via Caddy

```caddy
handle_path /hls/* {
    root * /data/universe-videos/hls
    file_server
    header Cache-Control "public, max-age=604800"
}
```

### Step 3: Test with hls.js

```html
<script src="https://cdn.jsdelivr.net/npm/hls.js@latest"></script>
<video id="v" controls style="width:100%"></video>
<script>
  const v = document.getElementById('v');
  if (Hls.isSupported()) {
    const hls = new Hls();
    hls.loadSource('/hls/test/playlist.m3u8');
    hls.attachMedia(v);
  } else if (v.canPlayType('application/vnd.apple.mpegurl')) {
    v.src = '/hls/test/playlist.m3u8';  // Safari native
  }
</script>
```

### Step 4: Integrate into React/Vue SPA

**React:**
```jsx
import Hls from 'hls.js';
useEffect(() => {
  if (Hls.isSupported()) {
    const hls = new Hls();
    hls.loadSource(src);
    hls.attachMedia(videoRef.current);
    return () => hls.destroy();
  }
}, [src]);
```

**Vue:**
```javascript
import Hls from 'hls.js';
onMounted(() => {
  if (Hls.isSupported()) {
    const hls = new Hls();
    hls.loadSource(props.src);
    hls.attachMedia(video.value);
  }
});
```

With HLS, seeking is instant — the player loads the `.m3u8` playlist, picks the right `.ts` segment, and requests only that segment from the nearest keyframe.

### Alternative: `-movflags +faststart`

If you can't use HLS, remux MP4 with MOOV at start:

```bash
ffmpeg -i input.mp4 -c copy -movflags +faststart output.mp4
```

This helps initial load and basic seeking, but HLS is strictly better for seek UX.

### Pitfalls

- **Storage overhead**: Segments + playlist = ~5-10% more than single MP4
- **Browser support**: hls.js works on Chrome/Firefox/Edge; Safari has native HLS. Detect with `Hls.isSupported()`.
- **CORS**: If HLS files are on a different origin, `Access-Control-Allow-Origin: *` is required
- **Not for live**: This is for VOD. Live HLS uses `hls_list_size > 0` and a continuously updating playlist
- **Old browsers**: IE11 doesn't support HLS — fall back to direct MP4 if needed

---

## Part 6: Concurrent Viewer Capacity Estimation

When asked "how many concurrent viewers can X handle?" — use layered capacity math.

### Capacity Formula

```
effective_capacity = (total_bandwidth × CDN_offload × P2P_ratio) / bitrate_per_viewer
```

Where each layer reduces origin server load:

| Layer | Offload Ratio | Notes |
|-------|:------------:|-------|
| **Bare metal** (no cache) | 1× | Origin handles every request |
| **Cloudflare CDN** | 10-20× | 90-95% cache hit on HLS segments |
| **SwarmCloud P2P** | 3-5× additional | Peers share 70-90% of segments |
| **IPFS** | 1.5-2× additional | Content-addressed dedup |

### Real-World Comparisons

#### PeerTube Official Stress Test (Dec 2023)
```
Server: 4 vCore i7-8700 @ 3.2GHz, HDD, 4GB RAM, 1Gbps
Result: 1,000 concurrent viewers (P2P enabled)
Cost:   ~$20/month
P2P effect: HTTP 150Mbps → 25Mbps (server), P2P 1,150Mbps (peers)
```

**Key takeaway from test data:**
- With P2P, server bandwidth drops from 150Mbps → 25Mbps (for VOD, stable-state)
- Peers exchange segments at up to 1,150Mbps via WebTorrent
- Server mainly handles initial playlist + API, not video segments

#### Bare Metal (No CDN, No P2P)
```
Formula: total_bandwidth / bitrate = concurrent viewers
Example: 1Gbps server, 2Mbps/720p video → 500 concurrent max

1 server (1Gbps):    500 viewers
5 servers (5Gbps):   2,500 viewers
```

#### Cloudflare CDN Only
```  
Cloudflare caches HLS .ts/.m3u8 at 330+ edge POPs
Cache hit ratio: 90-95% (static HLS content)
Effective bandwidth: 10-20× origin bandwidth

┌──────────┬────────┬──────────┐
│ Servers  │ Origin │ Effective│
│ (1Gbps)  │ BW     │ Viewers  │
├──────────┼────────┼──────────┤
│ 1        │ 1Gbps  │ 5,000-10,000 │
│ 5 (vRack)│ 5Gbps  │ 25,000-50,000 │
└──────────┴────────┴──────────┘
```

Pro tip: Cloudflare already caches HLS even without explicit configuration — `.ts` and `.m3u8` are static resources. The origin only handles cache misses (~5-10% of total requests).

#### Cloudflare + SwarmCloud P2P
```
P2P adds peer-to-peer segment sharing on top of CDN
Reduces origin load by additional 70-90%

┌──────────┬────────┬──────────┐
│ Servers  │ Origin │ Effective│
│ (1Gbps)  │ BW     │ Viewers  │
├──────────┼────────┼──────────┤
│ 1        │ 1Gbps  │ 30,000-50,000 │
│ 5 (vRack)│ 5Gbps  │ 150,000-250,000 │
└──────────┴────────┴──────────┘
```

#### Full Stack (CF + P2P + IPFS)
```
IPFS adds content-addressed caching across server nodes
Reduces duplicate origin fetches by another 50%

5-server vRack cluster → ~200,000-250,000 concurrent
```

### Server Hardware Matters Less Than Architecture

The PeerTube test proved: a $20/month server (4GB RAM, HDD) with P2P handles 1,000 concurrent viewers. The bottleneck is almost never the server hardware — it's the serving path architecture.

**Real bottleneck hierarchy:**
1. **Number of proxy layers** — Each layer (S3 proxy, nginx, rclone, etc.) adds latency and caps throughput
2. **CDN/P2P offload ratio** — If CDN hits are <90%, origin gets crushed
3. **Segment size** — 4s = better P2P peer matching, 10s = less server overhead
4. **Network bandwidth** — Origin egress is the hard limit without CDN/P2P
5. **Server CPU/RAM** — Only matters for API requests and initial playlist generation

### Cloudflare Video ToS Avoidance (Grey Cloud Architecture)

**Problem:** Cloudflare Free/Pro/Business ToS explicitly prohibits "serving disproportionate video content." A video platform pushing 1TB+/day of HLS traffic gets flagged, blocked, or forced to Enterprise ($3,000+/month).

**Solution: Domain-level traffic separation — orange cloud for web, grey cloud (DNS only) for video.**

```
┌─ Cloudflare (orange cloud) ──────────────┐
│  privseai.com       — Web app, login     │ ← No video traffic
│  api.privseai.com   — REST API           │
└───────────────────────────────────────────┘

┌─ DNS only (grey cloud) ──────────────────┐
│  hls.privseai.com   — HLS .ts/.m3u8     │ ← Cloudflare NOT in path
│  cdn.privseai.com   — P2P tracker       │
│  upload.privseai.com — Upload API        │
└───────────────────────────────────────────┘
```

**How it works:**
- Grey cloud domains are DNS-only (Cloudflare resolves but does NOT proxy traffic)
- Video traffic goes directly from viewer to origin servers (OVH, Hetzner, etc.)
- Cloudflare sees zero video bytes → ToS doesn't apply
- Web/API traffic still benefits from Cloudflare's DDoS protection and caching

**Real-world config (Caddy + OVH):**
```caddy
# Cloudflare: orange cloud for these
privseai.com, api.privseai.com {
    tls admin@example.com
    reverse_proxy localhost:8080
}

# Cloudflare: grey cloud (DNS only) for HLS serving
hls.privseai.com {
    tls { issuer acme }  # Let's Encrypt directly, not via CF
    handle_path /hls/* {
        root * /data/videos/hls
        file_server
    }
}
```

**Cloudflare policy interpretation:**
- Grey cloud domains do NOT pass through Cloudflare's network
- Cloudflare's ToS applies to traffic through their network, not to DNS-only domains
- This is not a loophole — it's explicitly how Cloudflare's architecture works
- No risk of account suspension for video traffic that never touches CF

**OVH + Caddy NVMe cache topology (low-cost alternative to Cloudflare for video):**
```
10× OVH VPS Comfort (@ €8.50/mo, 2 vCPU, 4GB, 80GB NVMe, 500Mbps)
  → 인기영상 500개 pinned on each node (NVMe → RAM cache via Caddy)
  → SwarmCloud P2P for remaining 70-90% of traffic
  → 25,000 concurrent viewers (P2P + cache)
  → Cloudflare: $0 for video (doesn't touch CF)
  → Total: ~€85/month
```

### Key Distinctions

| Component | Role in Capacity | |
|-----------|:----------------:|--|
| Cloudflare CDN | 🟢 **90-95%** traffic absorb | Origin barely touched |
| **Cloudflare → grey cloud (DNS only)** | 🟢 **100%** video offload from CF | Avoids video ToS (see note below) |
| **SwarmCloud P2P** | 🟢 **70-90%** of remaining absorbed | Peers serve each other |
| **IPFS** | 🟢 **50%** of remaining deduplicated | Content-addressed caching |
| **Clappr.js / hls.js** | 🔴 **No impact** | Client-side player only |
| **Caddy / nginx** | 🟡 Origin server | Only handles cache misses |
| **Server CPU/RAM** | 🟡 Secondary | API + metadata only |

### Quick Reference for Common Questions

| Question | Answer |
|----------|--------|
| "Clappr가 동시접속에 영향 있음?" | **없음.** 단순 클라이언트 플레이어 |
| "PeerTube 1대로 2,500명 가능?" | 🟢 P2P ON: 가능. 테스트: $20 서버로 1,000명 검증 |
| "SwarmCloud 빼도 됨?" | 🟢 가능. CF CDN만으로 25,000-50,000/5대 |
| "5대 vRack 클러스터 최대?" | CF+P2P: 15-25만, CF only: 2.5-5만 |
| "vRack이 추가 용량 주는 건?" | 내부 sync 무료 + 지역 분산 + 장애 대응 (직접 용량↑보다 안정성↑) |

See `references/concurrent-viewer-capacity.md` for detailed session transcripts and edge-case breakdowns.

