# Loops (Privseai) Debugging Session

**Date:** 2026-05-31  
**Domain:** loops.privseai.com  
**Docker:** `loops-app`, `loops-db` (mysql:9), `loops-redis` (redis-stack), `loops-scheduler`, `loops-horizon`  
**Reverse Proxy:** Caddy (main server, port 225)  
**Version:** 1.0.0-beta.10 (Loops fork of Pixelfed)

## Issues Found & Fixed

### 1. Missing APP_KEY (500 Error)

**Symptom:** `GET /` returned HTTP 500. Laravel log contained:
```
production.ERROR: No application encryption key has been specified.
```

**Root cause:** Container's `.env` file didn't exist. The docker-compose didn't volume-mount a `.env` file.

**Fix:**
```bash
docker exec loops-app bash -c 'echo "APP_KEY=$(php artisan key:generate --show)" >> .env'
docker exec loops-app php artisan config:clear
```

### 2. Wrong APP_URL (API Calls Fail from Browser) — Round 1

**Symptom:** `window.appConfig.app.url` was `http://localhost`. The Vue.js app uses this as the Axios `baseURL`, so all API calls went to the user's local machine instead of the server. Page loaded blank.

**Root cause:** No `APP_URL` in `.env` → defaulted to `http://localhost` → `SettingsFileService::generatePublicConfig()` put `http://localhost` into the frontend config.

**Fix:**
```bash
docker exec loops-app bash -c 'echo "APP_URL=https://loops.privseai.com" >> .env'
docker exec loops-app php artisan config:clear
docker exec loops-app php artisan cache:clear
docker exec loops-app php artisan tinker --execute="app(App\\Services\\SettingsFileService::class)->generatePublicConfig();"
```

### 3. Wrong APP_URL — Round 2 (Different Wrong Value)

**Symptom (2026-06-01):** `window.appConfig.app.url` was `https://api.privseai.com`. Page still blank white. The URL was technically valid (200 OK) but it pointed to the **Flutter app (Liberty Reach)** on the same server, not the Loops API. Vue's axios made API calls to `api.privseai.com`, received Flutter HTML instead of JSON, and crashed on parse.

**Root cause:** `.env` had `APP_URL=https://api.privseai.com` — a leftover from an earlier deployment when the API was served from a different subdomain.

**Fix chain:**
```bash
# 1. Change .env on host
sed -i 's|APP_URL=https://api.privseai.com|APP_URL=https://loops.privseai.com|' /root/loops-fork/.env

# 2. ❌ docker compose restart does NOT reload .env — env is baked into container at creation
docker compose restart loops  # env unchanged

# 3. ✅ docker compose up -d recreates container with fresh env
docker compose up -d loops

# 4. Clear laravel cache layers
docker exec loops-app php artisan config:clear
docker exec loops-app php artisan cache:clear

# 5. Clear SettingsFileService cache (separate from Laravel's main cache)
docker exec loops-app php artisan tinker --execute="app(App\\Services\\SettingsFileService::class)->generatePublicConfig();"
```

**Verification:**
```bash
docker exec loops-app printenv | grep APP_URL
# → https://loops.privseai.com

curl -s https://loops.privseai.com/ | grep "appConfig"
# window.appConfig = {"app":{"name":"Privseai Loops","url":"https://loops.privseai.com"
```

**Pitfall: `docker compose up -d loops` recreates dependent services too.** In this session, `loops-db` and `loops-redis` were also recreated because Docker Compose detected config changes. This caused brief DB downtime. Schedule during low traffic.

### 4. Vue.js Build Broken (White Screen) — Remains After APP_URL Fix

**Symptom:** After fixing APP_URL to `https://loops.privseai.com`, `config('app.url')` returns the correct value, and `window.appConfig.app.url` is correct in the HTML. But the browser still shows a completely blank white page.

**Diagnosis:**
- JS bundles all load successfully (verified via `browser_console` resource entries)
- Vue app never mounts — `<router-view>` remains in the DOM as plain text
- JS exceptions fire but with **empty error messages** — cannot determine the exact error
- `document.getElementById('app')?.innerHTML` still shows `<router-view></router-view>` instead of rendered Vue content

**Possible root cause (diagnosed but not verified):** ESM circular dependency between Vite vendor chunks causing `"Class extends value undefined is not a constructor or null"`. The app has multiple vendor chunks (`vendor`, `vendor-vue`, `vendor-video`, `vendor-media-tools`, `vendor-data`, `vendor-meta`). If any pair has mutual imports, the ES module loader returns partially initialized exports.

**Unverified — skipped to serve user's primary request (nav bar fix).** Further investigation would need:
- Check each vendor chunk for cross-imports: `head -1 dist/assets/vendor-*.js | grep "import.*vendor-"`
- Merge conflicting chunks in `vite.config.js` `manualChunks`
- `docker exec -u root loops-app npm install && npm run build`
- Verify browser console for the exact error message

**Observed but not blocking:** Laravel Horizon status command errors:
```
RedisException: Connection refused
```
This came from `loops-horizon` container's `php artisan horizon:status` not from web requests. The web app served content fine at 200. Root cause unclear — possibly Horizon uses a different Redis config than the web app.

## Autoplay Code Analysis

Checked frontend JS bundles to understand video autoplay:

**Feed component (`SnapScrollFeed`):**
- Has `autoPlay: true` prop (default)
- When video scrolls into view, calls `element.play()` with 3 retries and exponential backoff
- Uses IntersectionObserver-like scroll detection

**VideoPlayer component:**
- videojs config: `autoplay: false`, `muted: true`, `loop: true`, `preload: "auto"`
- Custom `te()` (play) function:
  1. Mutes video
  2. Waits for readyState >= 2
  3. Calls `await player.play()`
  4. If first user interaction occurred, unmutes after play
- `hasInteracted` flag controls unmuted playback
- Sensitive content flag blocks autoplay until "Show Content" click
- Mobile detection for nav bar padding

## Key URLs

| Resource | URL |
|----------|-----|
| Site | https://loops.privseai.com |
| API (feed) | /api/web/feed |
| API (for-you) | /api/v0/feed/for-you |
| API (following) | /api/v1/feed/following |
| API (video) | /api/v1/video/{id} |
| Settings cache | `App\Services\SettingsFileService::generatePublicConfig()` |
| Frontend config | `window.appConfig` (from Blade template) |
