---
name: mastodon-selfhosting
description: Self-host a Mastodon instance — Docker Compose deployment, admin operations, trends configuration, media management, account creation, API token generation, and auto-posting bots.
version: 1.0.0
author: Hermes Agent
tags: [devops, mastodon, self-hosted, social-media, docker, caddy, rails]
---

# Mastodon Self-Hosting

## Overview

Manage a self-hosted Mastodon instance (privseai.com, v4.5.10) running in Docker Compose. Covers admin operations, Rails console commands, API usage, and common maintenance tasks.

## Architecture

```
Caddy (225 server)
  └─ privseai.com → mastodon-web-1:3000 (Puma)
  └─ privseai.com/api/v1/streaming/* → mastodon-streaming-1:4000
  └─ /dada-nav.css → static file
  └─ /dada-nav.js → static file (custom nav bar)

Docker stack (mastodon/)
  ├─ mastodon-web-1        — Rails Puma app server
  ├─ mastodon-sidekiq-1    — Background job processor
  ├─ mastodon-streaming-1  — WebSocket streaming server
  ├─ mastodon-redis-1      — Redis cache/queue
  └─ mastodon-db-1         — PostgreSQL 14
```

## Environment

| Setting | Value | Notes |
|---------|-------|-------|
| Docker dir (dedicated) | `/root/mastodon/` | standalone compose stack |
| Docker dir (unified) | `/root/dada-universe/` | unified compose with loops/pixelfed/etc. |
| Compose type | standalone `docker-compose.yml` or unified under `services/mastodon/` | env_file: `./services/mastodon/.env` |
| Reverse proxy | Caddy | `/etc/caddy/Caddyfile.mastodon` (subdomain) OR `privseai.com` block in main `/etc/caddy/Caddyfile` (root domain) |
| Media storage | Local filesystem or `mastodon-system` Docker volume | |
| Custom views | `/root/mastodon/custom/views/` or `/root/dada-universe/services/mastodon/` | application.html.haml override |
| Custom assets | `/root/mastodon/custom/public/` or `/root/dada-universe/services/mastodon/` | CSS/JS for nav bar |
| .env file (dedicated) | `/root/mastodon/.env.production` | |
| .env file (unified) | `/root/dada-universe/services/mastodon/.env` | ⚠️ docker-compose.yml references `./services/mastodon/.env` — edits to `services/mastodon/.env` require `docker compose up -d` (not just restart) to take effect |
| Admin user | koraussie@gmail.com / dada2024 | Must set `role_id: 1` AND `approved: true` |

## Common Admin Tasks

### Rails Console (bin/rails runner)

All admin operations go through the web container:

```bash
docker exec mastodon-web-1 bin/rails runner '<ruby_code>'
```

### Create Admin User (Fresh Deploy)

**Method 1 — tootctl (simpler, recommended):**

```bash
cd /root/dada-universe/services/mastodon
docker compose exec web bin/tootctl accounts create USERNAME \
  --email user@domain.com \
  --role Admin \
  --confirmed \
  --approve
```

Output includes auto-generated password:
```
New password: b286d21a94d6162bc854000b9c40ecef
```

**Method 2 — Rails console (more control):**

After `db:setup` completes, create the admin account:

```ruby
user = User.new(
  email: "admin@domain.com",
  password: "secure_password!",
  password_confirmation: "secure_password!",
  agreement: true,
  approved: true,
  confirmed_at: Time.now.utc
)
user.account = Account.new(username: "admin", display_name: "Admin")
user.save!
user.update!(role_id: 1)
```

⛔ **Pitfall:** `rails runner` uses Sidekiq and connects to Redis. If Redis is unreachable or the command takes >15s, you may see `GET http://redis:6379/ => retry` warnings — this is normal for one-off runner commands.

⚠️ **Pitfall:** `unknown attribute 'admin' for User` — Mastodon v4.5+ removed the boolean `admin` column. Use `role_id: 1` instead. The default admin `UserRole` is created by `db:setup`; it always gets `id=1`.

⚠️ **Pitfall:** On retry after a failed first attempt, you may see `ERRORS: 이메일 주소은(는) 이미 존재합니다, Username은(는) 이미 존재합니다` — the Account was created but not the User (or vice versa). Use `find_or_initialize_by` to recover:

⚠️ **Pitfall: `approved: false` causes 404 on profile page.** After user creation, `approved` defaults to `false` even when `confirmed_at` is set. The user can log in but their profile (`/@username`) returns 404 because Mastodon hides unapproved accounts. Fix explicitly set `approved: true` on user creation or update it afterwards:
```ruby
user.update(approved: true)
```

```ruby
user = User.find_or_initialize_by(email: "admin@domain.com")
user.password = "secure_password!"
user.account = Account.find_or_initialize_by(username: "admin") { |a| a.display_name = "Admin" }
user.confirmed_at ||= Time.now.utc
user.approved = true
user.role_id = 1
user.save!
```

### Create Account + Generate API Token

