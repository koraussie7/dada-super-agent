# CDN Video Headers: loops.privseai.com

## Context

SwarmCloud P2P CDN installed on Loops video platform. Caddy sits at edge (Cloudflare → Caddy → nginx inside Docker container).

## Caddy CDN Block (applied)

```caddy
loops.privseai.com {

    tls admin@privseai.com

    # ── CORS (P2P CDN / SwarmCloud) ──
    header Access-Control-Allow-Origin "*"
    header Access-Control-Allow-Methods "GET, HEAD, OPTIONS"
    header Access-Control-Max-Age "86400"

    # ── Service Worker ──
    handle /sw.js {
        reverse_proxy localhost:225
        header Cache-Control "public, max-age=0, must-revalidate"
    }

    # ── Hashed build assets (immutable cache) ──
    # 🔴 CRITICAL: `handle` NOT `handle_path` — backend needs full path to serve static files
    handle /build/assets/* {
        reverse_proxy localhost:225
        header Cache-Control "public, max-age=31536000, immutable"
    }

    # ── Storage files (uploads) ──
    handle /storage/* {
        reverse_proxy localhost:225
        header Cache-Control "public, max-age=31536000, immutable"
    }

    handle /device-id.js {
        root * /var/www/device-auth
        file_server
    }

    # ── Video streaming byte-range ──
    header ?Accept-Ranges bytes

    reverse_proxy localhost:225

    encode gzip zstd

    # ── Security headers ──
    header X-Content-Type-Options "nosniff"
    header X-Frame-Options "SAMEORIGIN"
    header Referrer-Policy "strict-origin-when-cross-origin"

}
```

## nginx Header Conflict (Container Internal)

Loops Docker container nginx had these configs adding headers that conflicted with Caddy:

### performance.conf
```nginx
# assets, media
location ~* \.(?:css|js|jpe?g|png|gif|ico|mp4|webm|...)$ {
    add_header Cache-Control "public, max-age=31536000, immutable";
    ...
}
```

### security.conf
```nginx
add_header X-Frame-Options           "SAMEORIGIN" always;
add_header X-Content-Type-Options    "nosniff" always;
add_header Referrer-Policy           "strict-origin-when-cross-origin" always;
add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
```

### Fix Applied (inside container)
```bash
sed -i '/add_header Cache-Control/d' /etc/nginx/server-opts.d/performance.conf
sed -i '/add_header X-Frame-Options/d' /etc/nginx/server-opts.d/security.conf
sed -i '/add_header X-Content-Type-Options/d' /etc/nginx/server-opts.d/security.conf
sed -i '/add_header Referrer-Policy/d' /etc/nginx/server-opts.d/security.conf
sed -i '/add_header Strict-Transport-Security/d' /etc/nginx/server-opts.d/security.conf
nginx -s reload
```

### Verification Result

| Header | Before | After |
|--------|--------|-------|
| `/sw.js Cache-Control` | max-age=31536000 + max-age=0 (duplicated) | max-age=0, must-revalidate |
| `/ X-Frame-Options` | SAMEORIGIN ×2 | SAMEORIGIN ×1 |
| `/ X-Content-Type-Options` | nosniff ×2 | nosniff ×1 |
| `/ Referrer-Policy` | strict-origin ×2 | strict-origin-when-cross-origin ×1 |

## SwarmCloud sw.js

Created at `loops-app container:/var/www/html/public/sw.js`:

```javascript
// ── SwarmCloud P2P Media Proxy Service Worker ──
// https://docs.swarmcloud.net/media
self.importScripts('https://cdn.jsdelivr.net/npm/@swarmcloud/media/media-proxy.js');
```

## Commands Used

```bash
# Verify origin headers (bypass Cloudflare)
curl -sk --resolve loops.privseai.com:443:127.0.0.1 https://loops.privseai.com/sw.js -I

# Check nginx config inside container
docker exec loops-app sh -c "find /etc/nginx -name '*.conf' -exec echo '=== {} ===' \; -exec cat {} \;"

# Modify nginx inside container (ephemeral — lost on rebuild!)
docker exec loops-app sh -c "sed -i '/add_header Cache-Control/d' /etc/nginx/server-opts.d/performance.conf && nginx -s reload"

# Caddy reload
sudo caddy reload --config /etc/caddy/Caddyfile
```
