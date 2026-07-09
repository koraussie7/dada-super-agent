# Caddy + Flutter + Astro Coexistence Pattern

From: DADA deployment at `privseai.com`
Date: 2026-05-20

## Context

One domain (`privseai.com`) serves:
- Flutter web app at `/` (main site, SPA with `index.html` fallback)
- Astro static site at `/payment` (payment landing page)
- Astro static site at `/pricing` (shares same build as /payment)

## Final Caddyfile Pattern

```caddy
privseai.com {
    tls /path/to/certs

    # Flutter SPA catch-all — MUST be AFTER specific handlers
    handle {
        @not_file {
            not file
        }
        rewrite @not_file /index.html
        file_server
    }

    # Astro static site — use handle (NOT handle_path)
    redir /payment /payment/ 308
    handle /payment/* {
        root * /var/www/astro-payment
        file_server
    }

    # Same for /pricing
    redir /pricing /pricing/ 308
    handle /pricing/* {
        root * /var/www/astro-payment
        file_server
    }

    # CRITICAL: Root _astro handler for Astro's root-relative CSS paths
    # Astro generates <link href="/_astro/style.css"> regardless of subdirectory
    handle_path /_astro/* {
        root * /var/www/astro-payment/_astro
        file_server
    }
}
```

## Order Matters

Caddy evaluates `handle` blocks in order. The **Flutter SPA catch-all must be LAST**, after all specific subdirectory handlers. Otherwise, the `rewrite @not_file /index.html` will intercept `/payment/` requests.

## Pitfalls Encountered

1. **`handle_path` on `/payment/*`** — Strips the `/payment` prefix, so `/payment/` serves `astro-payment/index.html` (root-level) instead of `astro-payment/payment/index.html` (subdirectory). Use `handle` instead.

2. **Missing `/_astro/` handler** — Browser requests `/_astro/style.css` (root-relative), but no handler existed. Returns 404 → page renders as unstyled HTML (white background, black text). Fixed by adding `handle_path /_astro/*` with root pointing to Astro's `_astro` directory.

3. **Astro build output** — When building:
   ```
   dist/
     _astro/       ← CSS must be served from root /_astro/
     payment/      ← HTML must be served from /payment/
     images/       ← Static assets
   ```
   Copy ALL of these to the deployment directory. Only copying `payment/` is insufficient.

## Deploy Command

```bash
cd /root/dada-platform
npx astro build
cp -r dist/* /var/www/astro-payment/
systemctl reload caddy
```

## Verification

```bash
# Page renders
curl -sk -o /dev/null -w "%{http_code}" https://example.com/payment/

# CSS accessible
curl -sk -o /dev/null -w "%{http_code}" https://example.com/_astro/index.*.css

# Check actual content (look for PGLayout scope attribute)
curl -sk https://example.com/payment/ | grep -o 'data-astro-cid-[^"]*'
```
