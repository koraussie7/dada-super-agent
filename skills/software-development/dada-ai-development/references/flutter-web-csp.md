# Flutter Web CSP Compatibility

Flutter Web (CanvasKit renderer, dart2js compile target) requires specific Content-Security-Policy rules because CanvasKit renders on a `<canvas>` element and Flutter Web uses the **Fetch API** for many resource types — not just DOM-level `<link>` / `<img>` / `<video>` tags.

## Key Insight: Flutter Web uses Fetch API for fonts and images

Unlike a traditional website that loads fonts via `<link rel="stylesheet" href="...fonts.googleapis.com">` or `<style>@font-face{url(...)}</style>`, **Flutter Web's CanvasKit renderer loads fonts via `fetch()`** (i.e., `connect-src` — not `font-src` or `style-src`).

Similarly, images from external URLs (e.g., `picsum.photos`) are fetched via `fetch()` in Flutter Web, meaning they need `connect-src` permissions too.

**Rule of thumb:** If a Flutter Web resource isn't loading, it's probably `connect-src` blocking it, not `img-src` or `font-src` or `media-src`.

## Current CSP on privseai.com (Caddyfile line 71)

```
default-src 'self';
script-src 'self' 'unsafe-inline' 'unsafe-eval' 'wasm-unsafe-eval' https://www.gstatic.com;
worker-src 'self' blob:;
style-src 'self' 'unsafe-inline';
img-src 'self' data: https:;
connect-src 'self' https://privseai.com https://muhantube.com https://*.muhantube.com https://www.gstatic.com https://fonts.gstatic.com;
font-src 'self' data: https://fonts.gstatic.com;
frame-src 'none';
object-src 'none';
base-uri 'self';
form-action 'self';
```

### Key details

| Directive | What Flutter Web loads through it | Notes |
|-----------|-----------------------------------|-------|
| `script-src` | Flutter's JS, CanvasKit JS from CDN | `'unsafe-eval'` for WASM; `'wasm-unsafe-eval'` for Dart2Wasm |
| `connect-src` | **Fonts** (via fetch), **API calls**, **images** (via fetch), videos (via fetch in some cases) | **This is the most commonly problematic directive** |
| `font-src` | Fonts loaded via `@font-face` | Only needed for non-Flutter pages; Flutter Web uses fetch |
| `worker-src blob:` | Service worker registration | Flutter service worker uses blob URLs for WASM workers |
| `img-src` | Images via `<img>` tags | If Flutter Web loads images via fetch, this isn't the issue |
| `media-src` | `<video>` / `<audio>` elements | Falls back to `default-src 'self'` for same-origin video |

## Common Issues & Fixes

### 1. Fonts not loading (menu text invisible, showing boxes)

**Symptom:** Console errors like:
```
Connecting to 'https://fonts.gstatic.com/s/notosanskr/...' violates CSP directive "connect-src 'self' ..."
Failed to load font Noto Sans KR
```

**Fix:** Add `https://fonts.gstatic.com` to **both** `connect-src` AND `font-src`:
```
connect-src 'self' ... https://fonts.gstatic.com;
font-src 'self' data: https://fonts.gstatic.com;
```

The `font-src` entry helps non-Flutter fallbacks. The `connect-src` entry is the critical one for Flutter Web.

### 2. Placeholder images not loading

**Symptom:** Images from external URL (e.g., `picsum.photos`, `images.unsplash.com`) don't load.

**Fix:** Add the host to `connect-src`:
```
connect-src 'self' ... https://picsum.photos;
```

(Or add a broader `https:` allow; but specific hosts are more secure.)

### 3. API calls failing (cross-origin)

**Symptom:** Flutter fetch requests to a different domain fail.

**Fix:** Either:
- **Preferred:** Use same-origin API paths (empty `_baseUrl` string), so requests go to `self`
- **Fallback:** Add the API domain to `connect-src`

### 4. Videos not playing (from same origin)

Flutter Web's `VideoPlayerController.networkUrl()` uses the browser's `<video>` element. For same-origin URLs, `default-src 'self'` covers it. No special `media-src` needed.

### 5. Service worker not registering

**Symptom:** Console warning about service worker registration failing.

**Fix:** `worker-src 'self' blob:;` — the `blob:` is needed because Flutter Web creates WASM workers from Blob URLs.

## Service Worker Caching Cycle

Flutter Web generates a `flutter_service_worker.js` that aggressively caches the app shell. When you deploy a new build:

1. **New SW auto-unregisters** (Flutter 3.41+ default behavior): `self.skipWaiting()` then `self.registration.unregister()` in activate event
2. **User must reload ONCE** for new SW to install and activate
3. **User must reload TWICE** for SW to unregister and serve fresh content
4. **Alternatively:** User clears site data or uses incognito mode

The SW auto-unregister behavior means after two page loads, no service worker remains and the app loads fresh from the network.

## Video Playback Troubleshooting (Flutter Web CanvasKit + CSP)

### Diagnostic Flow

When users see "Could not load video" / "Try Again" on every loop card:

```mermaid
flowchart TD
    A[User reports<br>Could not load video] --> B{How many cards?}
    B -->|Exactly 3| C[Feed API empty<br>→ check _baseUrl]
    B -->|More than 3| D[Feed works → video loading issue]
    C --> E[_baseUrl points to<br>cross-origin domain?]
    E -->|Yes| F[Set to ' '<br>same-origin]
    D --> G[Test plain video element<br>in browser console]
    G -->|Video plays!| H[Flutter-specific issue]
    G -->|Video fails too| I[Server/format issue]
    H --> J[Add media-src 'self' to CSP<br>Add CORS headers to endpoint]
    H --> K[Check Content-Disposition:<br>must be 'inline' not 'attachment']
    I --> L[Check codec: H.264?<br>Check Range requests]
    L --> M[Transcode AV1→H.264<br>Add accept-ranges bytes]
```

### Mobile Browser: Why You See Download Button But Video Won't Play

On Android Chrome, when Flutter creates a `<video>` element via `video_player`, the browser may overlay native buttons (download/PiP). **This confirms the video element IS in the DOM** — the issue is that Flutter's `VideoPlayerController.initialize()` didn't receive the `loadedmetadata` event.

Even if a plain `<video>` test via JS console works fine, Flutter's initialization can fail because:
- The `<video>` element is created inside Flutter's platform view container (CanvasKit overlay)
- CSP `media-src` fallback behavior is inconsistent across mobile browser versions
- The video response might be missing CORS headers (Flutter player may set `crossorigin="anonymous"`)

**Fix:** Add `media-src 'self'` explicitly + CORS headers on the video endpoint.

## Caddy Config Location

`/etc/caddy/Caddyfile` — reload after change:

```bash
caddy reload --config /etc/caddy/Caddyfile --force
```

## Cloudflare Cache

After changing CSP headers:
1. **Purge Cloudflare cache:** API call or Dashboard → Caching → Purge Everything
2. **Wait for propagation:** New headers propagate in seconds
3. **Verify:** `curl -sI https://privseai.com | grep -i content-security`

## Testing CSP

```bash
# Check current CSP header
curl -sI https://privseai.com/ | grep -i content-security-policy

# Test if fonts can load
curl -sI "https://fonts.gstatic.com/s/notosanskr/v36/..." | head -5

# Verify API endpoint works
curl -s https://privseai.com/loops/feed | head -5
```
