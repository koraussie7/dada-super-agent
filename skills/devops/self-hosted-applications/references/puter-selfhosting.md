---
name: puter-selfhosting
description: Self-host Puter Web OS — Docker deployment, Caddy reverse proxy with subdomain routing, domain configuration, app registration via SQLite, auto-login strategies, and integration with external data sources (business listings, existing databases). Covers deploy, configure, populate with custom apps, and auto-login.
---

# Puter Self-Hosting

Self-host [Puter](https://github.com/HeyPuter/puter) — an open-source web desktop OS — and populate it with custom apps from your own data sources.

## When to Load

- User wants to deploy Puter Web OS on an existing server
- User wants custom apps (individual business pages, dashboards, etc.) inside Puter
- Need to configure Puter's domain, subdomain routing, or TLS
- Need auto-login or guest/public access to Puter
- Need to register apps programmatically via SQLite

## Architecture Overview

```
Browser -> Caddy (HTTPS) -> Puter Docker (:4100)
                              +-- SQLite DB (apps, users, fsentries)
                              +-- S3 (fauxqs) for file storage
```

Puter uses **subdomain-based routing internally**:

| Subdomain | Purpose |
|-----------|---------|
| `puter.<domain>` | GUI desktop |
| `api.<domain>` | REST API |
| `site.<domain>` | Static hosting |
| `app.<domain>` | App hosting |

## Step 1 - Docker Deployment

```bash
docker run -d \
  --name puter \
  --add-host puter.localhost:127.0.0.1 \
  -p 4100:4100 \
  -v /root/puter/volatile:/opt/puter/volatile \
  ghcr.io/heyputer/puter:main
```

For production with subdomain support, use the full docker-compose from the Puter repo.

## Step 2 - Domain Configuration

Puter reads config from `/etc/puter/config.json` inside the container. Create a custom config:

```bash
docker cp /root/puter/config.json puter:/etc/puter/config.json
docker restart puter
```

Key config values:

```json
{
  "domain": "puter.yourdomain.com",
  "protocol": "http",
  "port": 4100,
  "allow_all_host_values": true
}
```

**CRITICAL:** To prevent redirect loops, either set all domains to the same value:

```json
{
  "domain": "puter.privseai.com",
  "static_hosting_domain": "puter.privseai.com",
  "private_app_hosting_domain": "puter.privseai.com"
}
```

Or set up separate subdomains in DNS and Caddy for `site.*` and `app.*`.

## Step 3 - Caddy Reverse Proxy

### Pattern A: Subdomain (`puter.domain.com`)

```caddy
puter.yourdomain.com {
    tls admin@yourdomain.com
    encode gzip zstd
    reverse_proxy localhost:4100
}

api.puter.yourdomain.com {
    reverse_proxy localhost:4100 {
        header_up Host api.puter.localhost
    }
}
```

**Pitfall:** Do NOT use `header_up Host puter.localhost` for the main domain. Puter generates `api_base_url` and `gui_origin` from the incoming Host header. Overriding causes wrong URL generation and mixed-content errors.

### Pattern B: Root Domain (`domain.com`)

Expose Puter directly at the root domain with a separate API subdomain:

```
Browser -> kbizhub.com    -> Puter Docker (:4100)   [GUI]
Browser -> api.kbizhub.com -> same Puter (:4100)    [API]
```

```caddy
kbizhub.com {
    tls admin@domain.com
    encode gzip zstd
    reverse_proxy localhost:4100
}

api.kbizhub.com {
    tls admin@domain.com
    encode gzip zstd
    reverse_proxy localhost:4100
}
```

Puter config for this topology:

```json
{
    "domain": "kbizhub.com",
    "port": 4100,
    "protocol": "http",
    "allow_all_host_values": true,
    "cookie_name": "puter_auth_token"
}
```

**How it works:** Puter's Express routing uses `subdomain: 'api'` middleware on API routes. When the browser sends `Host: api.kbizhub.com`, Express parses `api` as the subdomain of `kbizhub.com`, and the middleware matches. No `header_up Host` override is needed — the natural Host header is correct.

**No `site.*` or `app.*` subdomains needed** in this pattern unless Puter's static/app hosting features are required.

## Step 4 - SQLite Database Access (Docker)

When Puter runs in Docker and the DB is NOT on a mounted volume, use `docker cp`:

```bash
# Copy DB out of container
docker cp puter:/opt/puter/volatile/runtime/puter-database.sqlite /tmp/puter-db.sqlite

# Modify with sqlite3 or Python
python3 << 'EOF'
import sqlite3, uuid
conn = sqlite3.connect("/tmp/puter-db.sqlite")
# ... make changes ...
conn.commit()
conn.close()
EOF

# Copy back into container
docker cp /tmp/puter-db.sqlite puter:/opt/puter/volatile/runtime/puter-database.sqlite
```

**No restart needed** — Puter reads the DB on every request.

For host-mounted volumes, access directly at `/root/puter/volatile/runtime/puter-database.sqlite`

## Step 5 - Registering Custom Apps via SQLite

```python
import sqlite3, uuid, os, json

# Docker approach
os.system("docker cp puter:/opt/puter/volatile/runtime/puter-database.sqlite /tmp/puter-db.sqlite")
conn = sqlite3.connect("/tmp/puter-db.sqlite")
cur = conn.cursor()

# Find owner user
user = cur.execute("SELECT id, uuid FROM user WHERE username=?", ("dada",)).fetchone()
user_id = user[0] if user else 1

for item in listings:
    app_name = f"app-{item['id']}"
    app_uid = f"app-{uuid.uuid4()}"
    existing = cur.execute("SELECT id FROM apps WHERE name=?", (app_name,)).fetchone()
    if existing:
        cur.execute("UPDATE apps SET title=?, index_url=?, owner_user_id=?, approved_for_listing=1 WHERE name=?",
                    (item['title'], item['url'], user_id, app_name))
    else:
        cur.execute("INSERT INTO apps (uid, name, title, index_url, owner_user_id, approved_for_listing) VALUES (?, ?, ?, ?, ?, 1)",
                    (app_uid, app_name, item['title'], item['url'], user_id))
conn.commit()
conn.close()
os.system("docker cp /tmp/puter-db.sqlite puter:/opt/puter/volatile/runtime/puter-database.sqlite")
```

### Apps Table Columns

| Column | Type | Description |
|--------|------|-------------|
| `id` | INTEGER PK | Auto-increment |
| `uid` | CHAR(40) UNIQUE | UUID like `app-<uuid>` |
| `name` | VARCHAR(100) UNIQUE | Slug name (`upso-1`) |
| `title` | VARCHAR(100) | Display name |
| `index_url` | TEXT | URL the app loads |
| `icon` | LONGTEXT | Base64 data URL or HTTPS URL |
| `owner_user_id` | INT | User who owns this app |
| `approved_for_listing` | BOOL | Shows in App Center |

**index_url tips:**
- External HTTPS URLs work best
- Remove `X-Frame-Options` from the target page so it can load in Puter's window
- Local files via a separate Caddy route also work

## Step 6 - Auto-Login Strategies

### Strategy A: Cookie-Setting Landing Page

Create a landing page that sets the auth cookie via JS:

```python
import jwt, time, sqlite3

user = conn.execute("SELECT id, uuid, username FROM user WHERE username='dada'").fetchone()
payload = {
    'user_id': user['id'],
    'uuid': user['uuid'],
    'username': user['username'],
    'iat': int(time.time()),
    'exp': int(time.time()) + 86400 * 365,
}
token = jwt.encode(payload, 'dev-jwt-secret-v2-change-me',
                   algorithm='HS256', headers={'kid': 'v2'})

# HTML page JS:
#   document.cookie = "puter_auth_token=" + token + "; path=/; domain=.yoursite.com"
#   localStorage.setItem("puter.auth.token.v2", token)
#   window.location.href = "https://puter.yoursite.com/"
```

### Strategy B: Auth Proxy

A Python proxy that injects the auth cookie into every response from Puter.

Caddy routes through the proxy:

```caddy
puter.yoursite.com {
    reverse_proxy localhost:4101  # auth proxy
}
```

The proxy forwards to Puter on `:4100` with the auth cookie added.

### Strategy C: Direct Token via URL (app mode only)

Puter reads `auth_token` from URL parameters in "app" mode only. For GUI mode, token must be set via:
- `window.auth_token` in server-rendered HTML
- `localStorage.setItem("puter.auth.token.v2", token)`
- `puter_auth_token` cookie

## Step 7 - hostRedirects.js Modification (Alternative to Caddy Host Trick)

When the Caddy `header_up Host puter.localhost` trick isn't an option and you need Puter to serve on the actual external domain, modify the compiled middleware:

```bash
# Add 'puter' as a reserved subdomain so createUserSubdomainRedirect doesn't fire
docker exec puter bash -c '
cat /opt/puter/dist/src/backend/core/http/middleware/hostRedirects.js | \
  sed "s/const RESERVED_SUBDOMAINS = new Set(\[/const RESERVED_SUBDOMAINS = new Set([\n    '"'"'puter'"'"',/" > /tmp/hostRedirects.js && \
  cp /tmp/hostRedirects.js /opt/puter/dist/src/backend/core/http/middleware/hostRedirects.js
'

# Restart Puter for the change to take effect
docker restart puter
```

**When to use this:**
- You need Puter's `api_base_url` and `gui_origin` to reflect the real domain
- You're exposing Puter on a sub-subdomain (e.g., `puter.yourdomain.com` where `puter` is a subdomain of `yourdomain.com`)
- You need the URL to match for OAuth/redirect flows

**When NOT to use:** The Caddy Host header trick (`header_up Host puter.localhost`) is simpler, requires no container modification, and survives container restarts. Prefer it unless you have a specific need for the real domain.

## Step 8 - Populating Apps from External Data

Use a generator script that:
1. Reads listings from an external database (e.g., business listings from a Korean yellowpage)
2. Generates HTML pages for each listing (with phone, hours, KakaoTalk info)
3. Registers each as a Puter app via SQLite

### Example: Ekoreatown Yellowpage Scraping Pattern

When scraping a Korean business directory site:
1. Categories have URLs like `?r=home&m=bbs&bid=yellowpage&cat=CATEGORY_NAME`
2. Pagination via `&p=PAGE_NUMBER`
3. Parse the card-based HTML with regex on `<h5><a>` (business name), `<h5>` with phone (next sibling), and `<i class="fa fa-clock-o">` (hours)
4. Deduplicate by name across pages
5. Generate one HTML file per business with styled cards (gradient header, emoji icon by category, call button, back link)
6. Register all in Puter via the `docker cp` SQLite pattern

Known data patterns from ekoreatown.net:
- Each business card: `<h5><a>NAME</a></h5>` followed by `<h5>PHONE</h5>` and a `<div>` with hours + category badge
- KakaoTalk links appear as `<a href="https://pf.kakao.com/_ID">` or `@username` in text
- Category counts: 한국식당(109), 미용/스파/마사지(28), 과일/빙수(10), etc.

## Step 9 - DNS Requirements

Puter's multi-subdomain architecture needs these DNS records:

```
A    puter.domain.com       -> <server IP>
A    api.puter.domain.com   -> <server IP>
A    site.puter.domain.com  -> <server IP>
```

For full functionality, use wildcard: `*.puter.domain.com -> <server IP>`

## Common Pitfalls

1. **302 redirect loop at root:** Puter's `hostRedirects.js` middleware redirects when the host doesn't match expected subdomains. Set `allow_all_host_values: true` and ensure domain config is correct.

2. **"Jason parse error" / blank page / 404 JSON (`{\"error\":\"Not Found\",...}`):** This happens when Puter's Express app routes are **silently skipped**. Puter's `#materializeRoute` middleware adds a subdomain gate: routes with no `subdomain` option skip when `req.subdomains` is non-empty. For `puter.kbizhub.com`, Express parses `puter` as a subdomain of `kbizhub.com`, so all routes (including `GET /`) return 404.

    **Fix:** Let Caddy send a hostname without subdomains to the Puter container:
    ```caddy
    puter.kbizhub.com {
        reverse_proxy localhost:4100 {
            header_up Host puter.localhost  # no dots → no subdomains → routes match
        }
    }
    ```
    Keep Puter's `config.json` with `domain: "puter.localhost"` to match. External URL stays `puter.kbizhub.com` — Caddy translates transparently.

3. **Auto-login cookie not recognized:** Cookie set with `domain=.kbizhub.com` may not match Puter's internal `domain: "puter.localhost"`. The cookie path and domain must align with what the browser sends to `puter.kbizhub.com` (the external domain), not Puter's internal domain. Set cookie on the external domain and let Caddy proxy it through.

4. **Mixed content errors:** Puter generates `http://` URLs internally. When behind Caddy HTTPS, this is usually fine for API calls (Caddy proxies both), but browser may block mixed content. Set `protocol: "http"` in Puter config (Caddy terminates TLS).

5. **Empty page with JS errors:** Puter's JS can't reach the API subdomain. Check `api_base_url` in the rendered GUI config points to a resolvable endpoint.

6. **Apps don't appear on desktop:** Apps need `owner_user_id` to match the logged-in user. Set `approved_for_listing=1` to show in App Center.

   **Troubleshooting:** If apps are in the DB but invisible, check which user is currently logged in:
   ```sql
   -- Check current sessions: which user_id is active?
   SELECT s.user_id, u.username FROM sessions s
   JOIN user u ON s.user_id = u.id
   WHERE s.revoked_at IS NULL ORDER BY s.last_activity DESC LIMIT 5;
   ```
   The browser's `localStorage.getItem('user')` shows the active username. Compare against `owner_user_id` in the `apps` table. If they don't match, the user needs to log in as the correct account (the one that owns the apps).

7. **Container restart loses config:** Mount a custom config or use `docker cp` after each restart. Better: add `-v /host/config.json:/etc/puter/config.json` to the Docker run command.

8. **Chmod 644 on app HTML files:** If Caddy serves the app HTML from a directory owned by root, ensure files are world-readable (`chmod 644`) — Caddy runs as a non-root user and returns 404 for unreadable files.

9. **Auto-signup creates wrong user on first visit:** When Puter is exposed on a public domain, first-time visitors are auto-signed-up with random usernames (e.g. `teal_watch_958`, `pink_street_4565`). These auto-created users own NO apps. If pre-loaded apps are invisible, check which account is logged in via browser console: `JSON.parse(localStorage.getItem('user')).username`. The apps live under the original owner account (typically `dada`). To fix: log out and log in as the correct owner account. To prevent auto-signup: set `"disable_signup": true` in config.

## Related Skills

- `self-hosted-docker-deployment` - Generic Docker Compose deployments
- `web-server` - Caddy configuration and management (has extensive Puter section)
- `cloudflare` - DNS and SSL configuration
