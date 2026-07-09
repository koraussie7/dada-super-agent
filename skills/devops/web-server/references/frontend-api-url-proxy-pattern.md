# Frontend API URL Behind Reverse Proxy — RateBridge Case Study

## Problem

RateBridge at `https://privseai.com/danang/` showed "오프라인" (OFFLINE) — all exchange rate values displayed as "—" dashes.

The API existed (`localhost:8002/api/rates` → 200 with full JSON) and the Caddy proxy was correct (`/danang/api/*` → `localhost:8002`), but the frontend never loaded data.

## Root Cause

The JavaScript bundle (`assets/index-*.js`) contained:

```javascript
C = "".replace(/\/$/, "");
// ...
fetch(`${C}/api/rates`);
```

Since `C = ""`, the fetch resolved to `/api/rates` — NOT `/danang/api/rates`.

Caddy proxying:
| URL | Proxy target | Result |
|-----|-------------|--------|
| `/api/rates` | → `localhost:8000` (main API) | ❌ 404 — no rates endpoint |
| `/danang/api/*` | → `localhost:8002` (danang API) | ✅ 200 — has `/api/rates` |

The frontend hit the wrong backend because the bundle's base URL was empty.

## Fix Applied

```bash
# 1. Update base URL in JS bundle
sed -i 's|C="".replace|C="/danang".replace|' /var/www/privseai/danang/assets/index-GwIWKsR2.js

# 2. Rename file to bust browser cache
mv assets/index-GwIWKsR2.js assets/index-v2.js
sed -i 's|index-GwIWKsR2.js|index-v2.js|' /var/www/privseai/danang/index.html
```

## Key Lessons

1. **Minified JS bundles often have a base URL variable** — look for patterns like `C=""`, `BASE=""`, `API_URL=""`, `/\/$/,""`, or `.replace(/\/$/,"")` near the localizations/constants section.

2. **The browser caches aggressively** — an in-place JS edit may not take effect until the file is renamed or the cache is cleared. Renaming the file is the most reliable fix for production.

3. **Contrast with the 525 error** — both the 525 (app.privseai.com) and the "오프라인" issue (privseai.com/danang) were caused by path/routing mismatches, not backend errors:
   - 525: Domain existed in Cloudflare DNS but not in Caddy → proxy had no origin to reach
   - Offline: App served at sub-path but JS used root-relative API URL → fetch hit wrong backend

4. **Verify with server-side curl first** — test the proxy chain directly:
   ```bash
   curl -s https://privseai.com/danang/api/rates | head -c 100
   # → 200 with JSON = proxy chain works
   curl -s https://privseai.com/api/rates | head -c 100
   # → 404 or wrong data = different backend
   ```
   If the proxy works but the frontend still shows no data, it's almost certainly a JS URL issue.

## Architecture

```
Browser → https://privseai.com/danang/
  → Caddy handle_path /danang/* → file_server at /var/www/privseai/danang/
    → JS bundle loads → fetch(`${C}/api/rates`)
      → Caddy handle /danang/api/* → reverse_proxy localhost:8002
        → FastAPI on port 8002 → {"base":"USD","rates":{...}} ✅
```

Without the `/danang` prefix:
```
Browser → JS bundle → fetch(`/api/rates`)
  → Caddy handle /api/* → reverse_proxy localhost:8000
    → FastAPI on port 8000 → {"detail":"Not Found"} ❌
```
