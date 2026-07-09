# Real-world example: DADA platform (privseai.com)
# Flutter SPA at root + Astro at /payment/ + Astro at /pricing/

```
privseai.com {
    tls /etc/letsencrypt/live/privseai.com/fullchain.pem /etc/letsencrypt/live/privseai.com/privkey.pem
    root * /var/www/privseai/build/web   # Flutter SPA

    # Astro-generated /_astro/ paths MUST have a root handler
    # Flutter SPA at root will 404 on these otherwise
    handle_path /_astro/* {
        root * /var/www/privseai/astro-payment/_astro
        file_server
    }

    # Redirect to trailing slash
    redir /payment /payment/ 308
    redir /pricing /pricing/ 308

    # Astro page routes — use `handle` NOT `handle_path`
    # handle_path strips the /payment prefix, looking for index.html at ROOT
    # handle preserves it, so /payment/ → /astro-site/payment/index.html
    handle /payment/* {
        root * /var/www/privseai/astro-payment
        file_server
    }
    handle /pricing/* {
        root * /var/www/privseai/astro-payment
        file_server
    }

    # Flutter SPA catch-all
    handle {
        @not_file { not file }
        rewrite @not_file /index.html
        file_server
    }
}
```

## Pitfall Walkthrough

1. **Built Astro, copied to /astro-payment/** — page at /payment/ showed Astro HTML but styled as white/unformatted
2. **Root cause**: Astro's `dist/payment/index.html` contains `<link href="/_astro/xyz.css">` — the browser requests `/_astro/xyz.css` from Caddy root, which hits the Flutter SPA handler → 404
3. **Fix**: Added `handle_path /_astro/* { root * /astro-payment/_astro; file_server }` BEFORE the SPA handler
4. **Second fix**: `handle_path /payment/*` → `handle /payment/*` — handle_path strips the prefix so `/payment/` would serve `/index.html` (the Flutter SPA root index), not `/payment/index.html`.

## Verification Commands

```bash
# Check CSS loads
curl -sk https://domain.com/_astro/index.abc.css | wc -c

# Check what page serves
curl -sk https://domain.com/payment/ | grep -o 'astro-cid-[^"]*' | head -1

# Check for correct CSS path in HTML
curl -sk https://domain.com/payment/ | grep -oP '/_astro[^"]*\.css'
```

## Key Lesson from May 2026: Double CSS Path Resolution

Even with the root `/_astro/*` handler, the initial build had a second issue: when `handle /payment/*` was used (not `handle_path`), Astro's `/payment/index.html` referenced `/_astro/style.css` (root-relative), but the root `/_astro/*` handler wasn't present yet. This caused the page to render without CSS (white background, unstyled HTML).

**Solution**: Always add BOTH:
1. Root `handle_path /_astro/*` → serves Astro CSS at root level
2. `handle /payment/*` (NOT `handle_path`) → serves `/payment/index.html` correctly

**Order in Caddyfile matters**: `/_astro/*` handler must come BEFORE the Flutter SPA fallback, or the Flutter SPA catches the CSS request.

## Lesson: Flutter Service Worker Auto-Unregisters

The Flutter web app's `flutter_service_worker.js` contains:
```js
self.addEventListener('activate', function(event) {
    event.waitUntil(self.registration.unregister());
});
```
This means the service worker unregisters itself on activation — it won't persistently cache old HTML. No need to manually clear service workers after deployment.
