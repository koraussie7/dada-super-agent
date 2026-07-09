# Dailymotion Integration for OTT Media Site

## Session: 2026-05-26 — ontvkorea.com Dailymotion 연동작업

### Overview

Added Dailymotion (DM) search, import, and video playback to an existing FastAPI TMDB OTT site (ontvkorea.com). Users can search Dailymotion for Korean drama content, link DM videos to TMDB entries, and watch via Dailymotion embed.

### Credentials

- **Client ID:** `218c6f92adb957144f34` (20-char hex)
- **Client Secret:** `e1f6924c62a84c25b3a9eae8f7b5da781595b71a` (40-char hex)
- **OAuth Token:** Obtained via `client_credentials` grant. Scope is empty (read-only).
- **Token endpoint:** `POST https://api.dailymotion.com/oauth/token` with form data `client_id`, `client_secret`, `grant_type=client_credentials`

### Key Findings

1. **OAuth Scope**: `client_credentials` grant returns empty scope — sufficient for search + metadata read. Cannot upload without user OAuth (`manage_videos` scope).
2. **Flat field access**: DM API returns `owner.username` as flat key `v["owner.username"]`, not nested `v["owner"]["username"]`. Must use bracket notation in Jinja2.
3. **Search limit**: Free tier API returns up to 1,000 results per query with pagination.
4. **Embed params**: `autoplay=1&ui-logo=false&queue-enable=false&ui-start-screen-info=false` for clean player.

### Files Created/Modified

| File | Purpose |
|------|---------|
| `main.py` | Added `dm_routes` import + `app.include_router(dm_routes.router)` |
| `app/config.py` | Added `DM_CLIENT_ID`, `DM_CLIENT_SECRET`, `DM_API_BASE` |
| `app/dailymotion.py` | `DailymotionClient` — OAuth token + search_videos/get_video/get_channel_videos |
| `app/models.py` | Added `DailymotionVideo` ORM model |
| `app/routers/dm_routes.py` | All DM routes: play, admin, search, import, API endpoints |
| `app/templates/play.html` | Play page with DM embed + TMDB info + episode list sidebar |
| `app/templates/watch.html` | Standalone DM embed page |
| `app/templates/dm_admin.html` | Admin CRUD list with table, delete, validate |
| `app/templates/dm_add.html` | Add new DM video form with TMDB ID lookup |
| `app/templates/dm_browse.html` | TMDB content search for linking |
| `app/templates/dm_browse_dm.html` | Dailymotion API search + import UI |
| `app/static/css/style.css` | Play page + watch button CSS |

### Routes Table

| Route | Method | Template/Response | Purpose |
|-------|--------|-------------------|---------|
| `/dm/play` | GET | `play.html` | Watch TMDB content with DM embed + episodes |
| `/dm/watch/{dm_id}` | GET | `watch.html` | Standalone DM video |
| `/dm/admin` | GET | `dm_admin.html` | DM video management |
| `/dm/admin/add` | GET/POST | `dm_add.html` / JSON | Add DM video |
| `/dm/admin/delete/{id}` | POST | JSON | Delete DM video |
| `/dm/admin/browse` | GET | `dm_browse.html` | TMDB search for linking |
| `/dm/browse` | GET | `dm_browse_dm.html` | DM API search + import |
| `/dm/api/check/{dm_id}` | GET | JSON | Validate DM ID |
| `/dm/api/search` | GET | JSON | DM API search |
| `/dm/api/browse` | GET | JSON | DM channel browse |
| `/dm/api/import` | POST | JSON | Import DM to DB |
| `/dm/api/videos` | GET | JSON | List DM videos for TMDB ID |

### Template Structure

Every DM page template extends `base.html` which provides:
- Fixed header with logo, search, auth links
- Fixed sidebar with navigation
- Announcement bar (red)
- Footer
- Font Awesome 6 icons
- No FAB `fa-dailymotion` icon — use `fa-video` instead

### Debugging

- 500 on `/dm/browse?q=X`: Check Jinja2 template for `v.owner.username` — use `v['owner.username']` instead
- Server reload: uvicorn with `--reload` auto-picks file changes
- Token expiry: 36,000 seconds (10 hours), auto-refreshed on 401
