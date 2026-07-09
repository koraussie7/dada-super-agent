# DADA-AI Video Serving Architecture

## Overview

This project runs a TikTok-style short video platform (DADA-AI) on `dada.privseai.com` with a Caddy + FastAPI stack behind Cloudflare. Videos are TikTok/Kpop shorts downloaded via `tikwm.com` API and stored on local disk.

## Server Topology

| Server | IP | Role |
|--------|-----|------|
| 225 (origin) | 185.55.243.225 | Caddy reverse proxy, Flutter web app, FastAPI (port 8000), video files |
| 110 (storage) | 185.55.240.110 | Loops platform (Docker), historical video storage, MySQL |

## Video File Locations

- **225 origin:** `/root/youtube_shorts/` — all video files served by Caddy
- **110 storage:** `/root/loops/storage/app/public/tiktok/` — accessed via SSH tunnel

## Caddy Configuration

Current Caddyfile (`/etc/caddy/Caddyfile`):

```
privseai.com {
    tls /etc/letsencrypt/live/privseai.com/fullchain.pem /etc/letsencrypt/live/privseai.com/privkey.pem
    root * /var/www/privseai/build/web
    file_server

    # API routes → reverse_proxy to FastAPI
    handle /loops/* { reverse_proxy localhost:8000 }
    handle /home/* { reverse_proxy localhost:8000 }
    handle /api/* { reverse_proxy localhost:8000 }
    ...

    # Video files served DIRECTLY (not through API)
    handle_path /videos/tiktok/* {
        root * /root/youtube_shorts
        file_server
    }

    # Flutter SPA fallback
    handle {
        @not_file { not file }
        rewrite @not_file /index.html
        file_server
    }
}

dada.privseai.com {
    tls /etc/letsencrypt/live/privseai.com/fullchain.pem /etc/letsencrypt/live/privseai.com/privkey.pem

    # Video files served directly
    handle_path /videos/tiktok/* {
        root * /root/youtube_shorts
        file_server
    }
    handle /videos/* {
        root * /root/youtube_shorts
        file_server
    }

    # Everything else → API
    handle /* {
        reverse_proxy localhost:8000
    }
}
```

## API Video Feed

The FastAPI at `localhost:8000` provides `/loops/feed` and `/home/feed` endpoints that return video metadata with URLs pointing to `https://privseai.com/videos/tiktok/{filename}`.

The API has two modes:
1. **from_110=True** — SSH to 110 server succeeds, lists files from there, uses `https://privseai.com/videos/tiktok/{fname}` (Caddy serves directly)
2. **from_110=False** — Scans `/root/youtube_shorts/` locally, uses `https://dada.privseai.com/videos/tiktok/{fname}`

Both URLs reach Caddy's file_server, which serves the MP4 directly from disk.

## Video Data Flow

```
Mobile App (Flutter) 
    → http://dada.privseai.com:8000/loops/feed  (API call, port 8000 direct)
    ← Returns JSON with video_url: https://privseai.com/videos/tiktok/file.mp4
    
Video Player (in app)
    → https://privseai.com/videos/tiktok/file.mp4  (via Cloudflare)
    → Cloudflare → Caddy file_server → disk read
    ← Streams MP4 bytes back
```

## Common Issues & Fixes

### HTTP 525 — Cloudflare can't reach origin
- **Check:** `curl -sI https://subdomain.privseai.com/` → 525
- **Cause:** Subdomain not in Caddyfile (Caddy doesn't know the hostname, can't complete TLS handshake)
- **Fix:** Add domain block to Caddyfile, reuse existing Let's Encrypt cert
- **Check backup:** `grep -rn "subdomain" /etc/caddy/Caddyfile.bak*`

### Video not playing in Flutter mobile app
- **Check 1:** Is `dada.privseai.com` in Caddyfile? (The API returns video URLs pointing here when local mode)
- **Check 2:** Does the video file actually exist on disk? `ls -la /root/youtube_shorts/{filename}`
- **Check 3:** Is the file served? `curl -sI https://dada.privseai.com/videos/tiktok/{filename}`
- **Fix:** Caddy file_server or add missing domain block

### API proxy for videos fails
- **Problem:** API endpoint at `/videos/tiktok/{filename}` proxies to `http://185.55.240.110:8080/storage/tiktok/{filename}`
- **Causes:** 110 server returns 403, or nginx blocks direct HTTP access
- **Fix:** Serve from local `/root/youtube_shorts/` via Caddy file_server instead

