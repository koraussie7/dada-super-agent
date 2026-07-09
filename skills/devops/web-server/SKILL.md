---
name: web-server
description: Manage a Caddy + FastAPI + static-files web server — disk, ports, routes, admin tools, Puter, Cloudflare DNS, deployments, and verification
tags: [caddy, fastapi, flutter, deployment, nginx, server-admin, port-management, disk-space]
---

# Web Server Management

Class-level skill for maintaining a web server running Caddy (or Nginx) as the reverse proxy, FastAPI (uvicorn) as the API backend, and static files (Flutter WASM, HTML apps) as the frontend.

A typical stack:
- **Caddy** (or Nginx) on ports 80/443 — TLS termination, static file serving, reverse proxy
- **FastAPI / uvicorn** on localhost ports (8000, 8765, etc.) — API backends
- **Flutter WASM** built to `build/web/` — served as static files
- **Docker** for containerized services — can consume significant disk

## Signals to Use This Skill

- User asks "check server status", "check disk space"
- User asks to deploy a web app, add a new route, or update an existing deployment
- User reports "서버공간부족" or similar disk-full errors
- User asks to add a new API endpoint that needs proxying
- User wants to create a new static HTML app and make it accessible via sub-path

## Quick Verification

```bash
# Check Caddy
systemctl status caddy --no-pager -l | head -10
# Check FastAPI processes
pgrep -la uvicorn
# Check disk
df -h /
# Check a route
curl -sI https://domain.com/path/ | head -5
```

## Adding a New Static App

1. Create files: `mkdir -p /var/www/myapp` and place `index.html` + assets
2. Fix permissions: `chmod 644 /var/www/myapp/* -R` (Caddy runs as non-root)
3. Add Caddy route:
   ```caddy
   handle_path /myapp/* {
       root * /var/www/myapp
       file_server
   }
   ```
4. **CRITICAL:** Place the new `handle`/`handle_path` block **ABOVE** any catch-all `handle {}` block (e.g., Mastodon). Caddy evaluates handlers top-to-bottom; a catch-all before your route intercepts all requests.
5. `caddy reload --config /etc/caddy/Caddyfile`
6. Test: `curl -s https://domain.com/myapp/ | head -5`

## Adding a FastAPI Backend

1. Create `main.py`:
   ```python
   from fastapi import FastAPI
   app = FastAPI()
   @app.get("/api/hello")
   def hello():
       return {"message": "hello"}
   if __name__ == "__main__":
       import uvicorn
       uvicorn.run(app, host="127.0.0.1", port=8001)
   ```
2. Start: `cd /app && python3 main.py &`
3. Add Caddy reverse proxy route (before catch-all):
   ```caddy
   handle /myapi/* {
       reverse_proxy 127.0.0.1:8001
   }
   ```
4. `caddy reload` and test

## FastAPI + SQLAlchemy: Null Safety

When serializing ORM models to JSON, `None` values from the database crash `isoformat()`, `.split()`, or `+= 1`. Always use null-safe accessors:

```python
# Safe JSON response
return {
    "created_at": u.created_at.isoformat() if u.created_at else "",
    "views": u.views or 0,
    "tags": u.tags.split(",") if u.tags else [],
}

# Safe increment
u.views = (u.views or 0) + 1
```

See `references/fastapi-sqlalchemy-null-safety.md` for details.

## Common Pitfalls

- **🔴 New route returns Mastodon 404**: Your `handle`/`handle_path` block is placed AFTER the Mastodon catch-all. Move it above. Diagnostic: \"찾으려는 페이지가 존재하지 않습니다\" error.
  - **Fix**: Find the catch-all `handle { reverse_proxy :3000 }` block and place your new route BEFORE it in the Caddyfile.
  - **Verify**: `grep -n "handle" /etc/caddy/Caddyfile | head -30` to see the order of all handle blocks.
- **🔴 FastAPI restart required**: Killing the old uvicorn process with `pkill -f "main.py.*PORT"` returns exit code `-15` (SIGTERM) even on success. Don't re-check with `$?`. Instead:
  1. `kill $(pgrep -f "main.py.*PORT") 2>/dev/null`
  2. `sleep 1`
  3. `lsof -i :PORT | grep LISTEN` — if empty, port is free
  4. Start new server
  5. Wait 2 seconds, then `curl -s http://127.0.0.1:PORT/api/test` — use GET, not HEAD
