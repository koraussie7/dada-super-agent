# DADA Universe Menu — Service Connection State

Last updated: 2026-06-11

## Core Services (🪐 DADA)

| Icon | URL | Status | Backend |
|------|-----|--------|---------|
| Universe | https://universe.privseai.com | ✅ 308→200 | SPA at dadatube.privseai.com |
| DTube | https://universe.privseai.com/dtube/ | ✅ 308 | Subpath of Universe |
| Mastodon | https://privseai.com | ✅ 200 | Rails on :3000 + Streaming on :4000 |
| DADA Main | https://dada.privseai.com | ✅ 200 | FastAPI on :8000 (PM2-managed) |
| Hermes | https://privseai.com/dashboard | ✅ 200 | `hermes dashboard` on :9119 |
| Live | https://live.privseai.com | ❌ 502 | OwnCast not installed |

## Social (📱 소셜)

| Icon | URL | Status | Backend |
|------|-----|--------|---------|
| Loops | https://loops.privseai.com | ✅ 200 | Laravel on :225 |
| PeerTube | https://peertube.kbizhub.com | ❌ 502 | Not running |
| NSPO TV | https://nspotv1.com/tv | ❌ 404 | External — dead link |
| Pixelfed | https://pics.privseai.com | ✅ 200 | Laravel on :8088 (Caddy import) |

## Tools (🛠 도구)

| Icon | URL | Status | Notes |
|------|-----|--------|-------|
| Apps | https://privseai.com/app/ | ✅ 200 | Flutter Web at `/var/www/privseai/build/web/` |
| Pay | https://pay.privseai.com | ✅ 200 | Static site at `/var/www/pay/` |
| Da Nang Info | https://privseai.com/danang/ | ✅ 200 | FastAPI on :8771 |
| Shopping | https://api.privseai.com/shopping | ❌ 525 | SSL handshake issue |
| 다링크 | https://jusomoa.site | ✅ 301 | External → jusogo.markets |
| Puter | https://puter.muhantube.com/auto | ✅ External | Cloud desktop |
| DADA Bot | https://privseai.com/app/#/auth | ✅ 200 | Flutter app auth page |

## Dock

| Icon | URL | Status |
|------|-----|--------|
| Mastodon | https://privseai.com | ✅ |
| Universe | https://universe.privseai.com | ✅ |
| DTube | https://universe.privseai.com/dtube/ | ✅ |
| Apps | https://privseai.com/app/ | ✅ |

## Key Fix Histories

### DADA Main PM2 crash-loop
- **Symptom:** PM2 shows 13+ restarts in 1 minute, port 8000 never listens
- **Root cause:** PM2 was launched via `node /venv/bin/uvicorn` (node as interpreter). When uvicorn imports `stripe` etc., it finds the Hermes venv (not the project venv) → ModuleNotFoundError → crash → PM2 restarts → fail again
- **Fix:** Create bash wrapper script at `/root/dada-super-agent/start-server.sh` and launch via `pm2 start ... --interpreter bash`

### Hermes Dashboard "Invalid Host header"
- **Symptom:** `curl https://privseai.com/dashboard` returns `{"detail":"Invalid Host header"}`
- **Root cause:** Dashboard binds to 127.0.0.1 by default and validates Host header
- **Fix:** Start with `--host 0.0.0.0 --insecure`

### SVG icon returns empty/403
- **Symptom:** New SVG icon returns empty body or 403 when accessed via Caddy
- **Root cause:** File permission 600 (owner-only read). Caddy runs as different user.
- **Fix:** `chmod 644 /var/www/privseai/menu/_shared/icons/<name>.svg`

### Flutter App link (app.privseai.com vs privseai.com/app/)
- **Symptom:** `app.privseai.com` returns 404
- **Root cause:** Caddy serves Flutter at `privseai.com/app*` (with strip_prefix), not a separate subdomain
- **Fix:** Menu link should be `https://privseai.com/app/` not `https://app.privseai.com`
