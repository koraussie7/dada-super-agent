# External Video Linking — 110 Server Loops Integration

> **Server:** `185.55.240.110` (codename: "110")  \
> **App:** Privseai Loops (Laravel/Vue SPA)  \
> **Port:** 8080 (Docker) / 80/443 (nginx)  \
> **Updated:** 2026-05-18 (Implementation) — 2026-05-18 (Method 3 chosen & deployed)

## Server Architecture

```
110 Server (185.55.240.110)
│
├── Laravel App (Docker: loops-app)
│   ├── Port: 8080 (maps to container's nginx :8080)
│   ├── PHP backend + Vue SPA frontend
│   ├── DB: MySQL (Docker: loops-db, port 3306)
│   ├── Redis (Docker: loops-redis)
│   └── Storage: /root/loops/storage/app/public/tiktok/*.mp4
│
├── Other Docker containers
│   ├── loops-scheduler (task scheduling)
│   ├── loops-horizon (queue monitoring)
│   └── loops-redis (cache/queue)
│
└── Other apps (nginx reverse proxy)
    ├── luckydanang.com (Flutter web SPA)
    ├── 3pl.kowinsblue.com (Next.js WMS)
    └── Various subdomains...
```

## Video Content

- **Location:** `/root/loops/storage/app/public/tiktok/`
- **Format:** MP4 files with `kpop_` and `tiktok_` prefixes (e.g., `kpop_7586692862247439647.mp4`)
- **Thumbnails:** Same filename with `.jpg` extension (may not exist for all videos)
- **Public URL:** `http://185.55.240.110:8080/storage/tiktok/{filename}` ✅ (200 OK)
- **Alternate URL:** `http://185.55.240.110:8080/tiktok/{filename}` ✅ (200 OK — symlink in /var/www/html/public)

## API Endpoints on 110 Server

The Laravel app provides authenticated and public API routes (defined in `routes/api.php`):

| Endpoint | Auth | Status | Description |
|----------|------|--------|-------------|
| `GET /api/web/feed` | No | ⚠️ 500 Error | Public video feed (WebPublicController@getFeed) — DB issue |
| `GET /api/v1/feed/for-you` | Yes | ✅ | For-you feed (FeedController@getForYouFeed) |
| `GET /api/v1/feed/following` | Yes | ✅ | Following feed |
| `GET /api/v1/feed/local` | Yes | ✅ | Local feed (alias of for-you) |
| `GET /api/v1/feed/account/{id}` | No | ✅ | Account feed |
| `POST /api/v1/video/like/{id}` | Yes | ✅ | Like video |
| `GET /api/v1/video/{id}` | No | ✅ | Video details |
| `POST /api/v1/studio/upload` | Yes | ✅ | Upload video |

## Approaches to Link to App

### Approach A: DADA Server Proxy (Recommended for now)

The DADA-AI server's `/loops/feed` endpoint (`platform_routes.py`) fetches video metadata and returns it to the Flutter app.

**Current implementation** uses SSH to list files on the 110 server:
```python
result = subprocess.run(
    ["ssh", "-i", "/root/.ssh/id_225to110",
     "-o", "StrictHostKeyChecking=no",
     "-o", "ConnectTimeout=5",
     "root@185.55.240.110",
     "ls /root/loops/storage/app/public/tiktok/*.mp4 2>/dev/null | xargs -n1 basename"],
    capture_output=True, text=True, timeout=10
)
```

**Current video_url** returns `VIDEO_HOST/tiktok/{fname}` where `VIDEO_HOST = "https://dada.privseai.com/videos"`.

**Improvement needed:** The `video_url` should point to the 110 server's direct storage URL:
```python
# Instead of:
"video_url": f"{VIDEO_HOST}/tiktok/{fname}"
# Use:
"video_url": f"http://185.55.240.110:8080/storage/tiktok/{fname}"
```

**Pros:** Minimal code change, real-time, no duplication  
**Cons:** SSH dependency, 110 server must be reachable, hardcoded IP

### Approach B: DADA Server Reverse Proxy

DADA-AI server acts as a transparent reverse proxy for video files from the 110 server. Add a FastAPI endpoint that fetches and streams video bytes:

