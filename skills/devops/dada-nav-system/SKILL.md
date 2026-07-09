---
name: dada-nav-system
description: DADA Navigation Bar system management — top nav, bottom tab bar, CSS, Mastodon HAML template injection. Covers updating tabs, links, icons, responsive visibility, and deployment across all files.
trigger: User asks to modify the DADA navigation bar, bottom tab bar, top nav menu, or any link/icon/label in the privseai.com/social.privseai.com navigation system.
---

# DADA Navigation System

Manages the global navigation for the DADA web ecosystem (privseai.com, social.privseai.com, app.privseai.com, etc.).

## ⚠️ CRITICAL: Mastodon is now LOCAL on 225 SERVER (June 2026)

Mastodon is deployed locally on the 225 server under the unified `/root/dada-universe/` Docker Compose stack. **Do NOT SSH to 110 for Mastodon nav edits.** The old Mastodon on 110 was replaced.

**Nav file locations (225 server — no SSH):**

| File | Path | Purpose |
|------|------|---------|
| HAML template (primary) | `/root/dada-universe/services/mastodon/application.html.haml` | Docker volume-mounted into mastodon-web container |
| CSS (served by Caddy) | `/var/www/dada-nav/dada-nav.css` | Must stay in sync with services dir version |
| JS injector (served by Caddy) | `/var/www/dada-nav/dada-nav.js` | Must stay in sync with services dir version |
| Caddy routes | `/etc/caddy/Caddyfile` — `privseai.com` block | `/dada-nav.css` and `/dada-nav.js` handlers BEFORE Mastodon catch-all |

**Docker volume mount for HAML** (in `/root/dada-universe/docker-compose.yml`):
```yaml
volumes:
  - ./services/mastodon/.env:/mastodon/.env.production:ro
  - ./services/mastodon/application.html.haml:/opt/mastodon/app/views/layouts/application.html.haml:ro
  - mastodon-system:/mastodon/public/system
```

**Caddy route requirement** (in `/etc/caddy/Caddyfile`):
The `/dada-nav.css` and `/dada-nav.js` handlers MUST come BEFORE the `@mastodon_web` catch-all block. Otherwise Mastodon catches all requests and nav files return 404:
```caddy
privseai.com {
    # DADA Nav static files FIRST (before Mastodon catch-all)
    handle /dada-nav.css {
        root * /var/www/dada-nav
        file_server
    }
    handle /dada-nav.js {
        root * /var/www/dada-nav
        file_server
    }

    # Mastodon routes SECOND (with /* catch-all for /@username profiles)
    @mastodon_web path /api/* ... /*

    # Other apps THIRD
}
```

**Cache buster bump required after any CSS/JS change:**
Both the HAML version param AND the served files must be updated:
```bash
# 1. Edit the CSS/JS at /var/www/dada-nav/ (Caddy-served)
# 2. Edit the CSS/JS at /root/dada-universe/services/mastodon/ (for consistency)
# 3. Bump version in HAML: v=N → v=N+1
sed -i 's|dada-nav.css?v=[0-9]*|dada-nav.css?v=NEW|;s|dada-nav.js?v=[0-9]*|dada-nav.js?v=NEW|' /root/dada-universe/services/mastodon/application.html.haml
# 4. Restart mastodon-web
cd /root/dada-universe && docker compose restart mastodon-web
```

**CSS/JS dual-sync requirement:** The CSS/JS files exist in TWO locations that must be kept identical:
1. `/root/dada-universe/services/mastodon/` (source of truth for version control)
2. `/var/www/dada-nav/` (served by Caddy to browsers)

After any edit, copy both files:
```bash
cp /root/dada-universe/services/mastodon/dada-nav.js /var/www/dada-nav/dada-nav.js
cp /root/dada-universe/services/mastodon/dada-nav.css /var/www/dada-nav/dada-nav.css
```

## Root Redirect Architecture — privseai.com/ → @dada

**Critical fact:** The Mastodon post feed (게시물) only works at `privseai.com/@dada`. Root `privseai.com/` does NOT render posts correctly. Every 홈/nav link MUST point to `privseai.com/@dada` directly to avoid broken feeds.

**Caddy setup** (in `/etc/caddy/Caddyfile`, `privseai.com` block):
```caddy
# Redirect root (/) to @dada profile (Mastodon)
@root path /
redir @root /@dada 302
```

**`@mastodon_web` path matcher MUST NOT include `/`**: The named matcher must NOT have `/` in its path list. If included, it matches root requests and proxies to Mastodon directly, bypassing the `redir @root /@dada`. Currently works because `redir` directive order precedes `handle` in Caddy, but future reordering would break it. Fix:

```caddy
# ❌ BROKEN — / in @mastodon_web intercepts root before redir fires
@mastodon_web path /api/* /auth/* ... / /web/* /oauth/*

# ✅ CORRECT — separate redirect, no conflict
@mastodon_web path /api/* /auth/* ... /web/* /oauth/*
@root path /
redir @root /@dada 302
```

**Why @dada specifically:** The Mastodon user profile page (`/@dada`) renders the user's post feed. Mastodon root `/` shows the federated timeline (local/public feed), which is useless as a landing page. All 홈 links must target `@dada` directly.

## System Architecture

Three layers work together plus a device identity layer. All file paths are on the **225 server** (local).

### 0. Device Identity System (Guest Sessions)

Browser-fingerprint-based guest session system that identifies users across all `.privseai.com` subdomains without requiring login.

**Files:**

| File | Path | Purpose |
|------|------|---------|
| JS fingerprint | `/var/www/device-auth/device-id.js` | Browser fingerprint generation + UUID + localStorage + `.privseai.com` cookie |
| Auth page | `/var/www/device-auth/index.html` | Device ID display, account linking, "나중에" button |
| Caddy route (privseai.com) | `/etc/caddy/Caddyfile` | `handle /device-id.js` + `handle_path /device-auth*` BEFORE Mastodon catch-all |
| Caddy route (social.privseai.com) | `/etc/caddy/Caddyfile.mastodon` | SAME two handles needed |
| HAML injection | `application.html.haml` | `%script{ src: "/device-id.js", defer: true }` |