- **🔴 File permissions**: Files created by root are `600` — Caddy returns 403. Fix: `chmod 644 -R /var/www/app/`.
- **🔴 FastAPI HEAD vs GET**: `curl -sI` (HEAD) returns 405 with FastAPI; `curl -s` (GET) returns 200. Always use GET for health checks.
- **🔴 Static file under wrong path**: `handle_path` strips the prefix; `handle` preserves it. Use `handle /path/* { file_server }` when you want `/path/*` to look up `root/path/file`.
- **🔴 FastAPI 500 on serialization**: SQLAlchemy models with `None` values crash `isoformat()`, `.split()`, `+= 1`. Always null-safe check: `(u.views or 0)`, `u.created_at.isoformat() if u.created_at else ""`, `u.tags.split(",") if u.tags else []`.
- **🔴 Old process still bound to port**: Starting a new FastAPI after killing the old one fails with `[Errno 98] address already in use`. The old process survived because of a race condition. Kill with `kill -9 PID`, then verify with `lsof -i :PORT` before restarting.
- **🔴 Caddy route not matching due to `handle` ordering**: In Caddy v2, `handle` blocks are evaluated strictly top-to-bottom. A catch-all `handle { ... }` defined BEFORE a specific `handle /path/* { ... }` will intercept ALL requests including `/path/*`. Always order: specific routes first, catch-all last.

## Troubleshooting SPA Blank Pages

When a React/Vite or similar SPA loads an empty HTML shell (`<div id="root"></div>` with no content), the browser rendered nothing. Diagnosis order:

### 1. Check JS Bundle Load

```bash
# Verify JS file size — 0 bytes = not served
curl -skI https://domain.com/assets/index-abc123.js | grep -i "content-length\|200"
```

### 2. Check Browser Console (empty error messages = crossorigin issue)

Vite adds `crossorigin` to module script tags by default. When a JS module throws an error, `crossorigin` hides the error message — the console shows `{"message": "", "source": "exception"}` with no details.

**Fix:** Remove `crossorigin` from the script tag in the built `index.html`:
```bash
sed -i 's/ crossorigin//g' /root/app/dist/index.html
```
Then hard-refresh (Ctrl+Shift+R) to bypass browser cache. The real error should now appear.

### 3. Check for Missing Environment Variables

Vite inlines `import.meta.env.VITE_*` at build time. If an env var is missing from `.env`, it becomes `undefined` in the built JS. Common causes:

- **Supabase** `VITE_SUPABASE_URL` / `VITE_SUPABASE_ANON_KEY` missing → `createClient(undefined, undefined)` → crashes the entire app before React renders
- **TMDB API key** `VITE_TMDB_API_KEY` missing → API calls fail silently
- **Firebase / other SDKs** with missing config

**Check:**
```bash
grep -o 'VITE_[A-Z_]*' /root/app/dist/assets/*.js | sort -u
# Cross-reference with .env:
cat /root/app/.env
```

If `VITE_*` vars appear in the built JS but not in `.env`, add them and rebuild.

### 4. Check for API Service Runtime Errors

Some services (Supabase, Firebase) that initialize at module import time can throw before React mounts:

```javascript
// ❌ This crashes at module import time:
export const supabase = createClient(undefined, undefined);
```

**Fix:** Guard with try/catch or check env vars:
```javascript
const url = import.meta.env.VITE_SUPABASE_URL;
const key = import.meta.env.VITE_SUPABASE_ANON_KEY;
if (!url || !key) console.warn('Supabase not configured — skipping init');
export const supabase = url && key ? createClient(url, key) : null;
```

### 5. Rebuild with Full Env

```bash
cd /root/app
rm -rf dist
npm run build
# Remove crossorigin from built HTML
sed -i 's/ crossorigin//g' /root/app/dist/index.html
```

### 6. Verify in Browser

- Hard refresh (Ctrl+Shift+R)
- Open console — errors should now have real messages
- Check Network tab — all JS/CSS 200 OK

## Replacing Cesium/TerriaMap with Leaflet

When a Cesium-based 3D map (TerriaMap) refuses to render because Cesium Ion requires an access token, replace it with a simple Leaflet + OpenStreetMap 2D map. This works without any API key.

### Why Cesium Fails

| Symptom | Root Cause |
|---------|------------|
| "Loading the map, please wait..." forever | **Missing Cesium Ion access token** (`cesiumIonAccessToken: ""` in config). Modern CesiumJS requires a token even for basic 3D globe rendering. |
| 2D mode also stuck | Even `viewerMode: "2d"` with Leaflet needs the token for initialization |
| No JS errors in console | Cesium fails silently during initialization when token is missing |

### Leaflet Replacement Pattern

Create a standalone HTML file (no build step needed):