```ruby
# Create account
acct = Account.create!(
  username: 'newuser',
  display_name: 'Display Name',
  note: 'Bio text',
  discoverable: true,
  bot: false,
  locked: false
)
user = User.create!(
  email: 'user@example.com',
  password: 'secure_password!',
  account: acct,
  agreement: true,
  locale: 'ko',
  confirmed_at: Time.now.utc
)

# Generate OAuth token (no expiry)
app = Doorkeeper::Application.create!(
  name: 'my-app',
  redirect_uri: 'urn:ietf:wg:oauth:2.0:oob',
  scopes: 'read write follow',
  confidential: false
)
token = Doorkeeper::AccessToken.create!(
  resource_owner_id: user.id,
  application_id: app.id,
  scopes: 'read write follow',
  expires_in: nil
)
puts token.token
```

⚠️ **Pitfall:** If account creation fails on second attempt with "Username already exists", the Account was created but User creation failed. Create the User linked to the existing Account:
```ruby
acct = Account.find_by(username: 'dada')
user = User.create!(email: '...', password: '...', account: acct, ...)
```

### Check Dynamic Settings

```ruby
Setting.trends?                          # → true/false
Setting.registrations_mode               # → 'none'/'open'/'approved'
Setting.trendable_by_default             # → true/false — posts auto-eligible for trending
Setting.require_review                   # → trends require admin approval
```

### Enable Registration

```ruby
Setting.registrations_mode = 'open'
```

Check via API:
```bash
curl -s https://privseai.com/api/v1/instance | python3 -c "
import json,sys; d=json.load(sys.stdin)
print('Registrations:', d.get('registrations'))
"
```

### OIDC / Google Social Login

Configured via `.env.production` env vars, loaded at container start:

```bash
# Add to /root/mastodon/.env.production:
OIDC_ENABLED=true
OIDC_DISPLAY_NAME=Google
OIDC_ISSUER=https://accounts.google.com
OIDC_DISCOVERY=true
OIDC_SCOPE=openid,email,profile
OIDC_UID_FIELD=sub
OIDC_CLIENT_ID=YOUR_GOOGLE_CLIENT_ID
OIDC_CLIENT_SECRET=YOUR_GOOGLE_CLIENT_SECRET
OIDC_REDIRECT_URI=https://privseai.com/users/auth/openid_connect/callback
OIDC_SECURITY_ASSUME_EMAIL_IS_VERIFIED=true
```

⚠️ **After changing `.env.production`, containers must be RECREATED** — `docker compose restart` does NOT reload env_file. Use `docker compose up -d`.

Verify routes are registered:
```bash
docker exec mastodon-web-1 bin/rails routes | grep openid_connect
```

The OIDC gem (`omniauth_openid_connect v0.8.0`) is pre-bundled in the Mastodon v4.5.10 image — no gem install needed.

### Refresh Trends

```ruby
Scheduler::Trends::RefreshScheduler.new.perform
# Equivalent to running the Sidekiq scheduler job
```

### Delete All Account Posts

```ruby
acct = Account.find_by(username: 'account_name')
acct.statuses.find_each do |s|
  puts "Deleting #{s.id}"
  s.destroy!
end
```

### Delete All Boosts by an Account

```ruby
acct = Account.find_by(username: 'username')
Status.where(account_id: acct.id).where.not(reblog_of_id: nil).find_each do |s|
  s.destroy!
end
```

## Caddy Configuration

### Subdomain Method (social.privseai.com)

Three approaches, from simplest to most configurable:

**Approach A — Alias on main site block (simplest, same backend):**

When `social.privseai.com` should serve the exact same content as `privseai.com`, just add it as a comma-separated alias:

```caddy
privseai.com, social.privseai.com {
    # All routes and handlers shared between both domains
    reverse_proxy http://127.0.0.1:3000
}
```

Caddy auto-provisions a Let's Encrypt certificate for the alias domain on reload. Verify DNS names registered:

```bash
# Check cert was obtained
ls /var/lib/caddy/.local/share/caddy/certificates/acme-v02.api.letsencrypt.org-directory/social.privseai.com/
```