**Flow:**
1. Any `.privseai.com` page loads → HAML includes `<script src="/device-id.js" defer>`
2. JS runs → generates fingerprint hash (UA + screen + WebGL + timezone + canvas fingerprint)
3. Creates UUID from hash: `Math.abs(hash).toString(36).toUpperCase() + Date.now().toString(36).toUpperCase()`
4. Stores in localStorage (`dada_device_id`) and cross-subdomain cookie (`dada_device` with domain `.privseai.com`)
5. Exposes `window.__deviceAuth` globally with `getInfo()`, `setLinked()` methods
6. User can visit `/device-auth/` to see their device ID and optionally link an account

**CRITICAL: Both Caddyfiles must serve this.** The HAML loads `/device-id.js` from wherever the Mastodon page is served — if the route is missing on `social.privseai.com`, the JS fails (404) and the device identity system silently breaks. Always add to BOTH Caddyfiles:

```caddy
# In BOTH /etc/caddy/Caddyfile (privseai.com) AND /etc/caddy/Caddyfile.mastodon (social.privseai.com):
handle /device-id.js {
    root * /var/www/device-auth
    file_server
}
handle_path /device-auth* {
    root * /var/www/device-auth
    file_server
}
```

**CSP note:** The device-id.js uses canvas fingerprinting (WebGL). If the site adds a strict CSP that blocks canvas access, the fingerprint will be less unique. Currently privseai.com's CSP allows it.

**UNIVERSE.SERVICES — SPA Fallback Pitfall (Caddy `route` vs `handle`):**

For services that have a SPA rewrite (`@spa { not file } rewrite @spa /index.html`), the `handle /device-id.js` block at the same level as `file_server` does NOT take priority. The file_server's SPA rewrite catches `/device-id.js` (which doesn't exist in the SPA's directory) and serves index.html instead, returning a false 200 with wrong content-type.

**Fix:** Wrap everything in a `route { }` block. Inside route, `handle` directives execute in definition order:

```caddy
# ❌ BROKEN — handle /device-id.js gets overridden by file_server SPA rewrite
universe.privseai.com {
    handle /device-id.js {
        root * /var/www/device-auth
        file_server
    }
    root * /var/www/universe
    @spa { not file }
    rewrite @spa /index.html
    file_server
}

# ✅ CORRECT — route { } forces ordered execution
universe.privseai.com {
    route {
        handle /device-id.js {
            root * /var/www/device-auth
            file_server
        }
        root * /var/www/universe
        @spa { not file }
        rewrite @spa /index.html
        file_server
    }
    encode gzip zstd
    header { ... }
}
```

**Services that need this route wrapper pattern:**
- `universe.privseai.com` (Vite SPA)
- Any other SPA served by Caddy `file_server` with `@spa` rewrite
- Services with `reverse_proxy` DON'T need this — `handle` works fine before proxy blocks

**Verification:** After adding/debugging a device-id.js route, check both content-type AND content:
```bash
# 1. Check HTTP header — must be application/javascript
curl -sI "https://<domain>/device-id.js" | grep -i content-type
# → content-type: text/javascript; charset=utf-8 (NOT text/html)

# 2. Check local (bypass Cloudflare) to rule out CDN cache
curl -sIk --resolve <domain>:443:127.0.0.1 "https://<domain>/device-id.js" | grep -i content-type

# 3. Check first line — must be "// ── DADA Device Identity"
curl -s "https://<domain>/device-id.js" | head -1
# → "// ── DADA Device Identity (v1) ──" (NOT "<!DOCTYPE html>")
```

**Cloudflare cache:** If the Caddy config was wrong first and then fixed, Cloudflare caches the wrong response for up to 4h (max-age=14400). Purge:
```bash
# After fixing Caddy, purge Cloudflare cache for the specific URL
curl -X POST "https://api.cloudflare.com/client/v4/zones/<ZONE_ID>/purge_cache" \
  -H "Authorization: Bearer <API_KEY>" \
  -H "Content-Type: application/json" \
  -d '{"files":["https://<domain>/device-id.js"]}'
```
If API key is unavailable, wait 4h or append `?v=N` to the URL (and update any HAML/HTML that references it). Cloudflare respects query-string changes as new cache keys.

**Device-ID injection into other services (non-Mastodon):**

For services that aren't Mastodon but need device-id.js, inject the script into the HTML entry point:

| Service | Entry point | Method |
|---------|------------|--------|
| `universe.privseai.com` (Vite SPA) | `/var/www/universe/index.html` | Add `<script src="/device-id.js" defer>` before `</head>` |
| `loops.privseai.com` (Laravel+Vue) | `welcome.blade.php` | Add `<script src="/device-id.js" defer></script>` before `</head>` in the root Blade template |
| Static SPA | `index.html` (Caddy `file_server` root) | Same approach — one script tag per HTML entry point |

**Service deletion procedure** (when a service is removed from the infrastructure):

1. Stop the service container: `docker stop <container> && docker rm <container>`
2. Remove PM2 process if applicable: `pm2 delete <process-name>`
3. Remove the Caddy site block from either `/etc/caddy/Caddyfile` or the imported Caddyfile
4. Validate: `sudo caddy validate --config /etc/caddy/Caddyfile`
5. Reload: `sudo systemctl reload caddy`
6. Clean up any Docker volumes/images if needed: `docker volume rm <volume>`

**Loops source recovery:** If the bind-mounted directories at `/root/loops-fork/` are empty (hiding Docker image files):
```bash
# 1. Clone official source
git clone https://github.com/joinloops/loops-server.git /tmp/loops-src

# 2. Remove empty bind mount directory
rm -rf /root/loops-fork/

# 3. Copy full source
cp -a /tmp/loops-src /root/loops-fork

# 4. The bind mounts in docker-compose.yml now mount real files
# 5. Rebuild: cd /root/dada-universe/services/loops && docker compose build loops
# 6. Restart: docker compose up -d loops
```

### 1. HAML Template (PRIMARY): `/root/dada-universe/services/mastodon/application.html.haml`
- **Mounted as Docker volume**: `/root/dada-universe/services/mastodon/application.html.haml` → `/opt/mastodon/app/views/layouts/application.html.haml:ro`
- THE source of truth for TOP NAV (`dada-nav`) and bottom tab bar (`dada-tabbar`) — renders server-side on every page load
- Includes CSS `<link>` (versioned) and JS `<script>` (versioned)
- Top nav items defined in HAML (lines ~53-59) — these are the ACTUAL items shown
- Tab bar items (lines ~66-80) must also match the JS injector

