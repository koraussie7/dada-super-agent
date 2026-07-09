# Debugging Stale Pages Behind Cloudflare

## Case: kbizhub.com (DADA landing page)

### Initial Symptoms
- User reports "same old page" despite content changes on origin
- curl through Cloudflare returns old content
- Direct origin access shows new content

### Debugging Sequence

1. **Check Cloudflare SSL mode**
   - `GET /zones/{id}/settings/ssl`
   - Found: `full` (requires origin SSL cert)
   - Origin had no valid SSL cert for the domain (Caddy had only privseai.com cert)
   - Fix: Changed to `flexible`

2. **Purge cache after SSL change**
   - `POST /zones/{id}/purge_cache` with `{"purge_everything":true}`

3. **Still stale? Check browser_cache_ttl**
   - `GET /zones/{id}/settings/browser_cache_ttl`
   - Found: `14400` (4 hours) — Cloudflare tells browsers to cache for 4 hours
   - Browsers won't even *ask* for fresh content until TTL expires
   - Fix: Set to `0` (browser must revalidate every request)

4. **Still stale? Enable Dev Mode**
   - `PATCH /zones/{id}/settings/development_mode` with `{"value":"on"}`
   - Bypasses all Cloudflare cache for 3 hours

5. **Still stale? Check browser-side cache**
   - User must clear Chrome site data: `chrome://settings/siteData` → find domain → delete
   - Or hard refresh: `Ctrl+Shift+R`
   - Confirm with user: ask them to check "사용 데이터 없음" (no usage data) in site settings

6. **Eliminate intermediate proxy**
   - Original stack: Cloudflare → Caddy (reverse proxy) → Nginx (static files on :8080)
   - Nginx introduced complexity: internal port (8080) leaked in 301 redirect URLs
   - User requested: "delete nginx" → Caddy serves files directly
   - Caddy config: `root * /var/www/...`, `file_server`, proper cache headers

7. **Verify with browser screenshot**
   - User sent screenshots of Chrome settings (showing "사용 데이터 없음") = browser cache clean
   - Take screenshot from own headless browser to compare with user's view
   - Use `browser_navigate` + `browser_vision` to capture and compare

### Key Numbers
| Setting | Default | Fixed |
|---------|---------|-------|
| SSL mode | full | flexible |
| browser_cache_ttl | 14400 (4h) | 0 |
| Cache-Control header | (missing) | no-store, no-cache |

### API Token Used
- Token: `cfut_Zz5Qdukial312KUpkIaIDVmuhetDBf9Er2sGTnVQ5da4a0c2`
- Account: telekovi
- Zones: 8 (bestbuy747.com, kbizhub.com, kbizlink.com, muhantube.com, privseai.com, etc.)
- Permissions: zone read, zone settings edit, some DNS (limited)

### Architecture Before → After
```
Before: Cloudflare (Full SSL) → Caddy:80 (reverse proxy) → Nginx:8080 → files
After:  Cloudflare (Flexible SSL) → Caddy:80 (direct file_server) → files
```

### Key Lessons
- Cloudflare follows same-origin 301 redirects internally — browser never sees the 301
- `browser_cache_ttl` controls a separate cache layer from `purge_cache` — fix both
- Remove intermediate proxies when Caddy can handle everything directly
- User's Chrome cache shows "사용 데이터 없음" after clearing — verify this before moving on
- One-word "same" from this user = still broken, go deeper
