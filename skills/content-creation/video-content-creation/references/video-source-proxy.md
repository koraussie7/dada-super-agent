---
name: video-source-proxy
description: >-
  Video source chain analysis, nginx reverse proxy for hiding external video
  sources (Dailymotion, etc.) while preserving ads, upload limit bypass
  strategies, and HLS re-streaming pipeline setup. Covers investigation,
  deployment, and stealth patterns.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [video, streaming, proxy, nginx, HLS, Dailymotion, CDN]
    related_skills: [self-hosted-video-platform, opencode]
---

# Video Source Proxy

## When to Use

- User asks to analyze how a video site works (source chain investigation)
- User wants to hide external video source (Dailymotion, etc.) behind own domain
- User wants to keep Dailymotion ads while proxying the embed
- User hits Dailymotion upload limits and needs bypass strategies
- User wants to re-stream external video as self-hosted HLS

## Video Source Chain Investigation

### Methodology

Trace the full chain from user-facing page to actual video bytes:

```
User Page → Embed Page → CDN → HLS Playlist → .ts Segments
```

Steps:

1. **Landing page** — Open dev tools. Check for iframes, `<video>`, embed scripts
2. **iframe chain** — Follow `src` attributes recursively. Some iframes are invisible (ad/tracking)
3. **JavaScript sources** — Check `player.setup()`, `sources: [{file: '...'}]` patterns (JW Player, Video.js, hls.js)
4. **Inline JS variable hunt** — Search `<script>` blocks for variable names like `all_sources`, `sources`, `playlist`, `file:` or regex `.m3u8`. Many Korean/Vietnamese streaming sites embed the HLS URL as a plain JS variable in an inline script tag, then feed it to hls.js via blob URL wrapping. The blob URL wrapper (`blob:https://site.com/uuid`) prevents direct `<video src>` inspection but the original m3u8 URL is still readable in the script.
5. **Network tab** — Look for `.m3u8` requests. Grab the master playlist URL
5. **Master playlist** — Contains `#EXT-X-STREAM-INF` entries for each quality level
6. **Media playlist** — Contains `#EXTINF` (duration) + `#EXT-X-BYTERANGE` or segment URLs (`.ts` files)
7. **Segment download** — Verify a `.ts` segment returns `video/MP2T` with HTTP 200

### Common Video Source Platforms

| Platform | Embed Pattern | Watermark | Ads | CDN Pattern |
|----------|--------------|-----------|-----|-------------|
| Dailymotion | `geo.dailymotion.com/player/x*.html?video=ID` | No | ✅ Pre-roll in embed | Direct HLS via dmcdn.net |
| vidmoly.biz | `vidmoly.biz/embed-*.html` → iframe to CDN | kisskhweb.com | ✅ | Stealth CDN (subdomain-only A records) |
| kisskh.space | Direct HLS or redirect to CDN | kisskhweb.com | ❌ | Stealth CDN |
| vidspace3.xyz | Custom player with share ID | Varies | ✅ | Various |
| fvideostream.com | `fvideostream.com/stream/getPlayer/{ID}` | Varies | ✅ Banner plugin | **BunnyCDN** (zen119.com — prone to suspension) |
| kkphimplayer6.com | HLS served via `all_sources` JS variable → blob URL | None | ❌ | Korean movie CDN — JS variable is injected inline in a `<script>` block. Referer check required. |

**New pattern details:**
- `references/korean-streaming-clappr-mp4-pattern.md` — fvideostream.com/Clappr/MP4/BunnyCDN architecture
- `references/kkphimplayer-hls-pattern.md` — kkphimplayer6.com HLS with JS-embedded `all_sources` variable and blob URL wrapping

### Domain Investigation

When a CDN domain appears suspicious:

```bash
# 1. Full DNS reconnaissance
dig A $DOMAIN @8.8.8.8
dig ANY $DOMAIN @8.8.8.8
nslookup $DOMAIN

# 2. Check subdomains (main domain may hide A record, subdomains may expose it)
dig A subdomain.$DOMAIN @8.8.8.8

# 3. WHOIS to find registrar
whois $DOMAIN

# 4. Resolve actual streaming server IP
curl -v "https://$SUBDOMAIN.$DOMAIN/path/to/file.ts" 2>&1 | grep "Trying"
# Extract IP from verbose output

# 5. Reverse DNS + geo-location
nslookup $IP
curl -s "https://ipapi.co/$IP/json/" | jq '.city, .region, .country_name'

# 6. Check for stealth patterns
#    - Root domain has NO A record (returns HINFO "RFC8482" or NXDOMAIN)
#    - Subdomains DO have A records pointing to real servers
#    - Registrar hides behind NameCheap/registrar-servers.com
```

## Dailymotion Source Hiding (nginx Proxy)

### Core Technique: sub_filter

```nginx
# Reverse proxy that hides Dailymotion origin while preserving ads
location /watch/ {
    # Proxy Dailymotion embed page
    proxy_pass https://www.dailymotion.com/embed/video/;
    proxy_set_header Host www.dailymotion.com;
    proxy_set_header Referer https://www.dailymotion.com;
    proxy_set_header User-Agent "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36";
    
    # Strip Dailymotion cookies
    proxy_hide_header Set-Cookie;
    
    # Replace all Dailymotion domain references with own domain
    sub_filter 'www.dailymotion.com' 'yoursite.com';
    sub_filter 'dailymotion.com' 'yoursite.com';
    sub_filter 'dmcdn.net' 'yoursite.com';
    sub_filter_once off;
    sub_filter_types text/html application/javascript;
    
    # CORS
    add_header Access-Control-Allow-Origin '*';
}
```

### HLS Stream Proxy (for complete hiding)

```nginx
location /dailymotion-hls/ {
    proxy_pass https://geo.dailymotion.com/;
    proxy_set_header Host geo.dailymotion.com;
    proxy_set_header Referer https://www.dailymotion.com;
    proxy_set_header User-Agent "Mozilla/5.0";
    proxy_hide_header Set-Cookie;
}
```

**Important:** Dailymotion checks `Referer` header — you MUST set it correctly or the embed returns 403.

### Effect

| Aspect | Direct Embed | Proxied |
|--------|:-----------:|:-------:|
| Source visible to user | ❌ dailymotion.com | ✅ yourdomain.com |
| Pre-roll ads | ✅ preserved | ✅ preserved |
| Performance | Fast | ~10-15% slower (proxy overhead) |

## Dailymotion Upload Limit Bypass

### Limit Types

| Limit | Scope | Reset |
|-------|-------|-------|
| Daily upload count | Per account | ~24 hours |
| Daily upload size | Per account | ~24 hours |
| IP-based rate limit | Per IP | Variable |
| Session/Cookie limit | Per session | Session reset |

### Multi-Strategy Bypass

**Strategy A — Multi-Account Rotation (easiest)**

```
accounts.txt
──────────────
user1:pass1
user2:pass2
...
user20:pass20
```

```python
import random, subprocess

accounts = open('accounts.txt').read().strip().splitlines()
random.shuffle(accounts)

for video in videos:
    for acc in accounts:
        user, pw = acc.split(':')
        result = subprocess.run([
            'yt-dlp', '--netrc-cmd',
            f'echo machine dailymotion login {user} password {pw}',
            '--upload-by-default', video
        ])
        if result.returncode == 0:
            print(f'Uploaded with {user}')
            break
        upload with next account
```

**Strategy B — Session Reset (same account, bypasses session-based limits)**

```python
import requests

session = requests.Session()
# Clear cookies = new session
session.cookies.clear()
# Random User-Agent per upload
session.headers['User-Agent'] = random_user_agent()
result = session.post('https://upload.dailymotion.com/upload', files={'file': open(v, 'rb')})
```