### 2. JavaScript Injector: `/var/www/dada-nav/dada-nav.js` (served by Caddy)
- **v10+ (dynamic fetch):** No longer hardcodes NAV_HTML/TABBAR_HTML strings. Instead fetches `https://privseai.com/menu` via `fetch()`, parses the HTML with DOMParser, extracts `.sec-top` → OL and `.sec-bottom` → OL items, and injects via `innerHTML` in-place.
- **React-safe:** Uses innerHTML replacement on container elements, NOT outerHTML replacement of the whole nav — prevents React reconciliation crashes.
- **Active tab highlighting:** Uses `getCurrentTab()` which matches by hostname (not `data-tab` attributes), comparing against the `href` URL host part.
- **SPA navigation interception:** Hooks `history.pushState` and `history.replaceState`, listens for `popstate` — re-fetches menu on every route change.
- **30-second interval:** Periodically re-fetches and cleans up injected Mastodon UI elements. Performance-safe (30s vs old 30ms).
- **Cache control:** `{ cache: "no-cache" }` on every fetch — the menu page is always served fresh.
- **HAML version param:** `dada-nav.js?v=42` in the template ensures browser always loads the latest version.

### 3. Static Files: `/var/www/dada-nav/`
- `dada-nav.css` and `dada-nav.js` — served by Caddy at `/dada-nav.css` and `/dada-nav.js` (routes defined in `/etc/caddy/Caddyfile` before Mastodon catch-all)
- **CRITICAL**: These Caddy routes must come BEFORE the `@mastodon_web` catch-all block, otherwise all requests go to Mastodon and the nav files return 404

## Version Comments

Both `dad-nav.js` and `dad-nav.css` have version comments in their headers. Bump these when content changes:

```javascript
// ── DADA Universe Navigation Bar (v9) ──   // in dada-nav.js
```

```css
/* ── DADA Universe Navigation Bar (v8) ── */  // in dada-nav.css
```

The version number is human-readable only — it's NOT the cache-buster (see `?v=N` in HAML). But keeping it accurate helps diagnose which version users are seeing (e.g., via screenshot or browser inspector).

## Git History Tracking

The menu/nav bar files at `/var/www/dada-nav/` are tracked with git for change history. Git was initialized because the user asked "메뉴변경 히스토리 볼수있어" (can I see menu change history).

**Setup (one-time):**
```bash
cd /var/www/dada-nav
git init
git config user.email "danang@privseai.com"
git config user.name "Danang"
git add -A
git commit -m "initial: DADA navigation bar v<version>"
```

**After every menu change, commit:**
```bash
cd /var/www/dada-nav
git add -A
git commit -m "menu: update nav items, v=<version>"
```

**View history:**
```bash
cd /var/www/dada-nav && git log --oneline
# Full diff of changes
cd /var/www/dada-nav && git log -p
```

This captures every nav item addition, removal, reordering, and URL change over time.

**IMPORTANT — Git scope limitation:** The git repo at `/var/www/dada-nav/` only tracks `dad-nav.js` and `dad-nav.css`. The **menu page** at `/var/www/privseai/menu/index.html` is NOT in this repo. To get a complete picture of menu changes, you need to check both git log AND the "Updated" date on the menu page itself.

## Pre-Editing: Create a Backup (CRITICAL)

Before making ANY menu changes, create timestamped backups of both files. The user frequently asks to revert ("다시 복구"):

```bash
# All edits are LOCAL on 225 (no SSH needed)
cp /root/dada-universe/services/mastodon/application.html.haml \
   /root/dada-universe/services/mastodon/application.html.haml.bak.$(date +%Y%m%d-%H%M%S)
cp /root/dada-universe/services/mastodon/dada-nav.js \
   /root/dada-universe/services/mastodon/dada-nav.js.bak.$(date +%Y%m%d-%H%M%S)
echo "Backups created"
```

**Restore pattern when user says "다시 복구":**
```bash
ls -t /root/dada-universe/services/mastodon/application.html.haml.bak.* | head -1
ls -t /root/dada-universe/services/mastodon/dada-nav.js.bak.* | head -1
cp /root/dada-universe/services/mastodon/application.html.haml.bak.<TIMESTAMP> \
   /root/dada-universe/services/mastodon/application.html.haml
cp /root/dada-universe/services/mastodon/dada-nav.js.bak.<TIMESTAMP> \
   /root/dada-universe/services/mastodon/dada-nav.js
# Also sync to Caddy-served location
cp /root/dada-universe/services/mastodon/dada-nav.js /var/www/dada-nav/dada-nav.js
cp /root/dada-universe/services/mastodon/dada-nav.css /var/www/dada-nav/dada-nav.css
cd /root/dada-universe && docker compose restart mastodon-web
```

## Modification Workflow

All edits are done locally on the 225 server. No SSH needed.

### Top Nav Items (HAML only)

Top nav links are defined ONLY in HAML — edit just this one file and restart:

The file is at `/root/dada-universe/services/mastodon/application.html.haml` (Docker volume mount). Edit directly:

```bash
# Edit the HAML file
nano /root/dada-universe/services/mastodon/application.html.haml

# Restart Mastodon web container
cd /root/dada-universe && docker compose restart mastodon-web
```

**Restart required** — HAML is cached in production (Rails view caching). Bind mount syncs the file instantly, but the template won't re-render until the Puma process restarts.

### Tab Bar or JS/CSS Changes (HAML + JS)

For bottom tab bar or link/label changes, update ALL relevant files — the top nav's JS fallback (`NAV_HTML` in `dada-nav.js`) must stay in sync with the HAML:

**Step 1: Edit HAML template**
Edit `/root/dada-universe/services/mastodon/application.html.haml`

**Step 2: Edit the JS fallback file**
Edit `/var/www/dada-nav/dada-nav.js`
Update the `NAV_HTML` string (top nav fallback) and `TABBAR_HTML` string (bottom tab bar) to match HAML. Update `getCurrentTab()` if adding/renaming tabs.

**Step 3: Bump version** — Increment the query param version in HAML's `<link>` and `<script>` tags:
```bash
sed -i 's|dada-nav.css?v=[0-9]*|dada-nav.css?v=NEW|;s|dada-nav.js?v=[0-9]*|dada-nav.js?v=NEW|' /root/dada-universe/services/mastodon/application.html.haml
```

**Step 4: Restart Mastodon**
```bash
cd /root/dada-universe && docker compose restart mastodon-web
```

**Step 5 (if adding new pages): Update Caddy routes**
```bash
# Add new Caddy route if a new page was created
sudo caddy reload --config /etc/caddy/Caddyfile
```