**Approach B — Separate site block (more configurable):**
social.privseai.com {
    tls admin@privseai.com
    reverse_proxy http://127.0.0.1:3000

    @mastodon_web path /api/* /auth/* /settings/* ...
    handle @mastodon_web {
        reverse_proxy http://127.0.0.1:3000
    }

    @mastodon_streaming path /api/v1/streaming/*
    handle @mastodon_streaming {
        reverse_proxy http://127.0.0.1:4000
    }

    handle {
        reverse_proxy http://127.0.0.1:3000
    }
}
```

Import from the main Caddyfile:
```caddy
import Caddyfile.mastodon
```

### Root Domain Method (privseai.com)

Mastodon routes directly on the apex domain. Useful when you want `privseai.com/@dada` profile URLs. Requires careful route ordering — Mastodon routes must come BEFORE other apps:

**⚠️ CRITICAL:** The `@mastodon_web` path group MUST include `/*` at the end to catch user profile URLs (`/@username`) and other Mastodon-internal routes. Without `/*`, paths like `/@dada` fall through all handlers and return an empty 200 or 404.

**⚠️ DADA Nav static files must be handled BEFORE the Mastodon catch-all.** If using custom navigation files (`/dada-nav.css`, `/dada-nav.js`), add dedicated `handle` blocks above the Mastodon route group. Otherwise the `/*` catch-all sends them to Mastodon and they return 404:

```caddy
# Full privseai.com block: DADA nav → Mastodon → Flutter app → other routes
privseai.com {
    tls /etc/letsencrypt/live/privseai.com/fullchain.pem /etc/letsencrypt/live/privseai.com/privkey.pem

    # ── 0. DADA Nav static files FIRST (before Mastodon catch-all) ──
    handle /dada-nav.css {
        root * /var/www/dada-nav
        file_server
    }
    handle /dada-nav.js {
        root * /var/www/dada-nav
        file_server
    }

    # ── 1. Mastodon routes SECOND — WITHOUT `/` in path matcher ──
    @mastodon_web path /api/* /auth/* /settings/* /explore/* /public/* /about/* /terms/* /privacy/* /tags/* /embed/* /media_proxy/* /avatars/* /headers/* /emoji/* /assets/* /packs/* /system/* /web/* /oauth/* /*
    handle @mastodon_web {
        reverse_proxy http://127.0.0.1:3000
    }

    @mastodon_streaming path /api/v1/streaming/*
    handle @mastodon_streaming {
        reverse_proxy http://127.0.0.1:4000
    }

    # ── 2. Root redirect ──
    redir / https://privseai.com/public/local 302
    # ⚠️ `redir` MUST come BEFORE any `handle` blocks. In Caddy v2, `handle`
    # blocks are terminal route groups — once a request matches a `handle`,
    # Caddy stops evaluating further directives. If `redir` is placed after
    # `handle` blocks, the catch-all handle catches `/` before the redirect
    # runs, proxying root requests to Mastodon instead of redirecting.

    # ── 3. Other app routes (non-Mastodon) ──
    handle_path /app* {
        uri strip_prefix /app
        root * /var/www/privseai/build/web
        @not_file { not file }
        rewrite @not_file /index.html
        file_server
    }

    handle /ai/* { reverse_proxy localhost:8000 }
    # ... more API routes as needed
}
```

In the root-domain method, `social.privseai.com` typically redirects to `privseai.com`:

Mastodon 4.x computes trending statuses via `Scheduler::Trends::RefreshScheduler` running every ~5 minutes via Sidekiq.

### Prerequisites for Trending

- Status must be public
- Account must be `discoverable: true`
- At least 1 favorite or boost
- The status must have a `trendable` flag (can be reviewed)
- Bot accounts (`bot: true`) are excluded by default
- `Setting.trendable_by_default` must be `true` for posts to auto-qualify

### Enable Automatic Trending

On small instances, posts may never appear in trending even with favs/boosts because `trendable_by_default` defaults to `false`:

```ruby
Setting.trendable_by_default = true
```

### Manual Trending for Small Instances

On small instances (≤3 accounts), the trending algorithm may not pick up posts even with engagement because it requires activity from multiple distinct accounts. Workaround: insert directly into `status_trends` table.

```bash
# Direct DB insertion (run from host)
docker exec mastodon-db-1 psql -U mastodon -d mastodon -c "
INSERT INTO status_trends (status_id, account_id, score, rank, allowed, language) 
SELECT s.id, s.account_id, 1.0, 
  (SELECT COALESCE(MAX(rank),0)+1 FROM status_trends), true, 'ko'
FROM statuses s 
WHERE s.account_id = '<ACCOUNT_ID>'  -- or other filter
AND NOT EXISTS (SELECT 1 FROM status_trends st WHERE st.status_id = s.id);
"

# Verify
docker exec mastodon-db-1 psql -U mastodon -d mastodon -c "SELECT * FROM status_trends ORDER BY score DESC;"
```

#### Automated Trends Keeper Cron

On very small instances (<5 accounts), the refresh scheduler may clear manually-inserted trends. Create a cron job that re-inserts @dada's posts into `status_trends` every 2 minutes:

```bash
#!/bin/bash
# ~/.hermes/scripts/ensure-mastodon-trends.sh
docker exec mastodon-web-1 bin/rails runner "Setting.trendable_by_default = true" 2>/dev/null

docker exec mastodon-db-1 psql -U mastodon -d mastodon -t -c "
INSERT INTO status_trends (status_id, account_id, score, rank, allowed, language)
SELECT s.id, s.account_id, 1.0,
  (SELECT COALESCE(MAX(rank), 0) + 1 FROM status_trends),
  true, COALESCE(s.language, 'ko')
FROM statuses s
WHERE s.account_id = '<ACCOUNT_ID>'
  AND s.created_at > NOW() - INTERVAL '48 hours'
  AND NOT EXISTS (SELECT 1 FROM status_trends st WHERE st.status_id = s.id)
  AND (s.text IS NOT NULL AND s.text != '')
ORDER BY s.created_at DESC;
" 2>/dev/null
```

Register as Hermes cron:
```bash
hermes cron create --name "Mastodon Trends Keeper" --schedule "every 2m" --script "ensure-mastodon-trends.sh" --no-agent --deliver local
```

Script MUST be in `~/.hermes/scripts/` (absolute paths rejected).

### Lower Trending Threshold

On small instances with few accounts, default `min_score` may be too high:

```ruby
Setting.set('trends_statuses_min_score', 1)
# Verify
Setting.trends_statuses_min_score  # => 1
```

This is a dynamic setting (survives restarts).

## Review Approval (Critical for Web UI)

After `RefreshScheduler` runs, trending items may still need **review approval** before appearing in the web UI. Without this, the API returns data but the page shows "Nothing is trending right now."

```ruby
# Run AFTER RefreshScheduler — required for web UI visibility
Scheduler::Trends::ReviewNotificationsScheduler.new.perform
```

**Always run both in sequence:**
```ruby
Scheduler::Trends::RefreshScheduler.new.perform
Scheduler::Trends::ReviewNotificationsScheduler.new.perform
```

### Auto-Refresh Cron

```bash
# Run both schedulers every minute via no_agent cron
docker exec mastodon-web-1 bin/rails runner "Scheduler::Trends::RefreshScheduler.new.perform; Scheduler::Trends::ReviewNotificationsScheduler.new.perform"
```

**Cron job pitfalls:**
- Default `repeat: once` when using `--schedule "1m"` — must explicitly set `--repeat 1000000` for recurring
- If using `no_agent=True`, the script output is delivered verbatim; `prompt` is ignored
- Verify with `hermes cron list` after creation

### Check Current Trending Statuses

```ruby
# After refresh, query trending statuses
Trends.statuses  # Trends::Statuses object
```

API endpoint: `GET /api/v1/trends/statuses` — returns 200 without auth.

### Common Issues

| Symptom | Cause | Fix |
|---------|-------|-----|
| API returns 200 but `[]` | Trends not computed yet | Run `Trends::RefreshScheduler.new.perform` |
| API returns data but Web UI says "Nothing is trending right now" | Items pending review approval | Run ReviewNotificationsScheduler AFTER RefreshScheduler |
| Only appears when logged in | Auth-required setting | Check `limited_federation_mode`, `AUTHORIZED_FETCH` |
| Bot posts not trending | Bot accounts excluded by default | Set account `bot: false` or adjust admin settings |

## Media Upload Fixes

### Permission Denied (@media_attachments)

The web container runs as `mastodon` user (UID 991). The `system/` directory must be writable:

```bash
# From host
chmod 777 /root/mastodon/public/system
mkdir -p /root/mastodon/public/system/media_attachments/files
chmod -R 777 /root/mastodon/public/system

# Upload test (from host)
curl -s -X POST "https://privseai.com/api/v1/media" \
  -H "Authorization: Bearer <TOKEN>" \
  -F "file=@image.jpg;type=image/jpeg"
```

## Troubleshooting: Mastodon Page Unreachable / Cloudflare 525

When `social.privseai.com` (or your Mastodon subdomain) suddenly stops loading — browser shows Cloudflare 525, "SSL handshake failed", or the page went blank — follow this diagnostic workflow:

### Step 1 — Check Docker Containers

```bash
docker ps --filter name=mastodon | grep -E "web|streaming|sidekiq"
```

**Expected:** All containers show `Up` + `(healthy)`. If any are restarting or unhealthy, start there.

If containers are healthy but the local web port responds with 403:
```bash
# Direct check on port 3000 (bypasses Caddy)
curl -s -H "Host: social.privseai.com" http://localhost:3000/ -o /dev/null -w "HTTP %{http_code}\n"
```
**403** = Rails HostAuthorization — means the web app IS running, this is expected for direct-to-port checks.  
**Connection refused** = web container is not listening — investigate the container.

### Step 2 — Check Caddy Domain Coverage

The most common cause: the Mastodon Caddyfile is **not imported** in the main Caddyfile.

```bash
# Does the Mastodon subdomain have a site block?
grep "Caddyfile.mastodon\|social.privseai.com\|yourdomain" /etc/caddy/Caddyfile

# Check if the Mastodon Caddyfile exists but isn't imported
ls /etc/caddy/Caddyfile.mastodon 2>/dev/null && echo "EXISTS" || echo "MISSING"
grep "mastodon" /etc/caddy/Caddyfile
```

**Diagnosis matrix:**

| grep result | Meaning | Fix |
|-------------|---------|-----|
| `social.privseai.com` found in `Caddyfile` | ✅ Domain is configured | Next step |
| `Caddyfile.mastodon` not found in `Caddyfile` | ❌ Import missing | Add `import Caddyfile.mastodon` line |
| `Caddyfile.mastodon` doesn't exist on disk | ❌ File deleted | Restore from `.bak`: `cp /etc/caddy/Caddyfile.mastodon.bak /etc/caddy/Caddyfile.mastodon` then add import |

### Step 3 — Fix: Add the Import

```bash
# Add the import line (use correct path for your setup)
# Find the last "import" line and insert after it
sed -i '/^import/a\\n# Mastodon\nimport Caddyfile.mastodon' /etc/caddy/Caddyfile

# Format and reload
caddy fmt --overwrite /etc/caddy/Caddyfile
caddy reload --config /etc/caddy/Caddyfile
```

**Watch the logs for cert provisioning:**
```bash
journalctl -u caddy --since "30 seconds ago" --no-pager 2>&1 | grep "social.privseai.com\|certificate\|acme"
```
Caddy auto-provisions a Let's Encrypt certificate for the new domain. This takes 5-15 seconds. You'll see:
```
enabling automatic TLS certificate management
served key authentication
authorization finalized
certificate obtained successfully
```

### Step 4 — Wait for TLS + Purge Cloudflare Cache

After the cert is obtained, the domain should respond. If it still shows 525 (Cloudflare has cached the error):

```bash
# Purge Cloudflare cache for the Mastodon domain
ZONE_ID="<your-zone-id>"
CF_TOKEN="<your-cf-token>"
curl -s -X POST "https://api.cloudflare.com/client/v4/zones/$ZONE_ID/purge_cache" \
  -H "Authorization: Bearer $CF_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"files":["https://social.privseai.com/","https://social.privseai.com/explore","https://social.privseai.com/api/v1/instance"]}'
```

### Step 5 — Restart Mastodon Web Container

```bash
docker restart mastodon-web-1
# Wait 10s for health check to pass
sleep 10
```

### Step 6 — Verify

```bash
# Test all endpoints
curl -s -o /dev/null -w "HTTP %{http_code}\n" https://social.privseai.com/           # → 200
curl -s -o /dev/null -w "HTTP %{http_code}\n" https://social.privseai.com/api/v1/instance  # → 200
curl -s https://social.privseai.com/api/v1/timelines/public 2>/dev/null | python3 -c "import sys,json; d=json.load(sys.stdin); print(f'Posts loaded: {len(d)}')"
```

### Prevention: Verify Imports After Any Caddyfile Refactoring

After any change that touches the Caddyfile structure (splitting, merging, adding/removing imports), check that ALL domains still have site blocks:

```bash
# List all domains that Caddy is configured to serve
grep -rh "^[a-zA-Z].*\.\|^import " /etc/caddy/Caddyfile* 2>/dev/null | grep -v ".bak"

# Cross-reference with DNS records or mental checklist
# For each domain: curl -sI https://domain.tld/ | head -1
```

## Custom Navigation Bar (HAML Template Approach)

The DADA nav bar uses a **HAML template override** with direct HTML links, served via Mastodon's Rails rendering pipeline. A supporting JS injector handles React SPA recovery.

### Architecture (Current)

| Layer | File | Purpose |
|-------|------|---------|
| **HAML template (primary)** | `/root/mastodon/custom/views/layouts/application.html.haml` | Server-rendered nav with static `<a>` links for top bar + bottom tab bar |
| **CSS** | `/var/www/dada-nav/dada-nav.css` | Positioning, styling, z-index for fixed nav bars |
| **JS injector (React backup)** | `/var/www/dada-nav/dada-nav.js` | MutationObserver re-injects nav if React SPA replaces the DOM — contains `NAV_HTML` and `TABBAR_HTML` strings with mirrored links |

The HAML template override is volume-mounted into the Docker container. Even when the JS injector is present, the **HAML template is the source of truth** for the nav structure on initial page load and non-SPA pages.

### Adding/Removing Nav Links

**Step 1 — Edit the HAML template** (primary):
Edit `/root/mastodon/custom/views/layouts/application.html.haml` — find the `<a>` tags in the top nav (`%nav#dada-nav`) and bottom tab bar (`%nav#dada-tabbar`). Update `{ href: "..." }` attributes directly:
```haml
%a.dada-nav-logo{ href: "https://app.privseai.com" } DADA
%a{ href: "https://app.privseai.com" } 🤖 DADA
```

**Step 2 — Update the JS injector** (if present):
Edit `/var/www/dada-nav/dada-nav.js` — update `NAV_HTML` and `TABBAR_HTML` string variables to match the HAML changes. This ensures re-injected nav on SPA re-render has the correct links.

**Step 3 — Bump version cache-busters:**
In the HAML template's `<link>` and `<script>` tags, increment the `?v=N` query param:
```haml
%link{ rel: "stylesheet", href: "/dada-nav.css?v=6" }/
%script{ src: "/dada-nav.js?v=10", defer: true }
```

**Step 4 — Restart the web container:**
```bash
docker restart mastodon-web-1
```

**Step 5 — Verify changes:**
Check the live page's anchor href values to confirm:
```bash
# Using curl + grep to check HTML source
curl -s https://privseai.com/ | grep -oP 'dada-nav[^>]*href="[^"]*"'

# Or using browser console (preferred): document.querySelectorAll('nav a')
```

Paths can be absolute (`https://app.privseai.com`) or relative (`/videos/`, `/posts/`).

### Pitfall: Dual Update Required

The HAML template and JS injector are **two separate sources of truth** for the same navigation. When modifying links:
- ✅ Always update BOTH files for consistency
- ✅ Always update `getCurrentTab()` in the JS injector when changing `data-tab` attribute values
- ✅ Copy updated files to **both** locations: `/var/www/dada-nav/` (Caddy static serving) AND `/root/mastodon/custom/public/` (Mastodon volume mount)
- ❌ Updating only one leaves stale URLs on React SPA page transitions
- ❌ Forgetting to restart the container = no visible change
- ❌ Forgetting to verify = user will call you out (always check href values on the live page after restart)

### Pitfall: CSS Media Query Hides Tabbar on Desktop

The bottom tab bar CSS may hide itself on wide screens via a `@media (min-width: 1024px)` rule:

```css
@media (min-width: 1024px) {
  .dada-tabbar { display: none; }
  body { padding-bottom: 0 !important; }
}
```

This causes the tabbar to show on iPhone/Android (~390-430px) but **not on Windows desktop (1366-1920px)**. If the user reports the bottom menu is missing on their computer, check `dada-nav.css` for this rule and remove it. After removing, bump the CSS version query param (`dada-nav.css?v=5` → `?v=6`) and restart the web container to bust browser cache.

### Pitfall: React SPA May Replace HAML-Rendered Nav

Mastodon's React SPA may replace the entire body content, destroying the HAML-rendered navigation. The JS injector handles this with a MutationObserver that re-injects the nav when it detects it's missing. However, this creates a **brief flash** of missing nav during SPA transitions. To minimize this:

1. Keep the JS polling interval ≤ 30ms (current: 30ms in dada-nav.js)
2. Ensure `getCurrentTab()` returns a `data-tab` value matching one of the injected tab items, or active-tab highlighting won't work
3. When adding/renaming tabs, update both `TABBAR_HTML` string AND `getCurrentTab()` logic

## Auto-Posting Bot Pattern

General pattern for scraping + posting to Mastodon with image attachments:

1. Fetch source page, extract article URLs + titles
2. For each article: fetch detail page, extract text content + image URLs from `AAGAG_AA.content` JS variable (or equivalent)
3. Download first image, upload via `POST /api/v1/media`
4. Post via `POST /api/v1/statuses` with `media_ids[]`
5. Auto-fav and auto-boost via koraussie (admin) account for trending visibility

### Media Upload with MIME Type

```bash
curl -s -X POST "https://privseai.com/api/v1/media" \
  -H "Authorization: Bearer <TOKEN>" \
  -F "file=@image.jpg;type=image/jpeg"
```

Python equivalent with MIME type detection:

| Extension | MIME Type |
|-----------|-----------|
| `.jpg`/`.jpeg` | `image/jpeg` |
| `.png` | `image/png` |
| `.gif` | `image/gif` (also treated as video for timing) |
| `.webp` | `image/webp` |
| `.mp4` | `video/mp4` |
| `.webm` | `video/webm` |
| `.mov` | `video/quicktime` |

Video uploads need longer timeouts (120s download, 120s upload) vs images (20s/30s). Mastodon default video size limit is 40MB.

### Anti-Hotlinking Referer

Some image hosts (e.g., `i.aagag.com` behind Cloudflare) require a Referer header:

```bash
# Without Referer → timeout / 403
curl -s -o img.jpg "https://i.aagag.com/o/KEY.jpg"

# With Referer → works
curl -s -o img.jpg -H "Referer: https://aagag.com/" "https://i.aagag.com/o/KEY.jpg"
```

### State Management

Track posted URLs in a JSON file to avoid duplicates:
```python
STATE_FILE = "/root/.aagag-posted.json"
# Keep last 200 entries, rotate older ones
```

## Reference Files

These references contain deeper detail on specific topics — loaded as `skill_view(name='mastodon-selfhosting', file_path='references/<file>')`:

| Reference | Content |
|-----------|---------|
| `references/mastodon-federation.md` | ActivityPub federation setup — Cloudflare proxy bypass, WebFinger, DNS verification |
| `references/mastodon-locale-patching.md` | Korean locale label changes — edit source files, patch compiled JS, gzip recreation |
| `references/mastodon-haml-css-patterns.md` | Advanced HAML template techniques — auth-state conditionals, CSS selector pitfalls, Haml syntax traps |
| `references/mastodon-bot-automation-deep.md` | Trending source patching, account age workaround, auto-fav/boost, state management |
| `references/compiled-js-route-patching.md` | Patch React route behavior in compiled Vite bundle without rebuilding — component swapping, `exact`/`params` modification, sub-route handling |
| `references/mastodon-deployment-from-scratch.md` | Fresh deployment — secrets, Active Record Encryption, admin role creation, OIDC setup, Caddy TLS |
| `references/nav-customization-example.md` | Full navigation restructure example — link/label changes, dual HAML+JS maintenance, verification |
| `references/bot-automation.md` | Bot account creation, OAuth tokens, auto-posting scripts, cron scheduling, engagement automation |
| `references/oidc-authentik.md` | Authentik as OIDC provider configuration |
| `references/domain-migration.md` | Caddyfile split approach for domain migration |
| `references/public-access-config.md` | API-based verification of public access settings |
| `references/user-wallet-on-registration.md` | Auto-generate Solana keypairs on new user signup |
| `references/env-production-example.md` | Example .env.production for common configurations |

## NSFW/Adult Content Configuration

### Enable NSFW-Friendly Settings (Mastodon v4.5+)

Mastodon has built-in Content Warning/NSFW support. To make an instance adult-content-friendly:

```ruby
# Rails console — enable profile discovery and trending
Setting.profile_directory = true     # Users discoverable in directory
Setting.trends = true                # Trending content enabled
Setting.registrations_mode = 'open'  # Anyone can register
# min_age — leave empty (no age gate), or set integer for minimum age
Setting.min_age = nil
```

### Key Settings Reference

| Setting | NSFW-friendly value | Effect |
|---------|-------------------|--------|
| `profile_directory` | `true` | Adult profiles appear in directory |
| `trends` | `true` | Content can trend (discovery) |
| `registrations_mode` | `"open"` | Anyone can join |
| `min_age` | `nil` (no limit) | No age gate on registration |
| `trendable_by_default` | `true` | Posts auto-eligible for trending |

### Federation Strategy for Adult Instances

The Mastodon network has a fragmented federation landscape for adult content:

- **baraag.net** (294K users, 9M+ posts) — largest adult instance, frequently blocked by mastodon.social
- **Pawoo.net** (100K+) — Japanese Pixiv-affiliated instance
- Self-hosted instances that allow NSFW often get **fediblocked** (domain-blocked) by mainstream instances
- **Strategy**: federate primarily with other NSFW-friendly instances, accept that mainstream instances may block you
- Mastodon 4.5+ allows granular domain blocking — block known problematic instances, allow known-good ones

### Content Warning Enforcement

Mastodon's existing CW system is sufficient for NSFW content. By default:
- Users can mark posts as sensitive (CW) before posting
- Media attachments can be marked as sensitive
- Instance can set `ALLOW_UNSENSORED_MEDIA` to skip automatic sensitivity
- No additional configuration needed — CW is built into the protocol

| File | Description |
|------|-------------|
| `references/containerized-app-ui-customization.md` | Custom UI injection into containerized Rails apps (in self-hosted-docker-deployment) |
| `references/aagag-auto-posting-bot.md` | aagag.com scraping → Mastodon posting bot detail |
| `references/auto-wallet-on-signup.md` | Auto-create Solana wallets for new Mastodon users |
| `references/flutter-app-integration.md` | Flutter (DADA AI) ↔ Mastodon API integration plan — OAuth, timeline feed, posting, notifications |
| `references/compiled-js-route-patching.md` | Patch React route behavior in compiled Vite bundle without rebuilding |

## Pitfalls

- ⚠️ **Media upload fails 500** — Usually `EACCES` on `/opt/mastodon/public/system/media_attachments/`. Container runs as UID 991, host dir owned by root. Fix with `chmod -R 777` from host.

- ⚠️ **Trends not appearing** — Even if API returns data, the Web UI may show "Nothing is trending." Try hard refresh or check if `trendable` flag is set.

- ⚠️ **`aagag_bot` account type** — If `bot: true`, posts are excluded from trends. Set `bot: false` when creating if trending is desired, or have a non-bot account auto-boost.

- ⚠️ **Same-account fav/boost doesn't help trends** — A post where the same user self-favs and the admin boosts won't gain trending score. Need engagement from different accounts.

- ⚠️ **Boosts persist after original deleted** — Deleting original posts doesn't auto-delete boosts. Delete boosts separately via Rails console.

- ⚠️ **`.env.production` changes require recreate, not restart** — `docker compose restart` does NOT reload `env_file`. Use `docker compose up -d` (recreates containers from existing config).

- ⚠️ **Mastodon on a subdomain blocked by HostAuthorization** — If served at `social.yourdomain.com` but LOCAL_DOMAIN=yourdomain.com, add `ALTERNATE_DOMAINS=social.yourdomain.com` to `.env.production` and recreate the container.

- ⚠️ **Port conflict on 3000** — Non-Mastodon Docker containers (e.g., `dropshipping_storefront`, Next.js dev servers) can bind to port 3000 and block `mastodon-web-1`. Symptoms: web container exits (143) or shows healthy but Caddy returns 502 on `privseai.com`. Fix: `docker stop <offending_container> && docker rm mastodon-web-1 && docker compose up -d web`. `docker restart` is NOT enough — the port binding is set at container creation.

- ⚠️ **Image host anti-hotlinking** — If scraping image URLs, some CDNs (Cloudflare) require a `Referer` header matching the source domain. Without it, curl returns 403 or times out.

- ⚠️ **Docker DNS resolution by Compose version** — The DNS name that resolves depends on the Docker Compose version, not Docker Engine version. Important for `.env.production` hostnames:
  
  **Docker Compose v2 (default):** Service names (`db`, `redis`, `es`) resolve, NOT container-prefixed names (`mastodon-db`).
  ```env
  # ✅ CORRECT for Compose v2 — use service name (from docker-compose.yml)
  DB_HOST=db
  REDIS_HOST=redis
  ES_HOST=es
  
  # ❌ WRONG — mastodon-db does not resolve
  DB_HOST=mastodon-db
  ```
  
  **Docker Compose v1 (legacy):** Container-prefixed names resolve (`project_service_1` aliased as `project_service`).
  ```env
  # ✅ CORRECT for Compose v1
  DB_HOST=mastodon-db
  ```
  
  **Verify DNS resolution:**
  ```bash
  # Check what DNS names the db container has
  docker inspect mastodon-db-1 | jq '.[0].NetworkSettings.Networks[].DNSNames'
  # Then use the one that's present
  ```
  
  Check the DNS name the container actually registers — in Docker Compose v2 the service name (e.g. `db`) is always registered as a DNS alias.

- ⚠️ **Fresh deployment: PostgreSQL role must exist first** — On first deploy, the `mastodon-web` container crashes with `FATAL: role "mastodon" does not exist`. The PostgreSQL user must be created before Rails can connect:
  ```bash
  # After DB container is healthy
  docker exec dada-universe-mastodon-db-1 \
    psql -U postgres -c "CREATE ROLE mastodon LOGIN CREATEDB;"

  # Then run db:setup (creates database, runs initial migration)
  docker compose run --rm mastodon-web bundle exec rails db:setup
  ```
  After `db:setup` completes, `docker compose up -d mastodon-web` will start normally.

- ⚠️ **Duplicate `volumes:` in docker-compose.yml causes parse failure** — If the compose file has `volumes:` at top level AND another `volumes:` section later, YAML parsing fails with `mapping key "volumes" already defined at line N`. Merge all volume definitions into a single top-level `volumes:` block. Fix:
  ```yaml
  volumes:
    # All volumes in one block
    mastodon-postgres:
    mastodon-redis:
    ...
    caddy_data:
    caddy_config:        # ← add here, don't create second volumes: section
  ```

- ⚠️ **Root-domain Mastodon requires careful Caddy route ordering** — When Mastodon is on the root domain (e.g. `privseai.com`), Mastodon route matchers must come BEFORE other route handlers to avoid conflicts. The `redir` directive for root (/) MUST come BEFORE any `handle` blocks — see the Redirect section above for the correct ordering.

- ⚠️ **Mastodon SPA redirects `/public/local` → `/explore` for non-logged-in users when `landing_page` is "trends"** — Mastodon's React SPA reads the `landing_page` setting (default: `"trends"`) from the server-rendered initial state JSON. When a non-logged-in user visits `/public/local`, the SPA checks this setting and JavaScript-redirects to `/explore` (the trends page). This happens AFTER Caddy's server-side redirect completes, so curl shows a clean 200 → 200 chain but the browser ends up at `/explore`. Fix: clear the landing_page setting via Rails console:

    ```ruby
    docker exec dada-universe-mastodon-web-1 bin/rails r "Setting.landing_page = ''"
    docker restart dada-universe-mastodon-web-1
    ```

    Setting it to empty string `""` prevents the SPA redirect. Verify with:

    ```bash
    curl -s https://privseai.com/public/local | grep -oP '"landing_page":"[^"]*"'
    # Expected: "landing_page":""
    ```

    NOTE: `Setting.landing_page = nil` also results in an empty/default value — the SPA falls back to `"trends"` in the frontend code. Only setting it to explicit empty string `""` suppresses the redirect.
  ```caddy
  privseai.com {
      # 1. Mastodon routes FIRST
      @mastodon_web path /api/* /auth/* /settings/* ...
      handle @mastodon_web {
          reverse_proxy http://127.0.0.1:3000
      }

      # 2. Root redirect to Mastodon profile
      @root path /
      redir @root /@dada 302

      # 3. Other app routes (Flutter, API, etc.)
      handle_path /app* { ... }   # Flutter web under /app

      # 4. Generic FastAPI routes
      handle /ai/* { reverse_proxy localhost:8000 }
  }
  ```
  The `social.privseai.com` subdomain method is simpler but the root-domain method enables `privseai.com/@dada` profile URLs.

- ⚠️ **DB volume wiped — web container restart loop** — If the Postgres volume gets re-initialized (container recreated from scratch, volume mount path emptied, or `postgres14/` directory missing), the web container enters a restart loop with:
  
  ```
  ActiveRecord::NoDatabaseError: We could not find your database: mastodon.
  ```
  
  **Recovery steps:**
  
  1. Start dependency containers first:
     ```bash
     docker compose up -d db redis es
     ```
  
  2. Check if the database role exists, create if missing:
     ```bash
     docker compose exec db psql -U postgres -c "SELECT rolname FROM pg_roles"
     docker compose exec db psql -U postgres -c "CREATE ROLE mastodon WITH LOGIN CREATEDB;"
     docker compose exec db psql -U postgres -c "CREATE DATABASE mastodon OWNER mastodon;"
     ```
  
  3. Run migration:
     ```bash
     docker compose up -d  # start all to create network
     docker compose stop web sidekiq
     docker compose run --rm web bin/rails db:migrate
     docker compose run --rm web bin/rails db:seed
     ```
  
  4. Create admin and start all services:
     ```bash
     docker compose exec web bin/tootctl accounts create USERNAME --email email@domain.com --role Admin --confirmed --approve
     docker compose up -d
     ```
  
  ⚠️ **Caveat:** This creates a FRESH database — all previous accounts/posts/data are lost unless a Postgres dump exists. Check `/root/` or `/data/` for backups before proceeding.
