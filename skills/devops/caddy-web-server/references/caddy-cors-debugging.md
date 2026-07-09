# CORS Debugging: Loops + api.privseai.com

## Problem

Loops frontend (`loops.privseai.com`) makes API calls to `api.privseai.com/api/v1/*` with axios (`withCredentials: true` + `X-Requested-With: XMLHttpRequest` header). Browser showed `ERR_NETWORK` / "Failed to fetch".

## Root Causes (3 layers)

### 1. Duplicate `Access-Control-Allow-Origin` headers

Upstream Loops Docker Nginx added `add_header Access-Control-Allow-Origin "*"` globally. Caddy's `header` directive APPENDED rather than replaced this header. Result: response had BOTH `*` and `https://loops.privseai.com`.

**Fix:** `header_down` inside `reverse_proxy` block replaces upstream headers.

### 2. Preflight handler matching the wrong origin

The generic `@cors_preflight method OPTIONS` handler (for `app.privseai.com`) was catching ALL OPTIONS requests before the Loops-specific one could match. The handler returned `Access-Control-Allow-Origin: https://app.privseai.com`, which didn't match `https://loops.privseai.com`.

**Fix:** Single unified preflight handler with dynamic origin based on `Origin` request header:
```caddy
@cors_preflight method OPTIONS
handle @cors_preflight {
    @origin_is_loops header Origin *loops.privseai.com*
    @origin_is_app header Origin *app.privseai.com*
    header @origin_is_loops Access-Control-Allow-Origin "https://loops.privseai.com"
    header @origin_is_app Access-Control-Allow-Origin "https://app.privseai.com"
    ...
    respond 204
}
```

### 3. `X-Requested-With` triggers preflight

`X-Requested-With: XMLHttpRequest` is a non-simple CORS header. Adding it triggers a browser preflight OPTIONS request. Without proper preflight handling, all axios requests fail silently.

## Diagnostic Steps

```bash
# 1. Test simple GET (no non-simple headers)
curl -s -D- "https://api.privseai.com/api/v1/config" \
  -H "Origin: https://loops.privseai.com" \
  -o /dev/null | grep -i "access-control"

# 2. Test with X-Requested-With (triggers preflight in browser)
curl -s -D- -X OPTIONS "https://api.privseai.com/api/v1/config" \
  -H "Origin: https://loops.privseai.com" \
  -H "Access-Control-Request-Method: GET" \
  -H "Access-Control-Request-Headers: x-requested-with" \
  -o /dev/null | grep -i "access-control\|^HTTP"

# 3. Bypass Cloudflare for direct test
curl -s -D- "https://api.privseai.com/api/v1/config" \
  -H "Origin: https://loops.privseai.com" \
  --resolve "api.privseai.com:443:185.55.243.225" \
  -o /dev/null | grep -i "access-control"

# 4. Test from browser console
fetch('https://api.privseai.com/api/v1/config', {credentials: 'include'})
  .then(r => r.text()).then(t => console.log('OK', t.substring(0,100)))
  .catch(e => console.error('FAIL', e.message))

# 5. Simulate axios (with X-Requested-With header)
fetch('https://api.privseai.com/api/v1/config', {
  credentials: 'include',
  headers: {'X-Requested-With': 'XMLHttpRequest'}
}).then(r => console.log('OK', r.status))
  .catch(e => console.error('FAIL', e.message))
```

## Key Commands

```bash
# Reload Caddy after CORS config changes
sudo caddy reload --config /etc/caddy/Caddyfile

# Check current CORS headers
curl -s -D- "https://api.privseai.com/api/v1/feed/local" \
  -H "Origin: https://loops.privseai.com" | grep -i "access-control"

# Verify only ONE origin header
curl -s -D- "https://api.privseai.com/api/v1/config" \
  -H "Origin: https://loops.privseai.com" -o /dev/null 2>/dev/null | grep "access-control-allow-origin"
```

## Caddyfile Structure (api.privseai.com)

The `api.privseai.com` block in `/etc/caddy/Caddyfile.part` must have:
1. S3/MinIO proxy with `header_down` CORS
2. Loops API reverse proxy with `header_down` CORS
3. Unified OPTIONS preflight handler (before API handlers)
4. Flutter SPA fallback at the end

⚠️ **Caddyfile indentation MUST be consistent (tabs, not spaces).** Mixed tab/space indentation causes named matchers and handlers to be parsed OUTSIDE the site block, silently disabling them.
