# Caddy + Astro Sub-Path Deployment — Working Example

## Domain: privseai.com
## Site root: Flutter web app (`/var/www/privseai/build/web`)
## Astro pages served under: `/payment/` and `/pricing/`

## Final Working Caddy Config

```caddy
privseai.com {
    tls /etc/letsencrypt/live/privseai.com/fullchain.pem /etc/letsencrypt/live/privseai.com/privkey.pem
    root * /var/www/privseai/build/web

    # 1. Astro Payment Pages — redir + handle (NOT handle_path!)
    redir /payment /payment/ 308
    redir /pricing /pricing/ 308
    handle /payment/* {
        root * /var/www/privseai/astro-payment
        file_server
    }
    handle /pricing/* {
        root * /var/www/privseai/astro-payment
        file_server
    }

    # 2. Astro assets (_astro/ dir contains JS/CSS bundles)
    handle /_astro/* {
        root * /var/www/privseai/astro-payment
        file_server
    }

    # 3. Flutter SPA fallback
    handle {
        @not_file {
            not file
        }
        rewrite @not_file /index.html
        file_server
    }

    # Security & encoding
    header {
        Strict-Transport-Security "max-age=31536000; includeSubDomains"
    }
    encode gzip zstd
}
```

## Build + Deploy Cycle

```bash
# Clean build (removes Vite cache to prevent stale CSS)
cd /root/dada-platform && rm -rf dist/ .astro/ && npx astro build

# Deploy
cp -r dist/* /var/www/privseai/astro-payment/

# Reload Caddy (only needed if Caddyfile changed)
caddy reload --config /etc/caddy/Caddyfile

# Verify
curl -s https://privseai.com/payment/ | grep -c "expected-content-marker"
```

## Key Debugging Steps

1. **200 response but wrong content** → `handle_path` was stripping the `/payment` prefix, causing `file_server` to serve root `index.html` (the Flutter app landing page) instead of `payment/index.html`.

2. **CSS 404 — Astro generates absolute `/_astro/` paths** → Astro's build output references CSS/JS as `/_astro/hash.css` (root-absolute). If you only have `handle /payment/*`, the CSS files are at `/_astro/...` which doesn't match. You MUST have a root-level `handle /_astro/*` block, otherwise the browser loads the HTML but gets no CSS — rendering as an unstyled white page with black text.

3. **`handle_path` with `_astro` subdirectory — wrong root** → If you use `handle_path /payment/_astro/*`, the prefix `/payment/_astro` is stripped. The remaining path is `/filename.css`. You must set `root * /var/www/astro-payment/_astro` (not the parent), otherwise Caddy looks for `root/filename.css` instead of `root/_astro/filename.css`.

4. **Image 404 (hero-woman.jpg)** → Image from `public/images/` was at `<root>/images/x.jpg`, but `handle /payment/*` looked at `<root>/payment/images/x.jpg`. Fixed by either switching to `handle_path` or copying images into a `<root>/payment/images/` subdirectory.

5. **Caddy syntax error** → An extra `}` closing brace from a bad sed edit broke the site block. `caddy validate` caught it, `caddy fmt --overwrite` would have prevented it.

6. **Stale CSS files** → After many rebuilds, old `_astro/*.css` files accumulate. The HTML references ONLY the new hashed file, but the old files waste space. `rm -rf dist/ .astro/` before rebuild clears both output and Vite cache.

## Image Path Strategy Decision Tree

```
Images in Astro public/ → dist/images/ → at root of deploy dir

Case: handle /payment/*
  → Images must be at /deploy-root/payment/images/* to be found
  → Fix: create subdirectory or use /payment/ prefix in HTML src

Case: handle_path /payment/*
  → Images at /deploy-root/images/* are found (prefix stripped)
  → Fix: ensure NO conflicting root index.html exists
```

## Astro `_astro` Path Resolution Deep Dive

Astro generates HTML with asset references like:
```html
<link rel="stylesheet" href="/_astro/index.ABC123.css">
```

This path is **always absolute from the domain root** (`/_astro/...`). The browser never requests `/payment/_astro/...` — it always requests `/_astro/...`.

**This means:** If you serve Astro from a sub-path (`/payment/`), the CSS won't load unless there's a root-level `_astro` handler. There are three ways to fix this:

### Option 1: Root-level `handle` (simplest, recommended)
```caddy
handle /_astro/* {
    root * /var/www/astro-payment
    file_server
}
```
This catches `/_astro/xxx.css` → looks for `/var/www/astro-payment/xxx.css` → not there → looks for `/var/www/astro-payment/_astro/xxx.css` → found ✓

### Option 2: `handle_path` with `_astro` subdirectory root
```caddy
handle_path /payment/_astro/* {
    root * /var/www/astro-payment/_astro
    file_server
}
```
This catches `/payment/_astro/xxx.css` → strips `/payment/_astro` → looks for `/var/www/astro-payment/_astro/xxx.css` → found ✓
**But:** the HTML still references `/_astro/...` not `/payment/_astro/...`, so this only works if you also use Astro's `base` config option.

### Option 3: Astro `base` config
In `astro.config.mjs`:
```js
export default defineConfig({
  base: '/payment',
  // ...
});
```
This makes Astro generate `href="/payment/_astro/xxx.css"`. Then `handle /payment/*` matches and serves from `<root>/payment/_astro/xxx.css`. But this requires `<root>/payment/_astro/` which means creating subdirectories in the deploy target.

**Recommendation:** Option 1 is simplest and doesn't require Astro config changes.

## Flutter SPA + Astro Sub-Path — Navigation conflict

### Symptom
User taps "결제" button inside the Flutter app. Nothing happens — or the Flutter home page refreshes. But typing `https://privseai.com/payment/` directly in the address bar works fine.

### Root cause
Flutter SPA client-side router intercepts the path change. When your Flutter code does `Navigator.pushNamed('/payment')`, the Flutter router catches it and tries to match an internal route. Since `/payment` is not a Flutter route, it falls through silently.

### Fix
```dart
import 'dart:html' as html;

// Inside your payment button handler:
html.window.location.href = '/payment/';
```

This forces a full page load, bypassing Flutter's SPA router entirely. The browser sends a fresh request to Caddy, which serves the Astro-built static page.

### Verification
1. Check Caddy serves the page directly: `curl -s https://privseai.com/payment/` → should return Astro HTML
2. Open the Flutter app → tap "결제" → observe browser URL bar change to `/payment/` or not
3. If URL doesn't change, Flutter is silently intercepting — apply the fix above
4. If URL changes but content doesn't load, check Flutter's `go_router` configuration for wildcard routes

## Common "White Page" Debugging Checklist

When a user reports that the page shows **white background with black text** (unstyled HTML):

1. **Check CSS loading:** Open browser DevTools → Network tab → reload → look for `/_astro/*.css` requests
2. **If CSS is 404:** You're missing a root-level `_astro` handler in Caddy
3. **If CSS is 200 but page is still unstyled:** Inline the first few CSS rules in `<head>` as a fallback:
   ```html
   <style>body{background:#f5f3ff;color:#1e1b2e}</style>
   ```
4. **Check browser cache:** `Ctrl+Shift+R` (hard reload) bypasses service workers and cache
5. **Check Flutter service worker:** If `/_astro/` URLs are being intercepted by the Flutter SPA's service worker, the CSS may be cached from an old deployment. Unregister the service worker in DevTools → Application → Service Workers
