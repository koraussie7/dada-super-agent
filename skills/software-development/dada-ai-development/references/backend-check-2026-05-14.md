# Backend Status — ARCHIVED (as of 2026-05-14)

> ⚠️ This file documents the OLD state (before Caddy proxy reconfiguration).
> Current architecture uses `privseai.com` → Caddy → `185.55.240.110:8080`.
> See `production-server-2026-05-14.md` and `loops-api-endpoints.md` for current info.

## What Changed (2026-05-14)

| Item | Before | After |
|------|--------|-------|
| API base URL | `https://muhantube.com` | `https://privseai.com/api` |
| Feed endpoint | `muhantube.com/loops/feed` (525 error) | `privseai.com/api/web/feed` ✅ |
| Upload path | `muhantube.com/loops/upload` | `privseai.com/api/v1/studio/upload` |
| Upload format | base64 JSON | multipart form |
| Caddy /loops/* | `localhost:8000` (wrong) | `185.55.240.110:8080` ✅ |
| Caddy /api/* | `localhost:8080` (nothing there) | `185.55.240.110:8080` ✅ |
| Upload button | Missing | FAB in LoopsScreen ✅ |

## Original Issue Summary (Preserved for reference)

- muhantube.com returned Cloudflare 525 (SSL handshake failed) on ALL paths
- The DADA-AI FastAPI server (localhost:8000) had NO `/loops/*` routes
- Caddy was configured to proxy `/loops/*` to `localhost:8000` but the DADA-AI server doesn't handle those routes
- Caddy was configured to proxy `/api/*` to `localhost:8080` but nothing was running there
- The Flutter app's `LoopsService` used API paths that didn't match the actual loops-server