**Step 6: Verify**
```bash
docker ps --filter name=mastodon-web --format '{{.Names}} {{.Status}}'
curl -s https://privseai.com/api/v1/instance | head -3
```

### Pitfall — JS string patching corrupts easily (HEISENBUG)

The `patch` tool's `replace_all=true` on JS string literals with escaped double-quotes (`\\\"`) produces incorrect escaping (triple backslashes `\\\\\\\"`) every time. Even single-occurrence `patch` calls on JS files can mysteriously find "4 matches" due to Unicode/escape normalization mismatches between the file's stored content and the patch tool's text matching. **When the patch fails with "Found N matches" on a JS file, do NOT retry the patch — switch immediately to `write_file` with the complete file content.** It is always faster and guarantees correct escaping. After rewriting, verify with `grep '\\\\\\' dada-nav.js` to catch bad escapes.

### Pitfall — Restart the web container after editing

The HAML template is cached by Rails in production. After editing the HAML:
```bash
cd /root/dada-universe && docker compose restart mastodon-web
```
Use `restart` (not `up -d`) unless you added a new volume mount — then use `up -d --force-recreate`.

### Pitfall — 502 Bad Gateway after restart

Cloudflare returns 502 while Puma is still booting (30s). Wait 20-30s and refresh. Do NOT restart again during this period.

### Pitfall — Both CSS/JS file locations must be synced

After editing `dada-nav.js` or `dada-nav.css` in the services directory, copy to the Caddy-served location:
```bash
cp /root/dada-universe/services/mastodon/dada-nav.js /var/www/dada-nav/dada-nav.js
cp /root/dada-universe/services/mastodon/dada-nav.css /var/www/dada-nav/dada-nav.css
```
The Caddy routes at `/dada-nav.css` and `/dada-nav.js` serve from `/var/www/dada-nav/`, NOT from the services directory. If you only edit the services directory version, the served files are stale.

## Top Nav Bar — Removed then Restored (June 3, 2026)

The top DADA navigation bar (`#dada-nav`) was removed from Mastodon, then **restored the same day** per user request.

**Timeline:**
1. User asked "상단 메뉴 dada top 제거" (remove top menu)
2. I removed the top nav from HAML and JS — and **incorrectly assumed** they also wanted the 송금 tab removed
3. User said "안돼" (no) — did NOT want 송금 tab removed
4. Restored both the 송금 tab AND the top nav bar

**Lesson: When the user says "remove X", remove ONLY X. Do NOT remove related elements (other tabs, links) unless explicitly asked.** Removing extra items beyond what was requested causes frustration and unnecessary rework.

### Final state after restoration
Both `#dada-nav` (top) and `#dada-tabbar` (bottom) are present in HAML and JS. The NAV_HTML variable was restored. All injection/restoration logic was returned to its original state. Cache buster bumped to v45.

### Removal & restoration procedure (for future reference)
1. Edit HAML: delete or restore the `.dada-nav` block (found after `<body>` tag, before `<%= yield %>`)
2. Edit JS: delete or restore the `NAV_HTML` variable
3. Update injection logic in `injectNav()`, MutationObserver, and setInterval
4. If removing tabs: clean up `getCurrentTab()` host references — but ONLY for the specific tab the user named
5. Bump `?v=N` in HAML and restart mastodon-web container

## Tab Bar Anatomy (하단 탭 Live, June 2026)

The tab bar has 6 items, defined in both HAML (`#dada-tabbar` at `/root/dada-universe/services/mastodon/application.html.haml`) and the menu data file (`sec-bottom` in `/var/www/privseai/menu/index.html`):

| # | data-tab | Icon | Label | URL |
|---|----------|------|-------|-----|
| 8 | live | 📺 | Live | `https://live.privseai.com` |
| 9 | app | 🤖 | DADA BOT | `https://app.privseai.com` |
| 10 | shopping | 🛒 | 쇼핑 | `https://api.privseai.com/#/shopping` |
| 11 | loops | 📱 | 숏츠 | `https://loops.privseai.com` |
| 12 | pay | 💸 | 송금 | `https://pay.privseai.com` |
| 13 | puter | 🚀 | Puter | `https://puter.muhantube.com/auto` |

**Note:** Item #12 (송금 💸 → `pay.privseai.com`) was **initially removed** on June 3, 2026 because pay.privseai.com had no Caddy backend (returned 525 SSL error). The user rejected the removal and requested the tab be restored. A minimal DADA Pay wallet page was created and served via Caddy.
```caddy
pay.privseai.com {
    tls admin@privseai.com
    handle_path /api/* {
        reverse_proxy localhost:8000
    }
    handle {
        root * /var/www/pay
        file_server
    }
}
```
The wallet page communicates with the DADA-AI API (wallet/info, wallet/balance, wallet/send, payment/history). If the user wants a full payment UI, build the Flutter app at `/root/dada-payment-ui/` and serve the built output.

HAML source:
```haml
%nav#dada-tabbar.dada-tabbar{ role: "navigation", aria-label: "DADA Universe" }
  %a.dada-tab-item{ href: "https://live.privseai.com", "data-tab": "live" }
    %span.dada-tab-icon 📺
    %span.dada-tab-label Live
  %a.dada-tab-item{ href: "https://app.privseai.com", "data-tab": "app" }
    %span.dada-tab-icon 🤖
    %span.dada-tab-label DADA BOT
  %a.dada-tab-item{ href: "https://api.privseai.com/#/shopping", "data-tab": "shopping" }
    %span.dada-tab-icon 🛒
    %span.dada-tab-label 쇼핑
  %a.dada-tab-item{ href: "https://loops.privseai.com", "data-tab": "loops" }
    %span.dada-tab-icon 📱
    %span.dada-tab-label 숏츠
  %a.dada-tab-item{ href: "https://puter.muhantube.com/auto", "data-tab": "puter" }
    %span.dada-tab-icon 🚀
    %span.dada-tab-label Puter
```

**Previous tab bar (replaced June 2026):** Had 5 items (🐘 홈, 📱 숏츠, 🛒 쇼핑, 💬 Chat, 🔍 탐색). These were the original/default DADA navigation tabs. The user replaced them completely with 마스토돈 메뉴 7-12. Any old references to these 5 tabs should be ignored.

## CSS File: `/root/mastodon/custom/public/dada-nav.css`