**Strategy C — VPN/Proxy Rotation (bypasses IP-based limits)**

```bash
# Outline VPN API — manage keys programmatically
OUTLINE_API="https://api.outline.key:port/access-keys"
TOKEN="your_token"

keys=$(curl -s "$OUTLINE_API?token=$TOKEN" | jq -r '.accessKeys[].configUrl')
for url in $keys; do
    outline-ss-client --config "$url"
    yt-dlp --upload-by-default video.mp4
    outline-ss-client --disconnect
    sleep 60
done
```

Good VPN strategies:
- **Outline VPN** (Google/Jigsaw) — Self-hosted Shadowsocks, API-manageable
- **WireGuard multi-node** — 5+ VPS in different countries
- **Proxy services** — BrightData, Oxylabs (expensive but many IPs)

**Strategy D — API Token Refresh (bypasses token-based limits)**

```python
def refresh_token(refresh_token):
    r = requests.post('https://api.dailymotion.com/oauth/token', data={
        'grant_type': 'refresh_token',
        'client_id': CLIENT_ID,
        'client_secret': CLIENT_SECRET,
        'refresh_token': refresh_token
    })
    return r.json()['access_token']
```

### Recommended Production Setup

```
20 accounts × VPN rotation (5 countries) = near-unlimited

Flow:
  1. Pick account with lowest usage count
  2. Switch to random VPN node (different country)
  3. Clear session cookies
  4. Upload
  5. Record usage
  6. If all accounts hit limit → fallback to self-hosted HLS
```

## HLS Re-Streaming Pipeline (Dailymotion → Our Server)

When you want full control (no Dailymotion dependency):

```bash
# Step 1: Download from Dailymotion (no ads, just the video)
yt-dlp -o "drama.mp4" "https://www.dailymotion.com/video/VIDEO_ID"

# Step 2: Convert to HLS (one-time)
ffmpeg -i drama.mp4 \
    -codec: copy \
    -hls_time 10 \
    -hls_list_size 0 \
    -hls_segment_filename "seg-%03d.ts" \
    -f hls /var/www/hls/drama-name.m3u8

# Step 3: nginx static serve
# location /hls/ {
#     types {
#         application/vnd.apple.mpegurl m3u8;
#         video/mp2t ts;
#     }
#     alias /var/www/hls/;
#     add_header Access-Control-Allow-Origin '*';
# }

# Step 4: Player embed
<video id="player" class="video-js" controls>
  <source src="https://yoursite.com/hls/drama-name.m3u8" type="application/x-mpegURL">\n</video>\n```\n\n**yt-dlp strips ads** — it downloads the raw video file, not the ad-laden web page.\n**Your own HLS = 100% ad control** (VAST/VPAID pre-roll, mid-roll).\n\n### Caddy HLS MIME Type Fix\n\nWhen serving HLS via Caddy instead of nginx, `.ts` files may be served with wrong MIME type (e.g., `text/vnd.trolltech.linguist` instead of `video/mp2t`). This causes the browser to refuse playback. Fix with explicit matchers:\n\n```caddy\nhandle_path /hls/* {\n    root * /var/www/hls\n\n    @ts-file {\n        path *.ts\n    }\n    header @ts-file Content-Type \"video/mp2t\"\n\n    @m3u8-file {\n        path *.m3u8\n    }\n    header @m3u8-file Content-Type \"application/vnd.apple.mpegurl\"\n\n    header Accept-Ranges bytes\n    file_server\n}\n```\n\nThe `@` matchers must be inside a `handle` or `route` block. Without them, `.ts` segments may return wrong Content-Type and fail to play.\n\n### Automated Pipeline Script

