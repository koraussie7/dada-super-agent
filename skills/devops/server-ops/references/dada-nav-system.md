# DADA Navigation System (Dynamic Fetch Architecture)

## Architecture Overview

```
privseai.com/menu  (HTML source of truth — 3 sections)
       │
       ▼  fetch() every 30s
dada-nav.js v10  (client-side injector)
       │
       ├── .sec-top OL → Top Nav Bar (#dada-nav .dada-nav-links)
       └── .sec-bottom OL → Bottom Tab Bar (#dada-tabbar)
```

The menu page (`privseai.com/menu`) is the **single source of truth** for JS. The HAML template provides the initial render (server fallback before JS runs).

## Menu File Structure (`/var/www/privseai/menu/index.html`)

The HTML file has three sections that JS parses:

```
sec-top (.sec-top + OL)  → Top Nav Bar  (마스토돈 메뉴 1-6)
sec-bottom (.sec-bottom + OL) → Bottom Tab Bar  (마스토돈 메뉴 7-12)
sec-masto (.sec-masto + OL) → Documentation only (not used by JS)
```

### Section Split Convention

| Section | Items | Nav Position | Used By |
|---------|-------|-------------|---------|
| `sec-top` | 1-6 | Top Nav Bar | JS fetch + HAML .dada-nav-links |
| `sec-bottom` | 7-12 | Bottom Tab Bar | JS fetch + HAML #dada-tabbar |
| `sec-masto` | 1-12 | (documentation) | privseai.com/menu page only |

### Item Format

```html
<li>
  <span class="num">1</span>
  <span class="label">🏠 홈</span>
  <span class="url">privseai.com/@dada</span>
</li>
```

The JS parses `.label` text (includes emoji) and `.url` text → builds `<a>` tags.

## Synchronization Workflow (after ANY nav change)

**Three files must be kept in sync:**

| File | Location | Sync Action |
|------|----------|-------------|
| Menu data | `/var/www/privseai/menu/index.html` | Edit sec-top + sec-bottom items |
| HAML template | `/root/dada-universe/services/mastodon/application.html.haml` | Edit .dada-nav-links + #dada-tabbar |
| dad-nav.js | `/var/www/dada-nav/dada-nav.js` | Only if URL logic changes (not menu items) |

### Step-by-step

1. **Edit menu data** — Update sec-top (items 1-6) and sec-bottom (items 7-12) in `/var/www/privseai/menu/index.html`
2. **Edit HAML** — Update `.dada-nav-links` (top, 1-6) and `#dada-tabbar` (bottom, 7-12) in `/root/dada-universe/services/mastodon/application.html.haml`
3. **Edit sec-masto** — Update the documentation section to match (same items)
4. **No restart needed** — HAML is a bind mount (`:ro`), changes visible immediately. Menu data is fetched fresh by JS.

### What Happens on Page Load

```
1. User visits privseai.com/@dada
2. Mastodon Rails renders HAML → initial nav with .dada-nav-links (1-6) + #dada-tabbar (7-12)
3. dad-nav.js loads (defer) → fetches privseai.com/menu
4. JS parses sec-top / sec-bottom → replaces nav HTML via innerHTML
5. Every 30s: JS re-fetches and re-applies (keeps nav current without page reload)
```

## Key Files

| File | Location | Role |
|------|----------|------|
| Menu HTML | `/var/www/privseai/menu/index.html` | Source of truth |
| dad-nav.js | `/var/www/dada-nav/dada-nav.js` | Client injector |
| dad-nav.css | `/var/www/dada-nav/dada-nav.css` | Styling |
| HAML template | `/root/dada-universe/services/mastodon/application.html.haml` | Server fallback |
| Caddyfile | `/etc/caddy/Caddyfile` | Routes for /dada-nav.js, /dada-nav.css, /menu* |

## Caddy Routes (in main Caddyfile + Caddyfile.mastodon)

```caddyfile
handle /dada-nav.css { root * /var/www/dada-nav; file_server }
handle /dada-nav.js  { root * /var/www/dada-nav; file_server }
handle_path /menu*   { root * /var/www/privseai/menu; file_server }
```

BOTH `privseai.com` (Caddyfile) AND `social.privseai.com` (Caddyfile.mastodon) need these routes.

## HAML Cache Buster

```haml
%link{ rel: "stylesheet", href: "/dada-nav.css?v=N" }/
%script{ src: "/dada-nav.js?v=N", defer: true }
```

Always bump `?v=N` on JS/CSS changes. Without this, browsers serve old cached versions.

## Mastodon Docker

- Stack: `/root/dada-universe/`, web container `dada-universe-mastodon-web-1` (port 3000)
- HAML mount: `/root/dada-universe/services/mastodon/application.html.haml` → `/opt/mastodon/app/views/layouts/application.html.haml`
- Mount type: `bind:ro` — changes take effect immediately, NO container restart needed

## Pitfalls

1. **Three-way sync required** — Changing only the menu file means the HAML initial render still shows old items. Changing only the HAML means the JS fetch overrides it after 30s. Always edit BOTH.
2. **outerHTML breaks React** — Always innerHTML when updating within React page. dad-nav.js v10 uses innerHTML.
3. **Cache busting** — BOTH browser AND server cache old versions. Bump `?v=N` on JS/CSS changes.
4. **Caddy route order** — `/dada-nav.js`, `/dada-nav.css`, `/menu*` routes must come BEFORE catch-all `handle { reverse_proxy }` or the proxy catches them first.
5. **Caddyfile.mastodon** (social.privseai.com) is a SEPARATE Caddyfile from the main one. Routes must be added to BOTH.
6. **Menu page is single source for JS** — Edit the menu HTML file, NOT the `updateNav()` function in dad-nav.js for menu item changes. The JS just reflects what the menu file contains.
7. **Cookie vs localStorage** — Cross-subdomain cookie (`domain=.privseai.com`) persists across subdomains but may not work in private/incognito mode where localStorage is cleared on window close.