- Tab bar styling (`.dada-tabbar`, `.dada-tab-item`, `.dada-tab-icon`, `.dada-tab-label`)
- Sticky positioning at bottom with backdrop blur
- Active tab indicator (`.dada-tab-active::after`)
- Mastodon UI overrides (hide `.ui__navigation-bar`, etc.)
- Top nav styling — link colors, hover effects
- **No longer hiding on desktop** (media query removed per user request)

## Active Tab Logic

`getCurrentTab()` in `dada-nav.js` (at `/var/www/dada-nav/dada-nav.js`) determines which tab is active:

```javascript
function getCurrentTab() {
    var host = window.location.hostname;
    var path = window.location.pathname;
    if (host === "privseai.com" || host === "www.privseai.com") {
      if (path === "/" || path === "" || path.startsWith("/@") || path.startsWith("/users/")) return "home";
      if (path.startsWith("/explore")) return "explore";
      if (path === "/menu" || path.startsWith("/menu")) return "explore";
      return "home";
    }
    if (host === "loops.privseai.com") return "loops";
    if (host === "live.privseai.com") return "live";
    if (host === "pics.privseai.com") return "pics";
    if (host === "fan.privseai.com") return "fan";
    if (host === "pay.privseai.com") return "pay";
    if (host === "api.privseai.com") {
      if (path.includes("shopping")) return "shopping";
      return "home";
    }
    if (host === "chat.privseai.com") return "chat";
    return "home";
}
```

**Note:** `pay.privseai.com` maps to the "pay" tab for the DADA Pay wallet page, via Caddy reverse proxy at `/var/www/pay/index.html`.

## setInterval Performance (CRITICAL)
## Dynamic Fetch Architecture (v10+)

The injector no longer ships hardcoded HTML. On load and every 30s it fetches `https://privseai.com/menu`, parses the OL items from the Top Nav and Bottom Tab sections, and injects them into the DOM via `innerHTML`.

```javascript
var MENU_URL = "https://privseai.com/menu";

function parseMenuHTML(html) {
  var doc = new DOMParser().parseFromString(html, "text/html");
  // Extracts .sec-top → next OL, .sec-bottom → next OL
}

function updateNav(menu) {
  // Replaces content of #dada-nav .dada-nav-links (top nav)
  // Replaces content of #dada-tabbar (bottom tab bar)
  // Calls setActiveTab()
}

function load() {
  fetch(MENU_URL, { cache: "no-cache" })
    .then(r => r.text())
    .then(html => { updateNav(parseMenuHTML(html)); })
    .catch(() => {});
}

// SPA navigation hooking
history.pushState = function() { /* native call */ setTimeout(load, 50); };
history.replaceState = function() { /* native call */ setTimeout(refresh, 50); };
window.addEventListener("popstate", () => setTimeout(load, 50));

// Periodic refresh every 30s
setInterval(() => { cleanup(); refresh(); load(); }, 30000);
```

### ⚠️ Menu page structure is the contract

The menu page at `privseai.com/menu` MUST keep these two OL structures intact, or the injection breaks:

- `.sec-top` section → immediately followed by an `<ol>` → each `<li>` has `.label` and `.url`
- `.sec-bottom` section → same structure

If you rename or restructure these sections, you MUST update the JS `parseMenuHTML` selectors accordingly.

## Tab Bar Duplication (HAML + JS both render it)

The HAML template (`application.html.haml`) renders BOTH the top nav and bottom tab bar server-side on every page load. The JS injector (`dada-nav.js`) also includes `TABBAR_HTML` and injects it if `document.getElementById("dada-tabbar")` is missing.

**Problem:** If the HAML renders the tab bar and then the JS also renders it (e.g., page load timing causes the JS to run before the HAML-rendered tab bar is in the DOM), the user sees TWO overlapping tab bars at the bottom.

**Current mitigation:** The JS checks `if (!document.getElementById("dada-tabbar"))` before injecting — this works 99% of the time. But the race condition exists because:
1. HAML renders the tab bar server-side
2. React SPA hydrates and may temporarily reset parts of the DOM
3. The 30ms interval (or MutationObserver) catches the reset and re-injects

**If you ever see two tab bars:** Set the CSS `.dada-tabbar { display: none !important; }` on the HAML-rendered one by giving it a separate class, or remove the tab bar from the HAML entirely and rely solely on the JS injector.
## References
- `references/custom-domain-deployment.md` — Deploying the DADA Universe shell on a custom domain root: menu.js pathname constraint, inline renderer fix, no-redirect pattern, Caddy config.
- `references/puter-add.md` — Puter.js auto-add page for DADA services: how the privseai.com/puter-add page works, the 11 services registered, and how to modify the list.
- `references/loops-embed-player.md` — Loops SSR video player setup, S3/MinIO storage, controller logic, thumbnail path fix for Mastodon twitter:player embeds.
- `references/loops-vue-nav.md` — Loops Vue SPA navigation: TikTok-style sidebar, mobile bottom nav, Adding external links (찍고팔고 → k-store), Build + deploy flow (Vite build + Docker volume mount), pitfalls (two-sidebar problem, missing npm packages).
- `references/deployment-verification.md` — Deployment verification checklist.
- `references/menu-dashboard.md` — Menu dashboard page at privseai.com/menu: location, structure, and the unified 1-30 numbering of Mastodon + DADA App menus.
- `references/dada-pay-wallet-page.md` — DADA Pay wallet page at pay.privseai.com: Caddy config, API endpoints, background.

## Pitfalls

- **social.privseai.com ALSO needs static file routes for ALL injected assets**: The Caddyfile is split. `/dada-nav.js`, `/dada-nav.css`, `/device-id.js`, and `/device-auth*` routes are in the `privseai.com` block but the `social.privseai.com` block (imported from `/etc/caddy/Caddyfile.mastodon`) is a SEPARATE site block. If the user visits `social.privseai.com/@dada`, the browser requests these assets from `social.privseai.com`, NOT `privseai.com`. **Every static asset added to privseai.com must also be added to Caddyfile.mastodon.** Missing routes cause 404 → assets never load → features silently break. This is the #1 cause of "메뉴 사라짐" (menu disappearing) and "device-id.js 안 로드됨" on the social subdomain. Fix:
  ```bash
  # Add these to /etc/caddy/Caddyfile.mastodon inside the social.privseai.com block
  handle /dada-nav.css {
      root * /var/www/dada-nav
      file_server
  }
  handle /dada-nav.js {
      root * /var/www/dada-nav
      file_server
  }
  ```
  Then: `caddy fmt --overwrite /etc/caddy/Caddyfile.mastodon && systemctl reload caddy`
  Verify: `curl -sI https://social.privseai.com/dada-nav.js` → HTTP 200 AND `curl -sI https://social.privseai.com/device-id.js` → HTTP 200 (NOT Mastodon HTML)

  **⚠️ WARNING — sed editing Caddyfile.mastodon is error-prone:** The `sed -i` multi-line insert can merge adjacent comments and break the file structure. When adding multiple handle blocks, always write the complete Caddyfile.mastodon with `python3 -c` or `tee` instead of sed. After any sed edit, verify the file structure with `grep -n 'handle /' /etc/caddy/Caddyfile.mastodon` — every handle must have a matching opening/closing brace pair. If the file is corrupted, Caddy will still validate (the corrupted lines become orphaned directives) but the site block breaks silently.

