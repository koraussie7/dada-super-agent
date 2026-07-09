# Iframe Subpath Proxying + `<base href>` Pitfalls

## Problem

When Caddy proxies an iframed app via `handle_path /map/* { reverse_proxy localhost:3003 }`,
and that app's HTML sets `<base href="/map/">`, **relative URLs in config files resolve incorrectly**.

```
Browser URL:    https://domain.com/map/
iframe base:    <base href="/map/">
Relative URL:   /api/geojson  →  browser resolves to /map/api/geojson
```

Caddy receives `/map/api/geojson`, strips `/map` via `handle_path`, sends `/api/geojson`
to TerriaMap (port 3003) — but TerriaMap doesn't serve that API.

## Root Cause

- `<base href="/map/">` changes the resolution base for all relative URLs inside the iframe
- `handle_path /map/*` strips the prefix before proxying
- The two mechanisms conflict: browser adds `/map/` prefix, Caddy strips it, but the wrong backend receives the request

## Fix: Use Absolute URLs

Set API endpoints in config files to **absolute URLs**:

```json
{
  "url": "https://reviewdanang.privseai.com/api/geojson?category=food"
}
```

## Alternative: Caddy Routing

Add a more specific `handle_path /map/api/*` BEFORE the general `/map/*`:

```caddy
# /map/api/* → Next.js API (handle_path strips /map/api)
handle_path /map/api/* {
    reverse_proxy localhost:3001
}

# /map/* → TerriaMap
handle_path /map/* {
    reverse_proxy localhost:3003
}

# Default: Next.js
reverse_proxy localhost:3001
```

## Diagnosis

```bash
# Check iframe base href
curl -s https://domain.com/map/ | grep -o '<base href="[^"]*"'

# Check Caddy access logs for the API path
tail -f /var/log/caddy/access.log | grep "/api/geojson"

# Verify API works with absolute URL
curl -s "https://domain.com/api/geojson?category=food" | head -c 200
```