```bash
#!/bin/bash
# pipeline.sh — Download → HLS → register in DB

VIDEO_URL="$1"
NAME="$2"
OUTPUT_DIR="/var/www/hls/$NAME"

mkdir -p "$OUTPUT_DIR"

# Step 1: Download
yt-dlp -o "$OUTPUT_DIR/source.mp4" "$VIDEO_URL"

# Step 2: HLS convert
ffmpeg -i "$OUTPUT_DIR/source.mp4" \
    -codec: copy \
    -hls_time 10 \
    -hls_list_size 0 \
    -hls_segment_filename "$OUTPUT_DIR/seg-%03d.ts" \
    -f hls "$OUTPUT_DIR/playlist.m3u8"

# Step 3: Register (example MySQL insert)
# mysql -e "INSERT INTO videos (name, hls_url) VALUES ('$NAME', '/hls/$NAME/playlist.m3u8');"

echo "✅ Done: $OUTPUT_DIR/playlist.m3u8"
```

## Hybrid Strategy (Dailymotion + Self-Hosted Fallback)

```txt
                    ┌─────────────────┐
                    │  Upload Video   │
                    └────────┬────────┘
                             │
             ┌───────────────┴───────────────┐
             ▼                               ▼
    ┌──────────────────┐          ┌──────────────────┐
    │  Dailymotion     │          │  Self-Hosted HLS │
    │  (primary)       │          │  (backup)        │
    │                  │          │                  │
    │  + Ads via proxy │          │  + Own ads       │
    │  + Upload limits │          │  + No limits     │
    │  - Limited rate  │          │  - Disk/storage  │
    └────────┬─────────┘          └────────┬─────────┘
             │                            │
             └──────────┬─────────────────┘
                        ▼
              ┌──────────────────┐
              │  User Facing     │
              │  nginx Proxy     │
              │                  │
              │  Dailymotion:    │
              │  reverse proxy   │
              │  or HLS fallback │
              └──────────────────┘
```

Router logic (Pseudocode):

```php
<?php
$video = $db->query("SELECT * FROM videos WHERE id=:id", ['id'=>$_GET['id']]);

if ($video['dailymotion_id']) {
    // Primary: proxy Dailymotion embed (preserves ads)
    header("Location: /proxy/dm/" . $video['dailymotion_id']);
} else {
    // Fallback: serve self-hosted HLS
    echo view('player', ['hls' => $video['hls_url'], 'adTag' => '/ads/vast.xml']);
}
```

## Mobile App Source Hiding (Advanced — Strongest)

Web-based proxy is good, but native apps make source tracing dramatically harder.

> **Caddy alternative:** For the Caddy-based Dailymotion embed/CDN proxy configuration, see `references/caddy-dailymotion-proxy.md`.

Web-based proxy is good, but native apps make source tracing dramatically harder.

### Why Apps Beat Web for Source Hiding

| Aspect | Web (nginx proxy) | Native App (Flutter/Android) |
|--------|:-----------------:|:---------------------------:|
| View Source | ❌ DevTools shows all requests | ✅ Requires decompilation |
| Network trace | ❌ Browser Network tab | ✅ Encrypted/obfuscated traffic |
| HLS URL exposure | ⚠️ Visible in .m3u8 fetch | ✅ In-memory, never persistent |
| Reverse engineering | Low effort | High effort (proguard + obfuscation) |
| Dailymotion detection | Easy (Referer/User-Agent) | Hard (custom TLS fingerprint) |

### Flutter Implementation Pattern

```dart
// 1. Server provides encrypted stream URL
Future<String> getStreamUrl(String dramaId) async {
  final response = await http.get(
    Uri.parse('https://api.ontvkorea.com/stream/$dramaId'),
    headers: {'Authorization': 'Bearer $userToken'},
  );
  // 2. Decrypt in-memory — NEVER log or persist
  final encrypted = response.body;
  final hlsUrl = _decrypt(encrypted, _deviceKey);
  return hlsUrl;  // https://cdn.ontvkorea.com/hls/xxx.m3u8
}

// 3. Feed to player — URL stays in Dart heap only
PlayerController controller = PlayerController();
controller.load(hlsUrl);  // hls.js or better_player
```

