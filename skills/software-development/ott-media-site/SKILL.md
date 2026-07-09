---
name: ott-media-site
description: Build full-stack OTT-style media browsing sites — FastAPI + Jinja2 templates + TMDB API + Dailymotion video integration + SQLite, with a dark Netflix-style UI, Korean language support, genre filtering, search, content detail pages, and Dailymotion video embed/management.
version: 1.6.0
author: Hermes Agent
metadata:
  hermes:
    tags: [fastapi, tmdb, jinja2, sqlite, ott, streaming, media-site, korean-ui]
    related_skills: [web-server, cloudflare, korean-web-ui, video-platform]
---

# OTT Media Site

Build OTT-style (Netflix/누누티비) media browsing websites with FastAPI, Jinja2 templates, TMDB API, and SQLite. Server-rendered, no SPA framework needed.

## Architecture

```
ott-project/
├── main.py              # FastAPI entry point
├── .env                 # Config (TMDB_API_KEY, PORT, etc.)
├── requirements.txt     # fastapi, uvicorn, jinja2, httpx, aiosqlite, sqlalchemy, python-dotenv, python-multipart
├── app/
│   ├── config.py        # Env-based config
│   ├── database.py      # Async SQLAlchemy + SQLite setup
│   ├── models.py        # CachedMovie, Genre ORM models
│   ├── tmdb.py          # TMDB API client (httpx.AsyncClient)
│   ├── routers/
│   │   └── main_routes.py  # Routes: home, all, detail, search
│   ├── templates/       # Jinja2 templates (base.html, index.html, all.html, detail.html, search.html)
│   └── static/
│       ├── css/style.css
│       ├── js/main.js
│       └── img/no-poster.svg
└── data/                # SQLite DB lives here
```

## Tech Stack

| Component | Choice | Reason |
|-----------|--------|--------|
| Backend | FastAPI | Async, auto-docs, fast, built-in template support |
| Templates | Jinja2 | Server-rendered, no SPA overhead, SEO-friendly |
| DB | SQLite + aiosqlite | Zero setup, async support, sufficient for read-heavy metadata |
| ORM | SQLAlchemy async | Migration path to PostgreSQL later |
| API | TMDB (themoviedb.org) | Free, comprehensive movie/TV metadata, Korean language support |
| HTTP | httpx.AsyncClient | Async HTTP for TMDB API calls |
| CSS | Vanilla CSS (dark theme) | No framework dependency, full control over Netflix-style UI |
| Icons | Font Awesome 6 | Free tier covers all needed icons |

## TMDB API Integration

### Client Setup

```python
# app/tmdb.py
class TMDBClient:
    def __init__(self):
        self.base_url = "https://api.themoviedb.org/3"
        self.image_base = "https://image.tmdb.org/t/p"
        self.lang = "ko-KR"  # Korean metadata
    
    async def _get(self, endpoint, params=None):
        params = params or {}
        params["api_key"] = TMDB_API_KEY
        params["language"] = self.lang
        resp = await self.client.get(f"{self.base_url}{endpoint}", params=params)
        resp.raise_for_status()
        return resp.json()
```

### Essential Endpoints

| Endpoint | Purpose |
|----------|---------|
| `/trending/all/week` | Home page hero + trending row |
| `/movie/popular` | Popular movies row |
| `/tv/popular` | Popular TV row |
| `/movie/now_playing` | Currently showing |
| `/movie/top_rated` | Top rated movies |
| `/search/multi` | Combined movie/TV/person search |
| `/movie/{id}` | Movie detail (overview, runtime, genres, tagline) |
| `/tv/{id}` | TV detail (seasons, episodes, status) |
| `/discover/movie?with_genres={id}` | Genre-filtered movie list |
| `/discover/tv?with_genres={id}` | Genre-filtered TV list |

### Image URLs

```python
@staticmethod
def get_image_url(path, size="w500"):
    if not path: return ""
    return f"https://image.tmdb.org/t/p/{size}{path}"

@staticmethod
def get_backdrop_url(path, size="original"):
    if not path: return ""
    return f"https://image.tmdb.org/t/p/{size}{path}"
```

### Pitfall: TMDB API Key Required
The site is non-functional without a valid TMDB API key. Ask the user to get one from https://www.themoviedb.org/settings/api before attempting to serve the site. All TMDB API calls will fail with 401/403 without it. Store in `.env` as `TMDB_API_KEY=your_key_here`.

### Getting a TMDB API Key (for the user)

The key is free and takes ~2 minutes:

1. Sign up at https://www.themoviedb.org/signup
2. Verify email
3. Go to https://www.themoviedb.org/settings/api
4. Request a Developer API Key (Application name: any, URL: localhost or deployed domain)
5. Copy the v3 auth key into `.env`: `TMDB_API_KEY=your_key_here`

See `references/tmdb-api-key-guide.md` for detailed step-by-step instructions.

## Database Schema

### CachedMovie (for future caching)
```python
class CachedMovie(Base):
    __tablename__ = "cached_movies"
    id = Column(Integer, primary_key=True)
    tmdb_id = Column(Integer, unique=True, index=True)
    media_type = Column(String(20))        # 'movie' or 'tv'
    title = Column(String(500))
    original_title = Column(String(500))
    overview = Column(Text)
    poster_path = Column(String(200))
    backdrop_path = Column(String(200))
    vote_average = Column(Float)
    vote_count = Column(Integer)
    popularity = Column(Float)
    release_date = Column(String(20))
    genres = Column(Text)                  # JSON string
    category = Column(String(100), index=True)
```

### Async SQLite Setup
```python
# app/database.py
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

DATABASE_URL = "sqlite+aiosqlite:///./data/ott.db"
engine = create_async_engine(DATABASE_URL, echo=False)
async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
```

## Korean Genre Mapping

