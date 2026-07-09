# Caddy CDN Configuration for Video Platforms

## Full Site Block Template

```caddy
video.example.com {
    tls admin@example.com

    # ── CORS (P2P / SwarmCloud) ──
    header Access-Control-Allow-Origin "*"
    header Access-Control-Allow-Methods "GET, HEAD, OPTIONS"
    header Access-Control-Max-Age "86400"

    # ── Service Worker ──
    handle /sw.js {
        reverse_proxy localhost:225
        header Cache-Control "public, max-age=0, must-revalidate"
    }

    # ── Build assets (immutable) ──
    handle /build/assets/* {
        reverse_proxy localhost:225
        header Cache-Control "public, max-age=31536000, immutable"
    }

    # ── Storage / uploads ──
    handle /storage/* {
        reverse_proxy localhost:225
        header Cache-Control "public, max-age=31536000, immutable"
    }

    handle /device-id.js {
        root * /var/www/device-auth
        file_server
    }

    # ── Byte-range for streaming ──
    header ?Accept-Ranges bytes

    reverse_proxy localhost:225
    encode gzip zstd

    # ── Security ──
    header X-Content-Type-Options "nosniff"
    header X-Frame-Options "SAMEORIGIN"
    header Referrer-Policy "strict-origin-when-cross-origin"
}
```

## `handle` vs `handle_path` — Critical Difference

| | `handle /path/*` | `handle_path /path/*` |
|---|---|---|
| Path preservation | Preserves full URL path | **Strips** the matched prefix |
| Example | `/build/assets/app.js` → proxy sends `/build/assets/app.js` | `/build/assets/app.js` → proxy sends `/app.js` |
| Effect | nginx serves correct file | nginx can't find file → PHP fallback → HTML |

**Rule of thumb:** Use `handle` unless you explicitly need path rewriting. `handle_path` is like `alias` in nginx — it changes the path sent to the backend.

## Preventing Header Duplication with nginx

When Caddy is in front of nginx, both set response headers. Remove duplicate headers from nginx:

```bash
# nginx performance.conf — remove Cache-Control
sed -i '/add_header Cache-Control/d' /etc/nginx/server-opts.d/performance.conf

# nginx security.conf — remove headers Caddy already sets
sed -i '/add_header X-Frame-Options/d' /etc/nginx/server-opts.d/security.conf
sed -i '/add_header X-Content-Type-Options/d' /etc/nginx/server-opts.d/security.conf
sed -i '/add_header Referrer-Policy/d' /etc/nginx/server-opts.d/security.conf
sed -i '/add_header Strict-Transport-Security/d' /etc/nginx/server-opts.d/security.conf
```

**Make permanent** by adding `RUN sed ...` commands to the Dockerfile.

## Header Verification

```bash
# Bypass Cloudflare
curl -sk --resolve example.com:443:127.0.0.1 https://example.com/sw.js -I
# Check for duplicates:
curl -skI https://example.com/ | grep -iE "cache-control|x-frame|x-content|referrer"
```

Expected: each header appears exactly once.