### Service Layer Architecture (App → Backend)

```
📱 Flutter App
    │ HTTPS request (no referrer header)
    ▼
🌐 API Server (nginx + PHP/Node)
    │ Validates auth token
    │ Looks up source in DB
    ▼
    ├─ [Dailymotion ID exists]
    │     Generate signed proxy URL → return to app
    │
    └─ [No DM ID — self-hosted HLS]
          Return direct .m3u8 URL → app plays it
```

The API NEVER returns the raw Dailymotion URL. Instead it returns a signed, time-limited proxy URL:
```
https://ontvkorea.com/proxy/dm/VIDEO_ID?token=xxx&expires=yyy
```

### Code Obfuscation

```bash
# Flutter build with obfuscation
flutter build apk --obfuscate --split-debug-info=./debug-info

# This mangles class/method names:
# VideoStreamService → a.b.c
# _decryptKey → d.e
```

### Limitations

- **Decompilation is still possible** — Determined reverse engineers can extract decryption logic
- **Rooted/Jailbroken devices** — SSL pinning + runtime hooking can bypass
- **iOS harder than Android** — Bitcode + FairPlay DRM if you need serious protection
- **App Store review** — Apple may reject apps that "hide" functionality

## Architecture Decision: Web vs App vs Hybrid

| Factor | Web Only | App Only | Web + App Hybrid |
|--------|:-------:|:--------:|:----------------:|
| Source hiding | Poor | Excellent | **Good** (app for video) |
| SEO / Discovery | ✅ Excellent | ❌ Poor | ✅ Web for discoverability |
| Time to build | Fast | Slow | Medium |
| User reach | Anyone with browser | Requires install | Both |
| Ads | All formats | SDK limited | Both |
| **Best for** | News/affiliate content | Video streaming | **Combined site** |

### Recommended: Hybrid (ktownstory-style web + Flutter app)

```
Web:     News articles, Amazon affiliate, drama EPG, "Watch in App" button
App:     Actual video player, HLS streaming, encrypted sources, ads
```

## Server Disk Cleanup (for Flutter/Dev Setup)

When preparing a server for Flutter development or video processing:

```bash
# 1. Find space hogs
du -sh /*/ 2>/dev/null | sort -rh | head -15

# 2. Clean package caches
apt-get clean
pip cache purge
npm cache clean --force

# 3. Remove duplicate/unused SDK installations
# Flutter duplicated: /root/flutter + /opt/flutter → keep one
rm -rf /duplicate/path

# 4. Remove leftover archives
rm -f /opt/*.tar.* /opt/*.zip  # Post-installation cleanup

# 5. Docker cleanup
docker system prune -af  # Remove unused images, build cache

# 6. Truncate logs
find /var/log -name "*.log" -type f -exec truncate -s 0 {} \;
journalctl --vacuum-size=200M

# Expected result: 30-40GB reclaimed on a typical dev server
```

## Pitfalls

- **Dailymotion Referer check** — if you proxy without `proxy_set_header Referer https://www.dailymotion.com`, you get 403
- **Root domain stealth** — Some CDNs (vmwesa.online pattern) have A record only on subdomains, not root. `dig A $DOMAIN` returns nothing but `dig A sub.$DOMAIN` works
- **Dailymotion embed ads** — The pre-roll ad is served from Dailymotion's JS, not the video itself. If you use yt-dlp + self-HLS, **ads are completely stripped**
- **Dailymotion upload via API vs webpage** — API has different (usually stricter) rate limits than web upload
- **VPN provider detection** — Dailymotion may flag known VPN IPs. Use residential proxy or self-hosted VPS for better success
- **Account creation automated** — Gets flagged fast. Better to create 20-30 accounts manually and rotate
- **Disk space for HLS** — 1 hour of 720p video ≈ 1-2 GB as .ts segments. Cache or object storage required for scale