```html
<!DOCTYPE html>
<html lang="ko">
<head>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
</head>
<body>
<div id="map" style="width:100%;height:100vh"></div>
<script>
const map = L.map('map', {
  center: [LAT, LNG],  // Latitude, Longitude
  zoom: 16
});
L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
  attribution: '© <a href="https://openstreetmap.org">OSM</a>',
  maxZoom: 19
}).addTo(map);

// Load GeoJSON data from API
async function loadData() {
  const categories = ['food', 'cafe', 'tourist', 'spa', 'hotel'];
  const colors = {food:'#ef4444', cafe:'#8b5cf6', tourist:'#3b82f6', spa:'#06b6d4', hotel:'#f59e0b'};
  
  for (const cat of categories) {
    const r = await fetch(`/api/geojson?category=${cat}`);
    const d = await r.json();
    d.features.forEach(f => {
      const coords = f.geometry.coordinates;
      L.circleMarker([coords[1], coords[0]], {
        radius: 8, fillColor: colors[cat], color: '#fff', weight: 2, fillOpacity: 0.9
      }).bindPopup(`<b>${f.properties.name}</b><br>${f.properties.address || ''}`).addTo(map);
    });
  }
}
loadData();
</script>
</body>
</html>
```

### Deployment

1. Save the HTML file on the server
2. Update Caddy to serve it at the map path:
   ```caddy
   # Replace TerriaMap Docker proxy with static Leaflet map
   handle_path /map/* {
       root * /var/www/map-app
       try_files {path} /map.html
       file_server
   }
   ```
3. Stop the old TerriaMap Docker container (saves memory):
   ```bash
   docker stop terriamap && docker rm terriamap
   ```
4. Reload Caddy and verify

### References

- `references/map-tile-providers.md` — Tile providers for Flutter/Leaflet maps
- `references/leaflet-geojson-migration.md` — Full Leaflet + GeoJSON example with category filtering _(added this session)_

## References

### FastAPI + Python
- `references/fastapi-sqlalchemy-null-safety.md` — Null-safe SQLAlchemy JSON serialization + static file catch-all serving pattern _(new, added this session)_
- `references/fastapi-static-frontend-catchall.md` — FastAPI serving SPA frontends
- `references/python-http-api-server.md` — Python API server patterns

### Caddy Routing
- `references/caddy-routing-patterns.md` — Caddy handle/handle_path, static files, proxy
- `references/caddy-mastodon-route-conflict.md` — Fix Mastodon catch-all intercepting app routes (handle block ordering)
- `references/frontend-api-url-proxy-pattern.md` — Flutter API proxy
- `references/mastodon-custom-layout.md` — Custom nav on Mastodon

### Static Sites
- `references/static-site-deployment.md` — Astro/Flutter deploy workflow
- `references/astro-static-site.md` — Astro Caddy patterns
- `references/jekyll-static-site.md` — Jekyll patterns
- `references/puter-deployment.md` — Puter app deployment

### Server Architecture
- `references/server-architecture.md` — Topology, ports, Docker
- `references/running-app-source-discovery.md` — Find all web apps
- `references/static-monitor-app-caddy.md` — Monitor app

### Video & Uploads
- `references/video-serving-dada-ai.md` — Video streaming
- `references/tiktok-static-html-feed.md` — Static video feed
- `references/upload-loops-storage.md` — Upload pipeline
- `references/tg-selenium-web-upload.md` — Telegram upload

### Business Apps
- `references/dada-ai-endpoints.md` — DADA-AI endpoints
- `references/device-guest-session.md` — Guest session system
- `references/flutter-app-patterns.md` — Flutter build/deploy
- `references/external-api-search-page.md` — Search via external API
- `references/mobile-hamburger-menu.md` — Mobile nav menu
- `references/standalone-php-sqlite-storefront.md` — PHP storefront
- `references/daily-file-listing-page.md` — Daily file listing
- `references/map-tile-providers.md` — Map tiles
- `references/rclone-setup-cheatsheet.md` — Rclone setup
- `references/obsidian-livesync-couchdb.md` — Obsidian sync

## Recovery Note

This skill's original full content (103K) was a cumulative archive of ~30 sessions of deployment patterns. If a future session needs more depth on a specific topic than this SKILL.md provides, the reference files listed above contain the full detail. The original monolithic SKILL.md was accidently truncated; patterns are now distributed across the references directory.

## Related Skills

- `caddy-web-server` — Deep Caddy configuration (path matching, CORS, CDN, TLS, imports)
- `background-service-worker` — Python daemon + systemd service patterns