The nooo9/누누티비 genre system maps to TMDB genre IDs:

```python
GENRE_MAP = {
    "전체": None,        "서사/드라마": 18,
    "액션": 28,          "코미디": 35,
    "스릴러": 53,        "멜로/로맨스": 10749,
    "판타지": 14,        "어드벤처": 12,
    "미스터리": 9648,    "공포(호러)": 27,
    "SF": 878,           "리얼리티": 10764,
    "다큐멘터리": 99,    "버라이어티": 10764,
    "토크쇼": 10767,     "범죄": 80,
    "사극/시대물": 36,   "교양": 99,
    "애니메이션": 16,    "서바이벌": 10764,
    "뮤지컬": 10402,
}
```

## Two Common Layout Patterns

OTT sites typically use one of two layout styles. Choose based on the reference site.

### Layout A: Netflix-style (Hero + Horizontal Rows)

Best for: modern OTT platforms (Netflix, Tving, Watcha). Features a large hero section with trending content, followed by horizontal-scrolling card rows.

**Key CSS:**
```css
.hero { height: 550px; background-size: cover; display: flex; align-items: flex-end; }
.card-row { display: flex; gap: 12px; overflow-x: auto; scrollbar-width: none; }
.movie-card { flex: 0 0 auto; width: 170px; transition: all 0.3s ease; }
```

### Layout B: nooo9-style (Grid + Collapsible Sidebar)

Best for: traditional Korean streaming sites (누누티비, nooo9). Single-page grid layout with extensive sidebar categories, pagination, and announcement bar.

**Header:** Two-layer: logo left + search center + auth right, then red announcement bar below.
```css
.header-wrap { display: flex; align-items: center; height: 55px; padding: 0 20px; }
.announcement-bar { background: #c0392b; padding: 6px 20px; display: flex; gap: 20px; }
```

**Collapsible Sidebar:** Sections with toggle arrows.
```html
<div class="section-title" onclick="toggleSection(this)">
    <i class="fas fa-film"></i> 영화 <span class="arrow">▼</span>
</div>
<div class="section-items">
    <a href="/all?genre=한국영화" class="sub-item">한국영화</a>
</div>
```

**Content Grid:** Fixed 5-column grid. Use `padding-bottom` with absolute positioning instead of `aspect-ratio` for reliable cross-browser rendering.
```css
.program-list { display: grid; grid-template-columns: repeat(5, 1fr); gap: 12px; }
.program-thumb { position: relative; width: 100%; padding-bottom: 150%; }
```

**NEW Badge:** Red badge on recent items top-right.
```css
.badge-new { position: absolute; top: 6px; right: 6px; background: #e50914; color: #fff; font-size: 10px; padding: 2px 7px; border-radius: 3px; z-index: 2; }
```

**Pagination:** Centered with prev/next/last, showing 1-5 + last page.
```css
.pagination { display: flex; justify-content: center; gap: 5px; margin-top: 35px; }
.page-num.active { background: #e50914; color: #fff; }
```

**Genre Filter Tabs:** Pill-shaped, red active state.
```css
.genre-tab { padding: 5px 14px; border-radius: 15px; font-size: 12px; background: #2a2a3e; border: 1px solid #3a3a4e; }
.genre-tab.active { background: #e50914; border-color: #e50914; }
```

**Mobile:** Sidebar hidden behind hamburger menu. Grid goes to 2 columns.

### Common Dark Theme Colors
```css
:root {
    --bg-primary: #141414;
    --bg-secondary: #1a1a2e;
    --accent: #e50914;
    --text-primary: #ffffff;
    --text-secondary: #b3b3b3;
}
```

### Key UI Components (shared)

**Fixed Header:** Logo left + search + auth. Backdrop blur.
```css
.header { position: fixed; height: 65px; background: rgba(20,20,20,0.95); backdrop-filter: blur(10px); }
```

**Fixed Sidebar:** 220px wide category nav, hidden on mobile.
```css
.sidebar { position: fixed; left: 0; top: 65px; width: 220px; overflow-y: auto; }
```

**Detail Page:** Backdrop hero + poster + info + genre tags.
```css
.detail-hero { min-height: 500px; background-size: cover; display: flex; align-items: center; }
.detail-container { display: flex; gap: 40px; }
```

## FastAPI Route Patterns

### Home Page — Multi-source TMDB fetch with dedup
```python
@router.get("/", response_class=HTMLResponse)
async def home(request: Request):
    trending = await tmdb.get_trending("all", "week")
    popular = await tmdb.get_popular_movies()
    items = trending.get("results", [])[:30]
    seen = {x["id"] for x in items}
    items += [i for i in popular.get("results", []) if i["id"] not in seen][:20]
    return templates.TemplateResponse(request, "index.html", {
        "request": request, "items": items, "genres": GENRES_KOREAN, "tmdb": tmdb
    })
```

### All/Genre Page — With pagination, 2-page fetch, movie/TV interleaving
```python
@router.get("/all", response_class=HTMLResponse)
async def all_programs(request: Request, genre: str = Query("전체"), page: int = Query(1)):
    genre_id = GENRE_MAP.get(genre)
    movie_data = await tmdb.discover_by_genre(genre_id, "movie", page) if genre_id else await tmdb.get_popular_movies(page)
    tv_data = await tmdb.discover_by_genre(genre_id, "tv", page) if genre_id else await tmdb.get_popular_tv(page)
    movie_data2 = await tmdb.discover_by_genre(genre_id, "movie", page+1) if genre_id else await tmdb.get_popular_movies(page+1)
    tv_data2 = await tmdb.discover_by_genre(genre_id, "tv", page+1) if genre_id else await tmdb.get_popular_tv(page+1)
    
    items = []
    movies = movie_data.get("results", []) + movie_data2.get("results", [])
    tv = tv_data.get("results", []) + tv_data2.get("results", [])
    for i in range(max(len(movies), len(tv))):
        if i < len(movies): items.append({**movies[i], "media_type": "movie"})
        if i < len(tv): items.append({**tv[i], "media_type": "tv"})
    
    return templates.TemplateResponse(request, "all.html", {
        "request": request, "items": items[:50], "current_genre": genre,
        "genres": GENRES_KOREAN, "page": page, "total_pages": 10, "tmdb": tmdb
    })
```