- **"메뉴 사라짐" diagnosis flow**: When the user says menus disappeared:
  1. First check: `curl -sI https://social.privseai.com/dada-nav.js` — does it return 200 or Mastodon 404?
  2. Second check: `curl -sI https://privseai.com/dada-nav.js` — does the main domain serve it?
  3. If social.privseai.com returns 404 but privseai.com works → missing route in `Caddyfile.mastodon` (see pitfall above)
  4. If both return 200 → browser cache issue. Check `?v=` param in HAML and tell user Ctrl+F5.
  5. If the JS loads but nav is still invisible → menu page HTML structure mismatch. Check the `.sec-top` / `.sec-bottom` selectors match the current menu page HTML.

- **Caddyfile.mastodon is a separate file, not inline**: The `social.privseai.com` definition lives in `/etc/caddy/Caddyfile.mastodon`, imported via `import Caddyfile.mastodon` in the main Caddyfile. Edits to `Caddyfile.mastodon` do NOT affect `privseai.com` and vice versa. After editing it, run `caddy fmt --overwrite /etc/caddy/Caddyfile.mastodon` (NOT the main Caddyfile) then `systemctl reload caddy`.

- **All edits are LOCAL on 225 server**: Mastodon runs locally under `/root/dada-universe/` Docker Compose. The HAML is at `/root/dada-universe/services/mastodon/application.html.haml`. Do NOT SSH to 110 for nav edits.
- **Caddy static routes must come before Mastodon catch-all**: `/dada-nav.css`, `/dada-nav.js`, `/menu*`, `/upload*`, and any other static routes MUST be defined BEFORE the `@mastodon_web` catch-all in the Caddyfile privseai.com block. Otherwise `/*` sends everything to Mastodon and static files return 404.
- **Adding new static paths to Caddy** (e.g., `/upload*`, `/assets/*`): Follow the same pattern as `/menu*` — add `handle_path /upload* { root * /var/www/html/upload file_server }` before the Mastodon catch-all. Then `caddy fmt --overwrite /etc/caddy/Caddyfile && systemctl reload caddy`. Always verify: `curl -sI https://privseai.com/<path>/ | head -1` should return 200, not 404/Mastodon.
- **PHP processing on Caddy**: If the new path serves PHP files, add `php_fastcgi unix//var/run/php/php8.3-fpm.sock` inside the handle block, BEFORE `file_server`. Check PHP-FPM is running first: `systemctl status php*-fpm`. Verify PHP processing by hitting a PHP endpoint: `curl -s https://privseai.com/<path>/server.php | head -3` — should return JSON, not raw PHP code.
- **Menu page must be synced in the right order**: Edit the menu page LAST, after nav bar changes are confirmed working. NEVER start with the menu page and work backwards — that's how sections get lost. Verify: browse `https://privseai.com/menu/` and check all 5 sections are present.
- **Browser cache makes nav changes invisible**: After CSS/JS changes, users with cached assets see the old nav even after restart. Tell the user to `Ctrl+F5` or `Cmd+Shift+R` hard refresh. The `?v=N` version param in HAML helps but the old CSS/JS may be cached at the CDN layer (Cloudflare) for up to 24h. Use `curl -sI https://privseai.com/dada-nav.js | grep -i cache` to check Cloudflare cache status.
- **Menu page structure must match nav bar exactly**: The menu page has THREE sections — Top Nav, Bottom Tab, and All Services. The Top Nav and Bottom Tab items must be an exact mirror of `dad-nav.js` `NAV_HTML` and `TABBAR_HTML`. If a nav item is added/removed/reordered in the JS, the menu page must be updated in the same session.
- **Puter auto-login**: The `/auto/` path on `puter.muhantube.com` serves a landing page that auto-logs in as `dada/dada2024` and creates DADA shortcuts. Caddy route: `handle_path /auto*` before the Puter reverse_proxy.
- **Caddy subdomain imports go missing**: Each subdomain (chat.privseai.com, peertube.kbizhub.com, etc.) has its own Caddyfile snippet imported via `import /etc/caddy/Caddyfile.<name>` in the main `/etc/caddy/Caddyfile`. If a subdomain returns 525 (SSL handshake error), the first thing to check is whether the import line exists in the main Caddyfile. These imports can be accidentally removed during bulk Caddyfile edits. Fix: `grep 'Caddyfile\\\\.' /etc/caddy/Caddyfile` to list all imports, then add the missing one and `caddy reload`.

