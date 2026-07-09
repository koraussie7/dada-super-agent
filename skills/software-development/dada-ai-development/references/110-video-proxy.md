# 110 Server Video HTTPS Proxy

> Created: 2026-05-19 | File: `platform_routes.py` — `proxy_tiktok_video()`

## Problem

The Flutter app (Loops video feed) runs on **HTTPS** (`https://privseai.com`). Videos are hosted on the **110 server** (`185.55.240.110:8080`) which only serves **HTTP**. Browsers block **mixed content** — HTTPS pages loading HTTP video sources don't work.

## Solution

Add a **video proxy endpoint** on the DADA-AI FastAPI server that:
1. Receives requests over **HTTPS** (via Caddy reverse proxy)
2. Streams the video from the 110 server (HTTP) in chunks
3. Returns it over **HTTPS** to the Flutter app

## Architecture

```
Flutter App (HTTPS)
    │
    ▼
https://privseai.com/videos/tiktok/{filename}
    │  (Caddy proxy → localhost:8000)
    ▼
DADA-AI Server FastAPI → StreamingResponse
    │  (httpx.AsyncClient, HTTP)
    ▼
http://185.55.240.110:8080/storage/tiktok/{filename}
    │  (nginx → Docker loops-app)
    ▼
Loops Laravel Container (port 8080)
```

## Implementation

### API Endpoint (`app/routers/platform_routes.py`)

```python
import httpx as _httpx

LOOPS_110_STORAGE = os.getenv("LOOPS_110_STORAGE", "http://185.55.240.110:8080/storage")

@router.get("/videos/tiktok/{filename:path}")
async def proxy_tiktok_video(filename: str):
    from fastapi.responses import StreamingResponse
    source_url = f"{LOOPS_110_STORAGE}/tiktok/{filename}"
    try:
        async with _httpx.AsyncClient(timeout=30) as client:
            resp = await client.get(source_url)
            if resp.status_code != 200:
                from fastapi import HTTPException
                raise HTTPException(resp.status_code, "Source not found")
            return StreamingResponse(
                resp.aiter_bytes(),
                media_type=resp.headers.get("content-type", "video/mp4"),
                headers={
                    "Content-Disposition": f'inline; filename="{filename}"',
                    "Access-Control-Allow-Origin": "*",
                    "Cache-Control": "public, max-age=86400",
                }
            )
    except _httpx.RequestError as e:
        from fastapi import HTTPException
        raise HTTPException(502, f"Proxy error: {e}")
```

### Caddy Configuration

Add this to the site block in `/etc/caddy/Caddyfile`:

```caddy
handle /videos/* {
    reverse_proxy localhost:8000
}
```

Then reload with: `caddy reload --config /etc/caddy/Caddyfile`

### `/loops/feed` Integration

Update the loops feed endpoint to return relative proxy URLs instead of direct HTTP:

```python
# In the feed builder:
storage_base = "/videos" if from_110 else VIDEO_HOST
# Results in: /videos/tiktok/kpop_xxx.mp4  (HTTPS-relative)
# Instead of:  http://185.55.240.110:8080/storage/tiktok/kpop_xxx.mp4  (HTTP)
```

## 110 Server Details

| Property | Value |
|----------|-------|
| IP | `185.55.240.110` |
| SSH Key | `/root/.ssh/id_225to110` |
| Laravel App | Docker `loops-app`, port **8080** |
| Video Storage | `/root/loops/storage/app/public/tiktok/*.mp4` (127 files) |
| Laravel Storage URL | `/storage/tiktok/{filename}` |
| Direct Video Access | `http://185.55.240.110:8080/storage/tiktok/{fname}` ✅ 200 OK, video/mp4 |
| Thumbnails (JPG) | ❌ Not available in tiktok/ directory |
| Alt Video Store | `/root/loops/storage/app/public/videos/` (hash-named files) |

## Pitfalls

1. **Mixed content** — If the video URL starts with `http://`, the HTTPS page blocks it. Always serve video URLs through a relative path (`/videos/...`) or HTTPS URL.

2. **Thumbnail fallback** — The 110 server does NOT have `.jpg` thumbnails in the `tiktok/` directory. The `thumb` field in the API response returns text/html (404 page). Either generate thumbnails server-side, or have the Flutter app use the video's first frame.

3. **Bandwidth** — The DADA server acts as a middleman for every video stream. Each play = 2x bandwidth (110→DADA + DADA→client). For high-traffic scenarios, consider:
   - Setting up HTTPS on the 110 server directly
   - Cloudflare as a CDN intermediary
   - Vercel/Cloudflare edge functions

4. **Streaming vs Download** — `StreamingResponse` with `resp.aiter_bytes()` streams chunks as they arrive. The video starts playing before fully downloaded. This is correct for video. Don't use `resp.content` (loads entire file into memory).

5. **Timeout** — `httpx.AsyncClient(timeout=30)`. Large videos (40MB+) may need a higher timeout. The default 30 seconds handles most TikTok-length clips (15-60 sec).

6. **Caddy route ordering** — The `/videos/*` handle block MUST come BEFORE the Flutter SPA fallback `handle { @not_file ... }`. Caddy evaluates handle blocks in order.

## Verification

Use Playwright to confirm the video actually plays in a headless browser (not just that the HTTP response is 200):

```bash
cd /root/DADA-AI/server && source venv/bin/activate
python3 # then run the script in `references/playwright-video-verification.md`
```

See `references/playwright-video-verification.md` for the full test script and expected output.