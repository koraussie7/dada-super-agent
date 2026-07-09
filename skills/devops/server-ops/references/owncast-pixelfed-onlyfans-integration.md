# OwnCast + PixelFed + OnlyFans Clone — Deployment Results

## Current Server State (225 — privseai)

### OwnCast (Live Streaming) — ✅ DEPLOYED
- Container: `owncast-owncast-1` (owncast/owncast:latest)
- Web UI: Caddy `live.privseai.com` → `localhost:8180`
- RTMP ingest: port 1935 (external — OBS connects directly)
- Data: `/opt/owncast/data/` — HLS streams, owncast.db (SQLite)
- Caddy config: standard reverse_proxy with WebSocket auto-upgrade
- Mastodon nav tab: `🔴 라이브팬` → `live.privseai.com`

### PixelFed (Image Sharing, ActivityPub) — ✅ DEPLOYED
- Containers: `pixelfed-app`, `pixelfed-db` (mysql:8), `pixelfed-redis`, `pixelfed-horizon`, `pixelfed-scheduler`
- Port: 8088, domain: `pics.privseai.com`
- Caddy: `pics.privseai.com` → `localhost:8088` (with X-Forwarded-Host override)
- Storage: `/opt/pixelfed/storage/` (mounted volume)
- APP_URL: `https://pics.privseai.com` (in `.env`)
- Version: 0.12.7, SPA mode enabled, ActivityPub enabled

### OnlyFans Clone (Paid Content Subscription) — ✅ DEPLOYED
- Source: `/root/onlyfans-clone/`
- **Backend:** NestJS (TypeScript, Prisma), PM2 `onlyfans-api`, port 5000
- **Frontend:** Next.js, PM2 `onlyfans-web`, port 3001
- **DB:** PostgreSQL `master` at localhost:5432, credentials: postgres/vwU98cz8
- **Caddy:** `fan.privseai.com`
  - `handle /api/* { uri strip_prefix /api; reverse_proxy localhost:5000 }`
  - Default: reverse_proxy localhost:3001
- **API fix — path bridging added:** `POST /authen/email/login` → wraps `auth/signin`
- **API fix — response format:** Returns `{ code: 1101, data: { idx, email, nickname, img_url, point, subscription_price, access_token } }`

## Critical Implementation Details

### Caddy `/api` Prefix Stripping
Without `uri strip_prefix /api`, requests to `fan.privseai.com/api/authen/email/login` arrive at NestJS as `/api/authen/email/login` (404). With strip, the path is `/authen/email/login` (correct).

### API Path Bridging (AuthenEmailController)
The OnlyFans frontend (Next.js, built with hardcoded env) expects:
- `POST /authen/email/login` → `{ code: 1101, data: { ... } }`
- `POST /authen/email/register` → same format

The backend only has:
- `POST /auth/signin` → `{ access_token: "..." }`
- `POST /auth/signup` → `{ access_token: "..." }`

**Fix:** Created `AuthenEmailController` at `@Controller('authen/email')` in the NestJS backend that:
1. Delegates to existing `authService.signin()`/`signup()`
2. Fetches user record from Prisma
3. Wraps response in `{ code: 1101, data: { idx, email, nickname, ... } }` format
4. Registered in `AuthModule.controllers`

### Container File Editing (dada-nav.js)
To update `dada-nav.js` inside the mastodon-web-1 Docker container:
```bash
# Write to temp, copy to container, overwrite as root
docker cp /tmp/dada-nav.js mastodon-web-1:/tmp/dada-nav.js
docker exec -u 0 mastodon-web-1 sh -c "cat /tmp/dada-nav.js > /opt/mastodon/public/dada-nav.js && chown mastodon:mastodon /opt/mastodon/public/dada-nav.js"
```
The `cat >` pipe overwrites in-place (avoids `unlinkat: device or resource busy` from `docker cp` direct). Root exec (`-u 0`) needed because file is owned by root.

### Mastodon Tab Bar Update (DADA Nav v7)
Changed bottom tab from `🔍 탐색` (privseai.com/explore) to `🔴 라이브팬` (live.privseai.com):

Changes to `dada-nav.js`:
- `TABBAR_HTML`: href, icon, label, data-tab
- `getCurrentTab()`: added `host === "live.privseai.com"` → `return "live"`
- `getCurrentTab()`: added `host === "chat.privseai.com"` → `return "chat"` (was missing)
- Removed stale `path.startsWith("/explore")` and `path.startsWith("/search")` cases

## Mastodon Nav Sync
After any `dada-nav.js` change:
1. Edit `/opt/mastodon/public/dada-nav.js` inside container (or copy via `docker cp`)
2. Restart web: `docker restart mastodon-web-1`
3. Verify: browser_console to check hrefs and active-tab class

## Key URLs
| Service | URL | Internal |
|---------|-----|----------|
| OwnCast | https://live.privseai.com | localhost:8180 |
| PixelFed | https://pics.privseai.com | localhost:8088 |
| OnlyFans API | https://fan.privseai.com/api/* | localhost:5000 |
| OnlyFans Web | https://fan.privseai.com | localhost:3001 |
| Authentik | https://auth.privseai.com | localhost:19000 |

## PM2 Processes
| Name | Type | Port | CWD |
|------|------|------|-----|
| onlyfans-api | NestJS | 5000 | /root/onlyfans-clone/backend |
| onlyfans-web | Next.js | 3001 | /root/onlyfans-clone/web |

## Next Steps
- SSO via Authentik across all three services
- Webhook chain: OnlyFans upload → PixelFed auto-post preview
- Paid live stream: OnlyFans auth layer → OwnCast HLS
- OnlyFans API still missing Google OAuth endpoint and user profile endpoints (`/users/me`)