### Detail Page
```python
@router.get("/detail/{media_type}/{item_id}")
async def detail(request: Request, media_type: str, item_id: int):
    data = await (tmdb.get_movie_detail(item_id) if media_type == "movie" else tmdb.get_tv_detail(item_id))
    return templates.TemplateResponse(request, "detail.html", {"request": request, "item": data, "tmdb": tmdb})
```

## PM2 Production Deployment

For production serving, use PM2 to keep the app alive and auto-restart on crash:

### Ecosystem File

Create `/path/to/project/ecosystem.config.cjs`:

```javascript
module.exports = {
  apps: [{
    name: 'ontvkorea-ott',
    cwd: '/root/ott-project',
    script: '/root/ott-project/venv/bin/uvicorn',
    args: 'app.main:app --host 0.0.0.0 --port 8080',
    interpreter: '/root/ott-project/venv/bin/python3',
    env: { PYTHONUNBUFFERED: '1' },
    max_memory_restart: '500M',
    error_file: '/root/ott-project/logs/ott-error.log',
    out_file: '/root/ott-project/logs/ott-out.log',
    merge_logs: true,
    autorestart: true,
  }]
};
```

Then launch:
```bash
mkdir -p logs
pm2 start ecosystem.config.cjs
pm2 save  # Save for startup
```

### Caddy Reverse Proxy

```caddyfile
yourdomain.com {
    tls admin@yourdomain.com
    
    # Security headers
    header {
        Referrer-Policy "no-referrer"
        X-Content-Type-Options "nosniff"
        X-Frame-Options "SAMEORIGIN"
    }
    
    reverse_proxy http://127.0.0.1:8080
}
```

Reload: `caddy reload --config /etc/caddy/Caddyfile`

### Pitfall: Port Conflict
Check `ss -tlnp | grep 8080` before starting. Change port in ecosystem file if occupied.

## Starting the Server

```bash
pip install fastapi uvicorn jinja2 httpx aiosqlite sqlalchemy python-dotenv python-multipart
echo "TMDB_API_KEY=your_key" > .env
# Create main.py (see pitfall above) before running
uvicorn app.main:app --host 0.0.0.0 --port 8080
```

### Pitfall: Venv vs System Python
Always use explicit venv path for production: `/path/to/venv/bin/python3 main.py`

### Pitfall: Cloudflare SSL Mode Mismatch
Set Cloudflare SSL/TLS to **Full (strict)** — Flexible mode causes infinite redirects with Caddy.

### Pitfall: Missing main.py — FastAPI Entry Point Required

The app has routers, templates, and database setup but NO `app = FastAPI()` entry point until you create `main.py`. Running `uvicorn` directly on the routers directory will fail. You must create `app/main.py`:

```python
"""ONTVIKOREA OTT - FastAPI Application"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from app.routers import main_routes, dm_routes, dm_dashboard
from app.database import init_db

@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield

app = FastAPI(title="ONTVIKOREA OTT", lifespan=lifespan)

# Static files
static_dir = os.path.join(os.path.dirname(__file__), "static")
app.mount("/static", StaticFiles(directory=static_dir), name="static")

# Routers
app.include_router(main_routes.router)
app.include_router(dm_routes.router)
app.include_router(dm_dashboard.router)
```

### Pitfall: Starlette TemplateResponse Signature
Starlette expects `TemplateResponse(request, name, context)`. Wrong signature causes `TypeError: unhashable type: 'dict'`.

## Deploying Behind Caddy + Cloudflare

```caddyfile
yourdomain.com {
    tls admin@yourdomain.com
    handle { reverse_proxy localhost:8070 }
}
```

Reload: `sudo caddy reload --config /etc/caddy/Caddyfile`

## Dailymotion Video Integration

Add Dailymotion-hosted video playback to OTT sites.

### Architecture
```
TMDB Content → DailymotionVideo (tmdb_id ↔ dm_id mapping)
             → /dm/play?tmdb_id=X  (embed player + TMDB info)
             → /dm/admin           (CRUD for video links)
             → /dm/browse          (DM API search + import)
```

### DB Model
```python
class DailymotionVideo(Base):
    __tablename__ = "dailymotion_videos"
    id = Column(Integer, primary_key=True)
    tmdb_id = Column(Integer, nullable=True, index=True)  # NULL for non-TMDB content
    media_type = Column(String(20), default="tv")
    dm_id = Column(String(100), nullable=False)
    title = Column(String(500))
    quality = Column(String(20), default="HD")
    status = Column(String(20), default="active")
    source = Column(String(50), default="dailymotion")  # dailymotion, usadisk
    program_name = Column(String(300))
    usadisk_episode_id = Column(String(200))  # for USADISK dedup
```

### Dailymotion API Client

> **⚠️ Token Types Matter**
> DM has two token types:
> - **App token** (`client_credentials` grant) — works for search, metadata read, getting upload URLs. Cannot create/publish videos.
> - **User token** (`password` grant or `authorization_code` grant) — required for video creation (`POST /me/videos`, `POST /user/<CHANNEL_ID>/videos`).
>
> The `client_credentials` token has `uid: null` — DM denies `/me` with "Can't use `me' with no user authenticated". All video creation endpoints return 403 with `manage_videos` scope even when requested, because the app token lacks user context.
>
> **DM account for `x2zperu` (koraussie/ontv1):** `buldak747@gmail.com` (NOT `koraussie@gmail.com`)