## Flutter App

The Flutter app lives at `/root/DADA-AI/flutter_app/`. Key files:
- `lib/services/auth_service.dart` — API base URL: `http://dada.privseai.com:8000` (HTTP direct to port 8000)
- `lib/services/home_service.dart` — parses `video_url` from API response
- `lib/services/loops_service.dart` — parses `video_url` from API response

## Troubleshooting Log — Session 2026-05-19

### Symptom
User reported: Flutter mobile app shows video player error ("비디오 #tiktok_7" with retry icon). Videos not playing.

### Checks Performed (in order)

1. **Cloudflare reachability check** → `curl -sI https://dada.privseai.com/videos/tiktok/file.mp4`
   - Result: **HTTP 525** (SSL Handshake Failed)
   - Diagnosis: Cloudflare cannot complete TLS handshake with origin

2. **Caddy running check** → `systemctl status caddy`
   - Result: Caddy Active (running), OK

3. **Caddyfile content check** → `cat /etc/caddy/Caddyfile`
   - Result: **`dada.privseai.com` block MISSING** from current config
   - The `privseai.com` block existed but had no `dada.privseai.com`

4. **Backup Caddyfile check** → `grep -rn "dada.privseai.com" /etc/caddy/Caddyfile.bak*`
   - Result: Found old working config in `Caddyfile.bak.puter` (lines 161-172)
   - Old config served Flutter app from `/root/liberty-web/flutter-app` via `file_server`

5. **Video files existence check** → `ls /root/youtube_shorts/`
   - Result: Files exist (MP4 files named `tiktok_*.mp4`)

6. **API video URL chain check** → Inspected `platform_routes.py`
   - The API at `localhost:8000` returns `video_url: https://dada.privseai.com/videos/tiktok/{fname}`
   - Caddy's `/videos/*` was proxied to `localhost:8000` which has a proxy endpoint
   - That endpoint fetches from `http://185.55.240.110:8080/storage/tiktok/{fname}`

7. **Storage server check** → `curl -sI http://185.55.240.110:8080/storage/tiktok/`
   - Result: **HTTP 403 Forbidden** (nginx blocking)
   - SSH check: `ssh root@185.55.240.110 ls` → files exist, but HTTP access blocked

### Root Causes (two independent issues)

| Issue | Why | Effect |
|-------|-----|--------|
| `dada.privseai.com` missing from Caddyfile | Was accidentally removed during a Caddyfile edit | **HTTP 525** — Cloudflare can't reach origin |
| `/videos/*` → `reverse_proxy` → API proxy → 110 server 403 | API proxy endpoint designed to proxy from 110 storage server, but 110's nginx blocks HTTP | Video bytes never arrive, player shows error |

### Fix Applied

1. **Added `dada.privseai.com` block** to Caddyfile with TLS from existing Let's Encrypt cert
2. **Changed `/videos/*` from reverse_proxy to file_server** — serves MP4 files directly from `/root/youtube_shorts/`
3. Applied fix to BOTH `privseai.com` and `dada.privseai.com` blocks

### Verification

```bash
# Direct Caddy file serving (via Cloudflare)
curl -sI "https://dada.privseai.com/videos/tiktok/tiktok_7081578157937020162.mp4"
# ✅ HTTP/2 200, content-type: video/mp4, content-length: 4438577, cf-cache-status: MISS

# Multiple files tested
for f in $(ls /root/youtube_shorts/tiktok_*.mp4 | head -3); do
  fname=$(basename "$f")
  curl -so /dev/null -w "HTTP %{http_code}, %{size_download} bytes, %{time_total}s\n" \
    "https://dada.privseai.com/videos/tiktok/$fname"
done
# ✅ All 3 files: HTTP 200, 0.08-0.38s response
```

### Key Lessons
- **HTTP 525 means the subdomain is not configured in Caddy** — don't look for 404/502
- **Backup Caddyfiles are the first place to check** when a previously-working subdomain breaks
- **Caddy file_server is better than API proxy for video serving** — zero app overhead, proper range requests, Cloudflare cacheable
- **Always check the full chain**: Cloudflare → Caddy → backend, verify each hop independently
- **The API returning a URL ≠ the URL working** — the API constructs URLs independently of whether Caddy actually serves them

## Related Topics
- Cloudflare proxy mode (orange/grey cloud) and its impact on Let's Encrypt
- Caddy `handle_path` vs `handle` for video serving
- TikTok video download via `tikwm.com` API