- **525 SSL diagnostic flow**: When a subdomain returns 525, the three-step check is: (1) `grep 'Caddyfile\\.<name>' /etc/caddy/Caddyfile` — is the import present? (2) `grep 'subdomain\\.com' /etc/caddy/Caddyfile` — is the site block present directly? (3) `curl -sI http://localhost:<port>` — is the backend container actually listening? Subdomain X returns 200 even without Caddy if the backend is up. This isolates Caddy config issues from backend issues.
- **🔴 Nav link returns 525 = missing Caddy subdomain. Fix immediately.** When a user reports "하단메뉴 XXX 링크 에러" (bottom menu link error), the #1 cause is a nav link pointing to a subdomain that has no Caddy entry. The link itself (in HAML/JS) may be perfectly correct, but the target domain returns 525 because Caddy doesn't know where to route it. Check with: `grep '<subdomain>\\\\.privseai\\\\.com' /etc/caddy/Caddyfile`. If absent, add the missing subdomain block. Common patterns:
  - **API backend missing**: `subdomain.privseai.com → reverse_proxy localhost:8000` (for wallet/payment APIs)
  - **App frontend missing**: `subdomain.privseai.com → reverse_proxy localhost:3001` (for web UIs)
  - **Redirect to existing**: `handle /* { redir https://existing.privseai.com/path 302 }` (if no dedicated backend exists)
  After adding, always: `caddy fmt --overwrite /etc/caddy/Caddyfile && caddy reload --config /etc/caddy/Caddyfile`. Verify: `curl -sI https://subdomain.privseai.com` should return 200/3xx, not 525.
  
  **⚠️ Critical nuance — verify the backend returns HTML, not raw JSON:** When adding a Caddy entry for a nav link, double-check what the backend actually serves. If you proxy to a JSON API endpoint (e.g., `reverse_proxy localhost:8000` for the DADA-AI server), the user sees raw JSON `{"status":"DADA-AI Hermes Server Running"}` in their browser instead of a web page — this looks broken even though Caddy is technically working. Fix: if no web UI exists for the service, replace the proxy with a 302 redirect:
  ```caddy
  subdomain.privseai.com {
      tls admin@privseai.com
      redir https://working.privseai.com/some-page 302
  }
  ```
  After changing from proxy to redirect, test with `curl -sI https://subdomain.privseai.com | grep -i location` (should show the 302 target).
  
  **If no backend exists and no suitable redirect target, remove the tab from the nav entirely.** Adding a Caddy entry that doesn't serve a real page just creates a new broken link. The correct fix sequence is: (1) check if a backend exists, (2) if yes → add Caddy route and verify it returns HTML, (3) if no → remove the tab from HAML + JS + menu page. Do NOT leave a dead link pointing to a redirect that itself breaks.

- **📱 User sends a screenshot with no text — use OCR to extract error:** When the user reports "에러" with a screenshot and the vision model can't process images (no vision capability or API error), use `tesseract` with Korean language pack to extract text. **This session proved OCR is essential** — the user sent a screenshot showing raw JSON `{"status":"DADA-AI Hermes Server Running"}` which was invisible without OCR:\n  ```bash\n  tesseract /root/.hermes/image_cache/img_*.jpg stdout -l kor+eng 2>/dev/null\n  ```\n  Typical mobile screenshots (590×1280, ~23KB JPEG) contain the browser URL bar, status bar, and the error page body. OCR can extract error messages, JSON responses, and URLs from the image. Install: `apt install tesseract-ocr tesseract-ocr-kor`. The `-l kor+eng` flag enables mixed Korean/English extraction — crucial for this user's screenshots which often contain Korean UI text alongside English error messages.

- **Puter Caddy config**: `puter.muhantube.com` lives in `/etc/caddy/Caddyfile.puter` imported by main Caddyfile. Uses `tls internal` (the muhantube.com cert only has `DNS:muhantube.com` SAN, not `puter.muhantube.com`). Requires `header_up Host puter.localhost` for Puter routing. Auto-login `/auto/` uses `handle_path /auto*` before the `handle` reverse_proxy block. Puter runs on port 4100. The separate `/etc/caddy/Caddyfile.muhantube` file should NOT be imported — it duplicates `muhantube.com` and causes "ambiguous site definition" error.
  ```
  # Puter — full web OS
  puter.muhantube.com {
      tls /etc/letsencrypt/live/muhantube.com/fullchain.pem /etc/letsencrypt/live/muhantube.com/privkey.pem
      reverse_proxy localhost:4100 {
          header_up Host puter.localhost
      }
      encode gzip zstd
  }
  ```
  Puter runs on port 4100 and requires `header_up Host puter.localhost` for proper routing.

- **Hash-routed SPAs need ordered host checks**: When a tab bar link points to a hash-routed SPA URL (e.g., `https://app.privseai.com/#/shopping` for Flutter), `getCurrentTab()` must check `hash` BEFORE `hostname`. The current implementation handles this correctly. Apply the same pattern for any future hash-routed tabs.

- **HAML is authoritative for top nav** — the JS injector's `NAV_HTML` is a fallback; the top nav renders server-side first