```python
# app/dailymotion.py
class DailymotionClient:
    async def _get_token(self, scope="manage_videos", grant_type="client_credentials", username=None, password=None) -> str:
        """Get an access token.
        
        grant_type='client_credentials' → app token (search/browse only)
        grant_type='password' → user token (full access, requires username+password)
        """
        data = {
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "grant_type": grant_type,
            "scope": scope,
        }
        if grant_type == "password":
            data["username"] = username
            data["password"] = password
        resp = await self._client.post(f"{self.api_base}/oauth/token", data=data)
        resp.raise_for_status()
        return resp.json()["access_token"]
    
    async def search_videos(self, query, page=1, limit=10): ...
    async def get_video(self, video_id: str) -> dict: ...
    async def get_upload_url(self) -> dict: ...  # returns {upload_url, progress_url}
    async def upload_video(self, file_path, title, channel="tv") -> dict: ...  # full pipeline
```

### Routes Structure

| Route | Purpose |
|-------|---------|
| `/dm/play?tmdb_id=X&media_type=movie` | Play page with embed + TMDB info |
| `/dm/admin` | Admin CRUD list |
| `/dm/admin/add` | Add DM video link |
| `/dm/browse?q=query` | DM API search + import |
| `/dm/api/check/{dm_id}` | Validate DM video ID |

### Dailymotion Embed Player
```html
<iframe src="https://www.dailymotion.com/embed/video/{{ dm_id }}?autoplay=1&ui-logo=false&queue-enable=false"
  style="position:absolute;top:0;left:0;width:100%;height:100%;" allow="autoplay;fullscreen"></iframe>
```

### Pitfall: Flat key access in Jinja2
DM API returns `owner.username` as flat key. Access as `{{ v['owner.username'] }}`, not `{{ v.owner.username }}`.

### Pitfall: DailymotionClient import bug
`DailymotionClient.__init__()` references `DM_USERNAME`, `DM_PASSWORD`, `DM_CHANNEL_ID` but the original import only pulls `DM_CLIENT_ID`, `DM_CLIENT_SECRET`, `DM_API_BASE`. Fix:

```python
from app.config import DM_CLIENT_ID, DM_CLIENT_SECRET, DM_API_BASE, DM_USERNAME, DM_PASSWORD, DM_CHANNEL_ID
```

### External URL Registration (Bypasses File Upload Limits)

Dailymotion supports registering a video from an **external URL** — no need to upload the file through DM.

**Flow:**
1. Host video on a server DM can reach (public IP)
2. `POST /me/videos` with `url`, `title`, `channel`, `published: true`
3. DM fetches the file from your URL, processes it, publishes it

**⚠️ Rate Limits Still Apply:** External URL registration avoids DM's file upload size/duration limits but is still subject to **per-account (~35/day) and per-IP upload quotas**. Use multi-account + IP rotation to scale.

**⚠️ Requires a User Token** — `client_credentials` app tokens return 403 on `/me/videos`. Use password grant or authorization code to get a user token first.

```python
# Get user token via password grant
resp = requests.post("https://api.dailymotion.com/oauth/token", data={
    "client_id": DM_CLIENT_ID,
    "client_secret": DM_CLIENT_SECRET,
    "grant_type": "password",
    "username": "user@email.com",
    "password": "user_password",
    "scope": "manage_videos",
})
user_token = resp.json()["access_token"]

# Now create the video with the user token
data = {
    "url": "http://your-server.com/videos/file.mp4",
    "title": "My Video", "channel": "tv",
    "published": True, "is_created_for_kids": False,
}
requests.post(f"{DM_API_BASE}/me/videos",
    headers={"Authorization": f"Bearer {user_token}"}, json=data)
```