```python
@app.get("/videos/proxy/{filename}")
async def proxy_video(filename: str):
    url = f"http://185.55.240.110:8080/storage/tiktok/{filename}"
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.get(url)
        return StreamingResponse(resp.aiter_bytes(), media_type="video/mp4")
```

**Pros:** No SSH, single origin for app, hide backend IP  
**Cons:** Double bandwidth, adds latency, server CPU for streaming

### Approach C: Flutter App Direct URL

Flutter app receives direct 110 server URLs and plays them directly:

```dart
// In video player
VideoPlayerController.networkUrl(Uri.parse(
  'http://185.55.240.110:8080/storage/tiktok/kpop_123456789.mp4'
));
```

**Pros:** Simplest, zero server overhead  
**Cons:** Hardcoded IP, CORS issues possible, mixed content (HTTP vs HTTPS warning)

## What Was Implemented (2026-05-18)

**Chosen approach: Method 3 (Flutter App Direct URL)** — the user selected this option.

### Implementation Details

In `platform_routes.py` (`/loops/feed` endpoint):

1. **Added `LOOPS_110_STORAGE` env var** (default: `http://185.55.240.110:8080/storage`):
   ```python
   LOOPS_110_STORAGE = os.getenv("LOOPS_110_STORAGE", "http://185.55.240.110:8080/storage")
   ```

2. **`from_110` flag**: Tracks whether SSH to 110 server succeeded:
   ```python
   from_110 = False
   # ... SSH attempt ...
   if result.returncode == 0 and result.stdout.strip():
       from_110 = True
   storage_base = LOOPS_110_STORAGE if from_110 else VIDEO_HOST
   ```

3. **`source` field**: Each video entry now includes a `source` field so the Flutter app can distinguish:
   ```python
   "source": "110" if from_110 else "local",
   ```

4. **`video_url` / `thumb`** now use `storage_base` instead of fixed `VIDEO_HOST`:
   ```python
   "video_url": f"{storage_base}/tiktok/{fname}",
   "thumb": f"{storage_base}/tiktok/{vid}.jpg",
   ```

### Full Request Flow

```
Flutter App → GET /loops/feed?page=1&limit=20
  → DADA Server SSH into 110 server: ls /root/loops/storage/app/public/tiktok/*.mp4
  → Builds response with direct 110 storage URLs
  → Flutter plays directly: http://185.55.240.110:8080/storage/tiktok/kpop_xxx.mp4 ✅
```

### Verified

- **127 MP4 files** on 110 server at `/root/loops/storage/app/public/tiktok/`
- Direct URL access: HTTP 200, `video/mp4`, ~1.6MB
- Thumbnails NOT available as JPGs in tiktok/ directory (returns text/html 404 page)
- Video files also exist at `/root/loops/storage/app/public/videos/` with hash-based names (internal Laravel naming)

### Known Limitation

- Hardcoded 110 IP in the URL. If the 110 server IP changes or becomes unreachable, videos will break.
- Future improvement: add a reverse-proxy fallback layer in DADA server.
- Thumbnail URLs will need separate handling (no JPG equivalents for tiktok-named files).

## Original Recommended Approach (pre-implementation reference)

Use **Approach A** for now: update `platform_routes.py` `/loops/feed` to return 110 server direct URLs instead of `VIDEO_HOST` URLs. This is the minimal change that makes existing Flutter app work immediately.

If the 110 server becomes unreachable, fall back to Approach B (reverse proxy) with a simple try/except:

```python
try:
    # Try direct 110 URL
    "video_url": f"http://185.55.240.110:8080/storage/tiktok/{fname}"
except:
    # Fall back to local proxy
    "video_url": f"{VIDEO_HOST}/tiktok/{fname}"
```

## Reference

- SSH key: `/root/.ssh/id_225to110`
- Laravel storage: `/root/loops/storage/app/public/` on 110 server
- DADA-AI endpoint: `/loops/feed` in `platform_routes.py`
- Laravel routes: `routes/api.php` (on 110 host, routes inside Docker container at `/var/www/html/routes/api.php`)