- **Menu page 홈 URLs must point to @dada directly, not root**: The menu page at `/var/www/privseai/menu/index.html` has THREE 홈 links (top nav #1 DADA logo, bottom tab #1 홈, mastodon menu #2 홈). ALL must use `privseai.com/@dada` — NOT `privseai.com`. Using root causes a 302 redirect round trip AND if the redirect ever breaks, the 홈 button silently stops working. Direct `@dada` links skip the redirect and render the feed immediately. After any menu edit, verify all 홈 urls contain `@dada`: `grep -n 'privseai.com</span>' /var/www/privseai/menu/index.html | grep -v '@dada'` — any output means a 홈 link is still pointing to root. Also verify `setActiveTab()` in `dada-nav.js` still matches after URL changes — the current logic checks `href.indexOf("://privseai.com") >= 0`, which matches both `privseai.com` and `privseai.com/@dada`, so the active tab highlight survives the change. But if the 홈 URL were ever changed to something without `privseai.com` in it (e.g., `https://app.privseai.com`), the home-tab detection would silently break and must be updated.

## 🔴 CRITICAL: Menu Page Rewrite Rule — Know Which Sections to Keep

**The menu page at `/var/www/privseai/menu/index.html` now has FOUR sections (restructured June 2026).** The old layout with DADA 앱 메뉴 (13-30) and All Services (20 items) was replaced when the user ordered "기본 메뉴항목 다 지우고 마스토돈 메뉴로 변경":

1. 📌 **상단 네비게이션 (1-6)** — 마스토돈 메뉴 top nav items (parsed by JS)
2. 📱 **하단 탭바 (7-12)** — 마스토돈 메뉴 bottom tab items (parsed by JS)
3. **마스토돈 메뉴 전체 (1-12)** — full reference list
4. 🌐 **마스토돈 메뉴 URL (1-12)** — URL dashboard (replaced All Services)

**Previous sections removed:** DADA 앱 메뉴 (13-30) — Flutter internal nav → removed when menu was unified under 마스토돈 메뉴. All Services (20 items) → replaced with 마스토돈 메뉴 URL section.

**If user says "다시 잘해봐 빠진게 많아":** That previous correction is NOT about this restructure. The old correction was about an earlier accidental removal. The June 2026 restructure was deliberate. But if they want DADA 앱 메뉴 back, ask them to confirm.

### Syncing Flow (Updated — Split Architecture)

**Three files control the nav, now with split top/bottom sections:**

| File | Top Nav (1-7) | Bottom Tab (8-13) |
|------|--------------|-------------------|
| `application.html.haml` | `.dada-nav-links` | `#dada-tabbar` |
| `menu/index.html` sec-top | ✅ source for JS | — |
| `menu/index.html` sec-bottom | — | ✅ source for JS |
| `menu/index.html` sec-masto | documentation | documentation |

**Direction A — Replace sec-masto with actual displayed nav:**
1. Read HAML → extract `.dada-nav-links` items (1-7) + `#dada-tabbar` items (8-13)
2. Replace sec-masto section in menu file with combined full 1-13 list
3. Ensure sec-top = .dada-nav-links and sec-bottom = #dada-tabbar
4. No Caddy/Docker restart needed for menu-only changes

**Direction B — Make actual nav show 마스토돈 메뉴 items:**
1. Take the 마스토돈 메뉴 items
2. Put 1-7 into sec-top (menu file) and .dada-nav-links (HAML)
3. Put 8-13 into sec-bottom (menu file) and #dada-tabbar (HAML)
4. Verify at privseai.com/@dada

**Three-way sync check:**
- sec-top = .dada-nav-links = 1-7 ✅
- sec-bottom = #dada-tabbar = 8-13 ✅  
- All 홈 links = `privseai.com/@dada` (not bare `privseai.com`) ✅

## Menu Dashboard Page

The DADA menu overview is served as a static HTML page at **https://privseai.com/menu**.

**Location:** `/var/www/privseai/menu/index.html`
**Caddy route:** `handle_path /menu*` → `/var/www/privseai/menu`

The page shows the mastodon menu system with these sections:

1. **📌 상단 네비게이션 (1-6)** — 마스토돈 메뉴 items 1-6 (DADA, 홈, TV, 비디오, Apps, 다링크)
2. **📱 하단 탭바 (7-12)** — 마스토돈 메뉴 items 7-12 (Live, DADA BOT, 쇼핑, 숏츠, 송금, Puter)
3. **마스토돈 메뉴 전체 (1-11)** — full list for reference
4. **🌐 마스토돈 메뉴 URL (1-11)** — URL reference dashboard (replaced the old All Services 20-item list in June 2026)

**Section removed:** DADA 앱 메뉴 (13-30) — the Flutter app internal nav section was removed when the menu was restructured to focus exclusively on the 마스토돈 메뉴 system.

**Current 마스토돈 메뉴 (1-6→6+6) as of June 6, 2026 — STAR added between 비디오 and Apps:**

**Top nav (1-7):**\n| # | Label | URL |\n|---|-------|-----|\n| 1 | DADA (logo) | `privseai.com/@dada` |\n| 2 | 홈 | `privseai.com/@dada` |\n| 3 | TV | `nspotv1.com/tv/broadcast` |\n| 4 | 비디오 | `peertube.kbizhub.com` |\n| 5 | Apps | `app.privseai.com` |\n| 7 | 다링크 | `jusomoa.site` |

Bottom tab (7-12):\n| # | Label | URL |\n|---|-------|-----|\n| 7 | 📺 Live | `live.privseai.com` |\n| 8 | 🤖 DADA BOT | `app.privseai.com` |\n| 9 | 🛒 쇼핑 | `api.privseai.com/#/shopping` |\n| 10 | 📱 숏츠 | `loops.privseai.com` |\n| 11 | 💸 송금 | `pay.privseai.com` |\n| 12 | 🚀 Puter | `puter.muhantube.com/auto` |

**Restored:** 💸 송금 (`pay.privseai.com`) — initially removed due to 525 error, restored per user request. Now serves a minimal DADA Pay wallet page (`/var/www/pay/index.html`) with Wallet API proxy. See Tab Bar Anatomy section for Caddy config.

**Workflow update:** Whenever nav items, links, labels, or numbering change, the menu dashboard page must be updated to match. The menu file now has 4 sections (not 5). All relate to the 마스토돈 메뉴 system.

### Four sections of the menu page (current):

1. **sec-top** = top nav items 1-6 (parsed by JS → .dada-nav-links)
2. **sec-bottom** = bottom tab items 7-12 (parsed by JS → #dada-tabbar)
3. **sec-masto** = full 1-12 reference (documentation only)
4. **URL section** = URL dashboard (documentation only)

> **Note:** The sec-masto and URL sections still show old data. When removing/adding items, ALL FOUR sections must be updated together with renumbering.

- **Always bump version** after tab bar or CSS changes (`?v=N+1`) — Mastodon aggressively caches static assets
- **Always restart mastodon-web-1** (via Docker) — HAML changes (including top nav) are only picked up after a full container restart
```bash
cd /root/dada-universe && docker compose restart mastodon-web
```
- **502 Bad Gateway after restart** — Cloudflare returns 502 while Puma is still booting. The container stays `health: starting` for ~30s (Puma preload + worker boot). Wait 15-20s and refresh. Do NOT restart again during this period — each restart resets the boot timer.
- **Container cycling on rapid restart** — If you restart the web container while it's still in `health: starting`, the old Puma shuts down, the new one starts, and the 502 window extends. When you see 502, wait 20s, check `docker ps | grep mastodon-web` for `healthy` status, then retry the page.
- **Haml syntax errors crash all pages** — Haml is whitespace-sensitive. A single indentation error in `application.html.haml` causes a 500 error on every server-rendered page. Always indent with exactly 2 spaces, no tabs.
- **Check Mastodon custom/public/** — the JS/CSS files must be synced to `/root/mastodon/custom/public/` when updating the tab bar
- The HAML tabbar and JS tabbar must have the **same data-tab values** for active highlighting to work across both
- If adding a new tab, update `getCurrentTab()` to handle its hostname/path
- **File ownership**: The HAML template and static files inside the container are owned by `root`. The container runs as `mastodon` user. Use `docker exec -u 0` (root) for `sed -i`, or edit the host-side files directly at `/root/mastodon/custom/`
- **Editing JS inside container**: If host bind mounts aren't set up, `docker exec -u 0 mastodon-web-1 sh -c "cat /tmp/file.js > /opt/mastodon/public/dada-nav.js"` works (write to /tmp via docker cp first, then root cat to overwrite). Then `chown mastodon:mastodon` the file.
- **Docker bind mount paths**: The container mounts these host paths:
  - `/root/mastodon/custom/views/layouts/application.html.haml` → container's HAML
  - `/root/mastodon/custom/public/dada-nav.js` → container's JS
  - `/root/mastodon/custom/public/dada-nav.css` → container's CSS
  Edit the host-side files directly — they sync to the container automatically.