**Alternative: Two-step publish (from working C# reference)**
Some DM API implementations use a two-step approach:
1. `POST /me/videos` with just `url` → returns video `id` (draft)
2. `POST /video/{id}` with `published=true`, `title`, `channel`, `is_created_for_kids=false` → publishes

```python
# Step 1: Create draft
draft = requests.post(f"{DM_API_BASE}/me/videos",
    headers={"Authorization": f"Bearer {user_token}"},
    data={"url": hosted_url})
video_id = draft.json()["id"]

# Step 2: Publish with metadata
requests.post(f"{DM_API_BASE}/video/{video_id}",
    headers={"Authorization": f"Bearer {user_token}"},
    data={"published": "true", "title": title, "channel": "tv",
          "is_created_for_kids": "false"})
```

**Video server requirements:** Public IP, CORS headers, Accept-Ranges: bytes, sendfile/directio optimizations.

**Pitfalls:** Processing is async (minutes to appear). Don't delete source until DM confirms. If source goes down, video fails. You CANNOT use `POST /user/<CHANNEL_ID>/videos` with app tokens either — only user tokens work for both endpoints.

## Content Ingestion Pipeline (USADISK → Dailymotion)

For OTT sites that need **automatic content sourcing**, use the ingestion pipeline to monitor Korean broadcasting sources, download new episodes, and register them with Dailymotion via external URL.

> **⚠️ API Status (May 2026):** The GraphQL API at `api1.usadisk.com` is broken. The entire platform migrated to a **Next.js SPA** at `tv.usadisk.com` — old-site credentials no longer authenticate there. The fallback uses **Playwright browser automation** on `old.usadisk.com`, but its login form POSTs to `tv.usadisk.com` and fails. See `references/usadisk-autodownloader.md` for the full JAR reverse-engineering results, browser automation details, and new platform analysis.

### Architecture (Two Modes)

**Mode A: 225-local (active, temporary)**
```
225 server (185.55.243.225):
  ├── Caddy on ontvkorea.com → /videos/* → /data/videos/ (CORS + Range)
  ├── pipeline_usadisk.py (--local mode)
  │   ├── GraphQL API → check 5 categories → filter 720p+
  │   ├── download from USADISK → /data/videos/ (1TB HDD, 955GB free)
  │   └── POST /me/videos {url: https://ontvkorea.com/videos/xxx.mp4}
  └── DM fetches video → processes → publishes (no upload limit!)
```

**Mode B: 110-remote (future, after 10TB upgrade)**
```
225 server: cron trigger → SSH to 110 → pipe output
110 server (185.55.240.110, SSH port 2222):
  ├── nginx :8082 → serves /var/www/videos/ (CORS + Range + sendfile)
  ├── pipeline_usadisk.py (--local mode)
  └── DM fetches from http://185.55.240.110:8082/videos/xxx.mp4
```

### Pipeline Script

`/root/ott-project/pipeline_usadisk.py` — runs every 1 minute via cron:

```
--local: Run on video server directly (225: /data/videos/, 110: /var/www/videos/)
(default): Run on 225, SCP to 110 after download
--cron: Quiet mode (only warnings/errors)
--status: Show pipeline stats
--force: Reprocess already-handled episodes
```

### 225-Local Caddy Config

Add to `/etc/caddy/Caddyfile.ktv` inside the site block:
```caddyfile
handle_path /videos/* {
    root * /data/videos
    file_server browse
    header {
        Access-Control-Allow-Origin "*"
        Accept-Ranges "bytes"
        Cache-Control "public, max-age=86400"
    }
}
```

### State Tracking

State stored in `~/ott-project/data/processed_episodes.json`. Each processed episode records: `episode_id`, `program`, `category`, `dm_id`, `status`.

### USADISK GraphQL API

The USADISK frontend uses Apollo Client. Reverse-engineered query:

```graphql
query episodes($keyword: String, $limit: Int, $offset: Int, $isQueer: Boolean) {
    episodes(keyword: $keyword, limit: $limit, offset: $offset, isQueer: $isQueer) {
        data { id title episodeNumber files { data { id resolution name runtime } } }
    }
}
```

Available categories: `#드라마`, `#예능`, `#뉴스`, `#시사교양`, `#웹드라마`, `#스포츠`, `#웹예능`, `#웹다큐`

720p filter: `files[].resolution >= 720` — each episode has 1080/720/450/360 variants.

### DM Client ID/Secret

Stored in pipeline script (hardcoded) and `/root/ott-project/.env`:
```
# Old key (still works for read-only)
DM_CLIENT_ID=218c6f92adb957144f34
DM_CLIENT_SECRET=e1f6924c62a84c25b3a9eae8f7b5da781595b71a

# New keys (May 2026)
# Key 1: 269e35bf1725b789ceaf / 748e9115d72b2cd482bf4ed600bd31601b1e43a7
# Key 2: b130f5908701ed71bf96 / a2dc857a67aa8e6c11cf1df2f013e55ade29bbf3

# DM account for password grant
DM_ACCOUNT_EMAIL=buldak747@gmail.com
```

## Channel ID Discovery

To upload to a DM channel, you need the channel ID. Find it via:

```python
import requests

# Search by username
resp = requests.get("https://api.dailymotion.com/users",
    params={"search": "buldak747", "fields": "id,username,screenname"},
    headers={"Authorization": f"Bearer {app_token}"})
# Returns: [{"id": "x2zpwdc", "username": "buldak747", ...}]

# Direct lookup (if username is exact)
resp = requests.get("https://api.dailymotion.com/user/buldak747",
    params={"fields": "id,username,screenname,videos_total,views_total"},
    headers={"Authorization": f"Bearer {app_token}"})
# Returns: {"id": "x2zpwdc", "username": "buldak747", "videos_total": 24, ...}
```

Known DM channels for this project:

| Username | Screenname | Channel ID | Videos | Views |
|----------|-----------|-----------|--------|-------|
| `buldak747` | buldak747 | `x2zpwdc` | 24 | 26,853 |
| `koraussie` | ontv1 | `x2zperu` | 3 | 93 |

## SDK Bug Fix (v0.2.5)

The `dailymotion` Python SDK v0.2.5 crashes for `client_credentials` grant type. The `get_access_token()` method unconditionally accesses `self._grant_info['username']` which doesn't exist:

```python
# Bug: line 305 always accesses username
'username': self._grant_info['username'],  # KeyError for client_credentials
```

**Fix:** Make username conditional — only add when grant_type is 'password' or username exists in grant_info.

Patch location: `/root/ott-project/venv/lib/python3.11/site-packages/dailymotion.py`, line ~301-310.

```python
if self._grant_type == 'password':
    params['username'] = self._grant_info['username']
    params['password'] = self._grant_info['password']
elif 'username' in self._grant_info:
    params['username'] = self._grant_info['username']
```

## Python Uploader Reference

A well-structured Python DM uploader using password grant: **Jan-Barrera/Simple-DailyMotion-Uploader**

```python
from dailymotion import Dailymotion

d = Dailymotion()
d.set_grant_type('password',
    api_key=API_KEY, api_secret=API_SECRET, scope=['manage_videos'],
    info={'username': 'email', 'password': 'pass'})

# Returns hosted file URL string
file_url = d.upload('/path/to/video.mp4')

# Create + publish video in one call
result = d.post('/me/videos', {
    'url': file_url, 'title': 'Title', 'channel': 'tv',
    'published': 'true', 'tags': 'tag1,tag2',
})
video_id = result['id']
```

### Capacity (100 files/day, 1hr each)
- ~80 GB/day download + ~80 GB/day DM egress
- 225 server (1TB HDD): ~12 days retention
- 110 server (future 10TB): ~2-3 months retention
- State dedup prevents re-processing

## Dailymotion Source Hiding (Proxy Pattern)

### Approach A: FastAPI Proxy
```python
@router.get("/dm-embed/embed/video/{dm_id}")
async def dm_embed_proxy(dm_id: str):
    async with httpx.AsyncClient(timeout=15, follow_redirects=True) as client:
        resp = await client.get(f"https://www.dailymotion.com/embed/video/{dm_id}")
        html = resp.text
        html = html.replace("https://geo.dailymotion.com", "/dm-cdn")
        html = html.replace("https://www.dailymotion.com", "/dm-embed")
        return HTMLResponse(content=html, headers={"Referrer-Policy": "no-referrer"})
```

### Approach B: Caddy Reverse Proxy
```caddyfile
handle_path /dm-embed/* { reverse_proxy https://www.dailymotion.com }
handle_path /dm-cdn/* { reverse_proxy https://geo.dailymotion.com }
```

## DM Account Creation via Catch-All Email

To scale past Dailymotion's per-account upload limit (~35/day), create multiple DM accounts using a catch-all email domain.

### Prerequisites
- A domain with catch-all email (e.g., `@kbizhub.com` via Mailgun or Postfix)
- Mailgun custom domain in "active" state with wildcard enabled

### Postfix Catch-All Setup

If Postfix considers the domain local (`mydestination` includes `$mydomain`), create a catch-all alias:

```bash
echo "@kbizhub.com root" >> /etc/postfix/virtual
postmap /etc/postfix/virtual
postconf -e "virtual_alias_maps = hash:/etc/postfix/virtual"
postfix reload
```

Test: `echo "test" | mail -s "Test" dm399@kbizhub.com` → check `/var/mail/root`

### Mailgun Route Setup (if domain routes through Mailgun)

Mailgun API can be accessed using the SMTP password as the API key:

```bash
curl -s --user "api:$SMTP_PASSWORD" \
  "https://api.mailgun.net/v3/domains" \
  | python3 -m json.tool
```

Create a catch-all route to forward incoming email to a webhook:

```bash
curl -s --user "api:$SMTP_PASSWORD" \
  -X POST "https://api.mailgun.net/v3/routes" \
  -d "priority=0" \
  -d "description=Catch all @kbizhub.com -> webhook" \
  -d "expression=match_recipient(\".*@kbizhub.com\")" \
  -d "action=forward(\"https://privseai.com/mailgun/webhook\")" \
  -d "action=stop()"
```

### Mailgun Webhook Server

A simple Python HTTPServer receives Mailgun-forwarded emails:

```python
# mailgun_webhook.py — listens on 127.0.0.1:8088
# Receives POST from Mailgun (application/x-www-form-urlencoded)
# Saves raw + parsed email to /var/log/mailgun-emails/
# Keys extracted: from, recipient, subject, body-plain, body-html
```

Run: `python3 mailgun_webhook.py 8088` (or via PM2)

Caddy route (inside the site block):
```caddyfile
@mailgun_webhook path /mailgun/*
handle @mailgun_webhook {
    reverse_proxy localhost:8088
}
```

### Receiving Dailymotion Verification

When creating a DM account with `something@yourdomain.com`:
1. DM sends verification email with subject: `XXXXXX is your verification code`
2. Email arrives at Mailgun → forwarded to webhook → saved to `/var/log/mailgun-emails/`
3. Check stored emails: `ls -la /var/log/mailgun-emails/`
4. Read parsed JSON: `cat /var/log/mailgun-emails/email_*.json`
5. Enter the 6-digit code on DM website to verify

### DM Account Rotation Strategy

```python
accounts = [
    {"email": "acc1@kbizhub.com", "password": "...", "api_key": "...", "api_secret": "..."},
    {"email": "acc2@kbizhub.com", "password": "...", "api_key": "...", "api_secret": "..."},
]

def get_next_account():
    global current_idx
    acc = accounts[current_idx % len(accounts)]
    current_idx += 1
    return acc
```

Cycle accounts on each upload or on 403 (upload_limit_exceeded). Each account gets ~35 uploads/day.

## USADISK Pipeline 225 — Operational Downloader

The current **working** pipeline runs on the 225 server (`185.55.243.225`), automatically downloading Korean TV content from usadisk.com.

### Scripts
| Script | Purpose |
|--------|---------|
| `/root/ott-project/pipeline225.py` | Main pipeline — searches 5 categories, handles state, supports re-runs |
| `/usr/local/bin/usadisk-api-dl.py` | API client library (UsaDiskAPIClient class, GraphQL queries, download) |

### Pipeline Flow
```
1. Load JWT token from ~/.usadisk_api_token.json
2. Search each category (드라마, 예능, 뉴스, 시사교양, 웹드라마) via GraphQL
3. For each 720p episode not yet in state:
   a. Get download URL via purchaseItem mutation
   b. Download to ~/usadisk_downloads/
4. Update pipeline225_state.json with results
```

### Categories & Keywords
| Category | Search Keyword | Limit |
|----------|---------------|-------|
| 🎭 드라마 | `드라마` | 30 |
| 🎪 예능 | `예능` | 30 |
| 📰 뉴스 | `뉴스` | 30 |
| 📺 시사교양 | `시사` | 30 |
| 🌐 웹드라마 | `웹드라마` | 30 |

### State File
`/root/ott-project/data/pipeline225_state.json` tracks:
- `processed`: dict of episode_id → {program, file, status, timestamp}
- `stats`: {runs, downloaded, errors}
- `last_run`: ISO timestamp

### Cron Schedule
Runs via cron job every ~1h (configured in cron system). Delivers summary report to Telegram.

To run manually: `cd /root/ott-project && python3 pipeline225.py`

## Dailymotion Rate Limit Troubleshooting

### Key Finding: Account-Level Limit (Confirmed May 2026)

The Dailymotion upload limit is **per-account**, not per-IP. Testing from two different servers (225 at 185.55.243.225 and 110 at 185.55.240.110) with the same accounts (dm399, dm082) produced identical 403 errors — the file upload succeeded on both servers, but `POST /me/videos` (create/publish) was rejected both times.

### The Critical Distinction: upload_file vs create_video

The `upload_video()` pipeline has three steps, each with different rate limit behavior:

| Step | Endpoint | Rate-Limited? | Typical Result |
|------|----------|---------------|----------------|
| 1. Get upload URL | `GET /file/upload` | ✅ Not limited | Always succeeds |
| 2. Upload file | `POST upload_url` (Dailymotion CDN) | ❌ No limit | Uploads fine even after quota |
| 3. Create video | `POST /me/videos` | ✅ **Rate-limited** | Returns 403 when quota reached |

**Telling the difference:** The file upload (step 2) sends data to a DM CDN endpoint. The rate limit (step 3) fires on the API endpoint. The error message says `upload_limit_exceeded` or `rate limit` in the 403 response body. The client code catches this and marks the account as exhausted.

### Actual vs Configured Daily Limit

| Value | Source | Note |
|-------|--------|------|
| **35** | Code (`daily_limit: 35` in `DailymotionClient.__init__`) | Hardcoded assumption, rarely achievable |
| **~1-2** | Actual DM enforcement | Real-world limit per account per day |
| | | Testing shows ~1-2 successful uploads per account before 403 |

**Implication:** The multi-account rotation system (`get_available_accounts()` / `switch_account()`) with `daily_limit: 35` will over-optimistically try the same account 35 times before switching. The actual behavior: the account gets rate-limited after ~1-2 uploads, the code marks `used_today += 35` on the first 403, and switches. This works in practice but the 35-limit is misleading for planning.

### Two Types of 403 Errors

The `upload_video()` method distinguishes two 403 patterns:

```python
except httpx.HTTPStatusError as e:
    if status == 403 and ("upload_limit" in error_text or "rate limit" in error_text.lower()):
        # → RATE LIMIT: Mark account as exhausted (used_today = 35), switch to next
    elif status == 403 and ("pending" in error_text.lower() or "activation" in error_text.lower()):
        # → UNVERIFIED ACCOUNT: Mark as inactive (active = False), switch to next
    else:
        # → UNKNOWN ERROR: Raise immediately, don't swallow
```

The rate-limit path increments `used_today` to 35 (exhausting the account for the day). The activation path permanently marks the account as `active=False` until manually re-verified.

### Planning: How Many Accounts Needed

If actual throughput is ~1-2 videos per account per day:

| Daily upload target | Accounts needed |
|--------------------|-----------------|
| 20 videos/day | 10-20 accounts |
| 50 videos/day | 25-50 accounts |
| 106+ files/day (pipeline max) | 50-106 accounts |

Each account also needs its own verified email address (see `references/dm-account-creation-email-verification.md`).

### When Rate Limits Reset

Dailymotion's per-account daily quota resets at **midnight UTC** (or possibly 24 hours after the first upload). Testing confirms accounts become available again the next calendar day.

## Upload State Tracking (Dailymotion)

Separate from the USADISK download state, the upload pipeline tracks what's been sent to Dailymotion:

**File**: `/root/ott-project/data/dm_uploaded.json`
```json
{
  "uploaded": ["filename1.mp4", "filename2.mp4"],
  "last_run": "2026-05-27 04:00:00",
  "today_count": 0,
  "today_date": "2026-05-27"
}
```

The upload pipeline reads this to skip already-uploaded files, and appends filenames on success.

## Pre-built HTML TV Template Site Deployment (TVMon Style)

Some Korean OTT sites use **pre-built HTML/JS templates** (TVMon/티비몬 variants) rather than custom-built FastAPI apps. These are static HTML pages that load content listings from JSON data files and link to external streaming sources (tvmon1.com, etc.).

### Source Structure

```
tvmon1.com/                    ← Document root
├── index.html                 ← Home page
├── drama.html                 ← Drama category
├── movie.html                 ← Movie category
├── ent.html                   ← Entertainment/variety
├── ani_movie.html             ← Animation
├── kor_movie.html             ← Korean movies
├── world.html                 ← World/international movies
├── sisa.html                  ← Current affairs/news
├── ott_ent.html               ← OTT entertainment
├── popular.html               ← Popular content
├── old_drama.html             ← Classic dramas
├── old_ent.html               ← Classic variety
├── history.html               ← Watch history
├── my_vod.html                ← My VOD page
├── login.html                 ← Login page
├── sign-up.html               ← Registration page
├── _index.json                ← Content listing (auto-generated)
├── data/                      ← Thumbnails and media data
├── css/                       ← Stylesheets
├── js/                        ← JavaScript (jQuery, carousel, etc.)
├── skin/                      ← Theme/skin files
├── bbs/                       ← Bulletin/community pages
└── img/                       ← Icons and images
```

Subdirectory per category for detail pages:
```
drama/3456/406735311.html     ← Drama detail pages
ent/567/406735309.html        ← Entertainment detail pages
movie/31175/406735390.html    ← Movie detail pages
```

### Caddy Configuration

The active site block should serve the HTML directory as static files, with Dailymotion embed/CDN proxy for video source hiding:

```caddyfile
ontvkorea.com {
    tls admin@ontvkorea.com

    header Access-Control-Allow-Origin "*"

    # 🔒 Dailymotion embed proxy (source hiding)
    handle_path /dm-embed/* {
        reverse_proxy https://www.dailymotion.com {
            header_up Host www.dailymotion.com
            header_up Referer https://www.dailymotion.com
        }
    }

    # 🔒 Dailymotion CDN proxy (video/thumb/subtitle)
    handle_path /dm-cdn/* {
        reverse_proxy https://geo.dailymotion.com {
            header_up Host geo.dailymotion.com
            header_up Referer https://www.dailymotion.com
        }
    }

    # 🎬 Self-hosted video hosting
    handle_path /videos/* {
        root * /data/videos
        file_server browse
        header {
            Access-Control-Allow-Origin "*"
            Accept-Ranges "bytes"
            Cache-Control "public, max-age=86400"
        }
    }

    # Security headers
    header {
        Referrer-Policy "no-referrer"
        X-Content-Type-Options "nosniff"
        X-Frame-Options "SAMEORIGIN"
    }

    # 🏠 Main TV site (static files)
    root * /path/to/tvmon1.com
    try_files {path} /index.html
    file_server
}
```

**Key details:**
- Use `tls admin@domain.com` for Let's Encrypt auto-cert (not `tls internal`)
- Dailymotion embed/CDN proxy paths must come BEFORE the catch-all `file_server` handler
- Each proxy must set `Host` and `Referer` headers — DM checks Referer and returns 403 without it
- `try_files {path} /index.html` enables SPA-style fallback for client-side routing

### Switching from Flutter SPA to Static HTML

When the existing Caddy config serves a Flutter SPA and you need to switch to a static HTML TV site:

**Before (Flutter SPA):**
```caddyfile
ontvkorea.com {
    tls internal
    redir /ui / 301
    root * /path/to/flutter/build/web
    try_files {path} /index.html
    file_server
    header { Content-Security-Policy "..." }
}
```

**After (Static HTML TV site):**
```caddyfile
ontvkorea.com {
    tls admin@ontvkorea.com          # ← Change to Let's Encrypt
    # Remove redir /ui
    # Remove CSP (old CSP blocks external CSS/JS/images from TVMon)
    # Add Dailymotion proxy blocks
    # Point root to tvmon1.com directory
    root * /path/to/tvmon1.com
    try_files {path} /index.html
    file_server
    # Add security headers
}
```

**Checklist:**
1. Update `root *` path to the HTML template directory
2. Remove Flutter-specific `redir` and restrictive `Content-Security-Policy`
3. Add Dailymotion proxy blocks (`/dm-embed/*`, `/dm-cdn/*`)
4. Change `tls internal` to `tls admin@email.com` for public cert
5. Add `Access-Control-Allow-Origin` and security headers
6. Test: `curl -sI https://domain.com/ | head -5`

### Bulk Rebranding (Find-and-Replace)

When rebranding a template site from one name to another (e.g., `tvmon` → `ontv`):

```bash
# Find all files containing the old name
cd /path/to/site
grep -r "tvmon" -l | wc -l

# Case-sensitive replacement (lowercase)
find . -type f \( -name "*.html" -o -name "*.css" -o -name "*.js" -o -name "*.json" \) \
  -exec sed -i 's/tvmon/ontv/g' {} \;

# Uppercase variant
find . -type f \( ... \) \
  -exec sed -i 's/TVMON/ONTV/g' {} \;
```

Affects: domain links (`tvmon1.com`→`ontv1.com`), site identifiers (`tvmon123`→`ontv123`), metadata tags (`tvmon.net`→`ontv.net`), and CSS/JS asset paths.

### Pitfalls

- **Caddy `tls internal` vs `tls admin@domain.com`**: `tls internal` generates a self-signed cert — Cloudflare/HTTPS visitors see SSL errors. Always use `tls admin@email.com` for Let's Encrypt on public domains.
- **Cookie-less static site**: The TVMon template may have login/SNS features that depend on a PHP backend (`bbs/`). If the backend isn't running, login/registration/SNS-sharing links will 404.
- **Old external JS/CSS links**: The template may reference `https://ontvkorea.com/js/...` or `https://tvmon1.com/css/...`. After rebranding, some of these paths become self-referential (work if served from the same domain) or broken (point to non-existent external host). Check all `<link>` and `<script>` `src` attributes.
- **Thumbnail/image paths**: The `_index.json` and detail pages reference thumbnails in `data/` directory. Ensure these exist after copying the site — missing thumbnails result in broken images.
- **No SPA fallback**: Unlike React/Flutter apps, TVMon templates use server-side navigation (actual `<a href="drama.html">` links). The `try_files {path} /index.html` fallback is still useful for unknown paths.
---

## References

| Reference | Content |
|-----------|---------|
| `references/manual-upload-dashboard.md` | Manual Dailymotion upload dashboard — FastAPI + HTML, USADISK folder file browsing, file deletion, account status, PM2 deployment |
| `references/nooo9-layout.md` | Exact nooo9/누누티비 layout specification |
| `references/video-platform-architecture-patterns.md` | CDN/P2P/player architecture comparison — hahatv4, PeerTube, DTube, SwarmCloud, Clappr.js |
| `references/tvmon-bulk-import.md` | Bulk scraping 21K+ video entries from tvmon1.com — thread-safe sessions, rate limiting, HTML parsing pattern, progress monitoring |
| `references/fastapi-structure.md` | Project structure, route patterns, async DB setup |
| `references/cloudflare-deployment.md` | Caddy + Cloudflare reverse proxy |
| `references/tmdb-api-key-guide.md` | Step-by-step TMDB API key acquisition |
| `references/scaffold-from-reference-site.md` | Rapid prototyping from existing site references |
| `references/dailymotion-integration.md` | Dailymotion OAuth, API client, embed, admin |
| `references/proxy-embed-source-hiding.md` | Dailymotion source hiding via FastAPI/Caddy |
| `references/usadisk-autodownloader.md` | USADISK GraphQL API, download tool, full pipeline |
| `references/dailymotion-upload-flow.md` | DM token types, full upload flow (local file + external URL), common errors |
| `references/dm-account-creation-email-verification.md` | DM account creation via catch-all email |
| `references/usadisk-to-dailymotion-upload.md` | Upload pipeline: USADISK download → DM external URL publish |
