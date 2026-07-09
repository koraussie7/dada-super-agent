# Mastodon Layout Customization (Docker + Caddy)

Override the default Mastodon Rails layout to inject custom navigation, headers, or scripts — without rebuilding the Docker image.

## Architecture

```
Browser → Caddy (privseai.com)
   ├── /dada-nav.css → Caddy file_server → /var/www/dada-nav/dada-nav.css
   ├── /dada-nav.js  → Caddy file_server → /var/www/dada-nav/dada-nav.js
   ├── /videos/       → Caddy file_server → /var/www/dada-nav/videos/index.html (static gallery)
   ├── /s3/loops/*    → Caddy reverse_proxy → RustFS S3 (localhost:9000)
   └── /*             → Caddy reverse_proxy → Mastodon Rails (localhost:3000)
                         └── Mounted: custom/views/layouts/application.html.haml
                              └── Adds <link> to CSS + <script> to JS in <head>
```

## When to Use

- User wants a custom navigation bar on their Mastodon instance
- User wants to inject global CSS/JS into every Mastodon page
- User wants to integrate another platform's branding into Mastodon
- User wants a unified top nav across multiple self-hosted apps

## Step-by-Step

### 1. Get the Exact Layout from the Docker Image

Do NOT copy from local source — the Docker image version may differ:

```bash
docker run --rm ghcr.io/mastodon/mastodon:v4.5.10 \
  cat /mastodon/app/views/layouts/application.html.haml \
  > /root/mastodon/custom/views/layouts/application.html.haml
```

### 2. Add CSS/JS Tags

Add to `<head>` section (after `= yield :header_tags`):

```haml
    = yield :header_tags

    -# ── Custom Navigation ──
    %link{ rel: 'stylesheet', href: '/custom-nav.css' }/
    %script{ src: '/custom-nav.js', defer: true }

  %body{ class: body_classes }
```

### 3. Create Static Assets

Serve from a Caddy-accessible directory (e.g., `/var/www/custom-nav/`):

**CSS (custom-nav.css):** Must use class-based selectors only. Mastodon's production CSP has `style-src 'self' <domain> 'nonce-...'` with no `'unsafe-inline'`, so inline `style=""` attributes and `<style>` blocks are blocked. External same-origin stylesheets are allowed.

**JS (custom-nav.js):** Must be loaded as external script. Inline scripts are blocked — `script-src 'self' 'wasm-unsafe-eval'` with no `'unsafe-inline'`. External same-origin scripts via `<script src="..." defer>` are allowed.

### 4. Mount Layout via Docker Volumes

```yaml
services:
  web:
    volumes:
      - ./public/system:/mastodon/public/system
      - ./custom/views/layouts/application.html.haml:/mastodon/app/views/layouts/application.html.haml
```

**Important:** Do NOT mount CSS/JS into Mastodon's `public/` directory — Rails production mode has `public_file_server.enabled = false` and won't serve them. Always serve static assets via Caddy `file_server`.

### 5. Add Caddy Routes

```caddyfile
privseai.com {
    # Static assets for Mastodon layout override (must be BEFORE reverse_proxy handles)
    handle /custom-nav.css {
        root * /var/www/custom-nav
        file_server
    }
    handle /custom-nav.js {
        root * /var/www/custom-nav
        file_server
    }

    # Optional: S3 proxy for media/videos embedded in nav
    handle_path /s3/bucket/* {
        rewrite * /bucket{path}
        reverse_proxy http://127.0.0.1:9000
    }

    # SPA video gallery page
    redir /videos /videos/ 308
    handle_path /videos/* {
        root * /var/www/custom-nav/videos
        file_server
    }

    # Mastodon routes
    @web path /api/* /auth/* /settings/* ...
    handle @web { reverse_proxy http://127.0.0.1:3000 }
    @streaming path /api/v1/streaming/*
    handle @streaming { reverse_proxy http://127.0.0.1:4000 }
    handle { reverse_proxy http://127.0.0.1:3000 }
}
```

### 6. Restart Containers

```bash
cd /root/mastodon
docker compose up -d --force-recreate web
```

### 7. Verify

```bash
# Check the layout was mounted
docker exec mastodon-web-1 head -5 /mastodon/app/views/layouts/application.html.haml

# Check CSS/JS are served through Caddy
curl -sI https://privseai.com/custom-nav.css | head -3
curl -sI https://privseai.com/custom-nav.js | head -3

# Check page source for injected tags
curl -s https://privseai.com/ | grep "custom-nav"

# Verify CSP allows loading
curl -sI https://privseai.com/ | grep -i content-security-policy
```

## Site Restructuring: Root Content Without Login

When the Mastodon instance has 0 active users and shows "아직 유행하는 것이 없습니다" (nothing trending yet), you can replace the `privseai.com` root with meaningful static content so visitors see something without logging in.

### Strategy: Replace Root with Static Feed

Move Mastodon to a subpath (`/social/` or `/mastodon/`) and serve a posts/video feed at root:

```caddyfile
privseai.com {
    # Nav assets (served by Caddy, not Mastodon)
    handle /dada-nav.css { root * /var/www/dada-nav; file_server }
    handle /dada-nav.js  { root * /var/www/dada-nav; file_server }

    # Video gallery (TikTok-style)
    redir /videos /videos/ 308
    handle_path /videos/* {
        root * /var/www/dada-nav/videos
        file_server
    }

    # Posts feed (aagag.com) as separate path
    handle_path /posts/* {
        root * /var/www/dada-nav/posts
        file_server
    }
    redir /posts /posts/ 308

    # Mastodon under subpath for logged-in users
    handle_path /mastodon/* {
        reverse_proxy http://127.0.0.1:3000
    }

    # Mastodon API/static assets (needed for auth, packs, etc.)
    @web path /api/* /auth/* /settings/* /explore/* /public/* /about/* /terms/* /privacy/* /tags/* /embed/* /media_proxy/* /avatars/* /headers/* /emoji/* /assets/* /packs/* /system/* /web/* /oauth/*
    handle @web { reverse_proxy http://127.0.0.1:3000 }

    # Root → posts feed (no login required)
    handle {
        root * /var/www/dada-nav/posts
        file_server
    }
}
```

### WARNING: `handle_path` vs `redir` Ordering

`handle_path` always evaluates BEFORE `redir` in Caddy, even if `handle_path` appears physically after `redir` in the file. This means:

- ❌ `redir /social /posts/ 308` then `handle_path /social/* { ... }` → redirect does NOT fire, `handle_path` catches `/social`
- ✅ Direct approach: remove the redirect and make `handle_path` serve the target content directly, or use a completely different path

**When you must redirect a path that has a `handle_path`:**
- Use `redir` with a path that the `handle_path` doesn't match (e.g., `redir /social /posts/ 308` when `handle_path /social/*` doesn't match `/social` exactly — but it DOES match `/social` in practice)
- Better: just serve the content at the `handle_path` directly and update nav links

### Nav Link Updates

When restructuring, the `dada-nav.js` injected navigation must be updated:

```javascript
// Update links to match new site structure
var NAV_HTML =
  '<div class="dada-nav" id="dada-nav">' +
    '<a href="/" class="dada-nav-logo">DADA</a>' +
    '<div class="dada-nav-links">' +
      '<a href="/">🏠 홈</a>' +
      '<a href="/videos/">🎬 Videos</a>' +
      '<a href="/posts/">📝 게시물</a>' +
      '<a href="/mastodon/">🐘 소셜</a>' +
    '</div>' +
  '</div>';
```

**Key rule for nav links:** Use same-origin relative paths (`/videos/`, `/posts/`) so Mastodon session cookies pass through if the user logs in. Avoid cross-origin URLs like `https://app.privseai.com` for primary nav items.

### Static vs Mastodon-Injected Nav

- **Mastodon pages** (served via `reverse_proxy` to Rails): Injected automatically via the custom layout Haml file + `dada-nav.js`
- **Static pages** (served via `file_server`): Need their own `<header>` HTML — NOT injected by `dada-nav.js`. Add navigation directly to the static HTML template (e.g., the posts feed generator script or the TikTok video page).

### Pitfalls

| Symptom | Cause | Fix |
|---------|-------|-----|
| Root shows Mastodon login/explore | Caddy `handle` block proxying to Mastodon for `/` | Change root `handle` to serve static files instead of reverse_proxy |
| "아무것도 안나와" (nothing loads) | Mastodon has 0 users, explore page empty | Replace root with static posts/video feed |
| `/social/` shows Mastodon login page | Visitor not logged in, Mastodon requires auth | Make `/social/` serve the posts feed instead, move Mastodon to a less prominent path |
| Videos page served but nav says "Apps/API" | Old `dada-nav.js` links to removed paths | Update `dada-nav.js` with current nav structure |
| Redirect loop or 0-byte response with `handle_path` + `redir` | Both match the same path, `handle_path` wins and serves empty/null | Remove conflicting redirect; serve content at the `handle_path` directly |
| Mastodon links break under subpath | Mastodon generates absolute URLs (`/web/...`, `/settings/...`) | These MUST be proxied via `@web` handler at root level — cannot be served under subpath only |


| Symptom | Cause | Fix |
|---------|-------|-----|
| 500 error / blank page | Haml syntax error or missing helper method | Copy the EXACT layout from the Docker image, not local source |
| `undefined method 'html_attributes'` | Local source is newer than Docker image | Run the Docker image's layout: `docker run --rm <image> cat /mastodon/app/views/layouts/application.html.haml` |
| Nav files 404 in browser | Mounting to Mastodon `public/` but Rails doesn't serve static files | Serve via Caddy `file_server` instead |
| Inline styles blocked by CSP | CSP has `style-src 'self' ... 'nonce-...'` without `'unsafe-inline'` | Use external CSS `<link>`, not `<style>` tags or inline style attributes |
| Inline scripts blocked by CSP | CSP has `script-src 'self' ...` without `'unsafe-inline'` | Use external JS via `<script src="..." defer>`, not inline code |
| Nav disappears on page transitions | Mastodon React SPA re-renders body children | Add MutationObserver in JS to re-inject nav when it's removed from DOM |
| Layout changes not reflected | Rails caches templates in production | Run `docker compose up -d --force-recreate web` to clear cache |
| Per-session state (login) not shared | Nav is on Mastodon page, but external pages are different domains | Keep nav links same-origin (`/videos/` not `https://other.com/videos/`) for session cookies to pass through |
| **403 Forbidden / HostAuthorization blocked** | Mastodon Rails `ActionDispatch::HostAuthorization` blocks requests where Host header != `LOCAL_DOMAIN` or `WEB_DOMAIN` (e.g., accessing via `social.privseai.com` instead of `privseai.com`) | Add `ALTERNATE_DOMAINS=social.privseai.com` to `.env.production`, then **recreate** container: `docker compose up -d --no-deps web` (restart does NOT reload env_file) |
| **Haml `%style` renders HTML, not CSS** | Inside `%style{ nonce: ... }`, lines starting with `.classname` are interpreted as Haml divs (`<div class='classname'>`), not CSS | **Fix A:** Remove the inline `<style>` block entirely and put the CSS in the external `.css` file (served via Caddy file_server, CSP-safe). **Fix B:** Use the `:css` Haml filter at the TOP level (not nested inside `%style`): `:css\n  .class { ... }` (generates its own `<style>` tag but omits nonce — may violate CSP). **Fix C:** Serve CSS rules via `dada-nav.css` which is loaded as `<link>` and is always CSP-safe. |

## Auto-Posting External Content to Mastodon

To keep the Mastodon feed alive with fresh content from external sources (e.g., aagag.com), set up an automated posting pipeline.

### Architecture

```
aagag.com (source)
    ↓ (curl scrape every 2 min)
post-aagag-to-mastodon.py
    ↓ (Mastodon API)
@dada account on privseai.com
    ↓ (auto-fav + auto-boost by @koraussie)
Public local timeline
```

### Key Files

| File | Path | Purpose |
|------|------|---------|
| Posting script | `/root/scripts/post-aagag-to-mastodon.py` | Fetches aagag.com posts + downloads images → posts to Mastodon |
| State file | `/root/.aagag-posted.json` | Tracks already-posted URLs (keeps last 200) |
| Log file | `/var/log/aagag-mastodon.log` | Run history + status |
| Temp media | `/tmp/aagag-media/` | Downloaded images before upload |

### Script Behavior

- Fetches aagag.com homepage → parses `<a class="article" href="...">` pattern
- Extracts article text + images from `AAGAG_AA.content` JS variable
- Posts **2 new articles per run** to Mastodon via `POST /api/v1/statuses`
- Attaches **first image** from each article as media (via `POST /api/v1/media`)
- **Auto-favs & auto-boosts** each post using a second account token (boosts visibility)
- Truncates to 500 chars (Mastodon post limit configured in .env.production)
- Skips already-posted URLs (checked against `/root/.aagag-posted.json`)

### Access Tokens

The script needs two Bearer tokens stored in the source:
- `ACCESS_TOKEN` = koraussie account (for fav + boost)
- `DADA_TOKEN` = dada account (for posting)

Generate these from Mastodon settings: Preferences → Development → New Application → `read write follow` scopes → copy access token.

### Cron Setup

```bash
# System cron — every 2 minutes (NOT Hermes cron — raw script, no LLM needed)
(crontab -l 2>/dev/null; echo "*/2 * * * * cd /root && python3 /root/scripts/post-aagag-to-mastodon.py >> /var/log/aagag-mastodon.log 2>&1") | crontab -
```

### Verification

```bash
# Check log
tail -10 /var/log/aagag-mastodon.log

# Check posted state
python3 -c "import json; d=json.load(open('/root/.aagag-posted.json')); print(f'Posted: {len(d)} URLs')"

# Check Mastodon API for recent posts
curl -s -H "Host: privseai.com" "http://127.0.0.1/api/v1/timelines/public?local=true" | python3 -c "import sys,json; posts=json.load(sys.stdin); print(f'{len(posts)} public posts'); [print(f'  @{p[\"account\"][\"acct\"]}: {p[\"content\"][:60]}') for p in posts[:3]]"

# Check Sidekiq for delivery
docker logs mastodon-sidekiq-1 --tail 10 | grep -i mail
```

### Pitfalls

- **No cron job → no updates.** The script alone does nothing. Always verify cron is registered.
- **aagag.com HTML structure may change** — the regex pattern `r'<a\s+class="article[^"]*"\s+href="([^"]*)"[^>]*>.*?<span\s+class="title">(.*?)<span\s+class="btmlayer">'` is fragile. If the homepage layout changes, the script returns 0 posts and silently skips.
- **Rate limits**: 2 posts per 2 minutes = ~60 posts/hour. Stay under Mastodon's per-account rate limit (usually 300/day on small instances).
- **Media upload failures**: Large images or slow downloads may fail. The script logs the error and posts without media as fallback.
- **Max-toot chars**: Set via `MAX_TOOT_CHARS=500` in `.env.production`. Posts over the limit are truncated with `"..."`.
- **Token rotation**: Access tokens are static in the script source. If tokens are revoked, the script needs source update + docker restart.

## Caddy Rewrite for Mastodon Public Local Timeline

To make `privseai.com/` show the **public local timeline** (posts only, no login/signup screen), use Caddy's internal rewrite before proxying:

```caddyfile
privseai.com {
    # ... other handlers (dada-nav, videos, etc.) ...

    # Mastodon API and static assets
    @web path /api/* /auth/* /settings/* /explore/* /public/* /about/* /terms/* /privacy/* /tags/* /embed/* /media_proxy/* /avatars/* /headers/* /emoji/* /assets/* /packs/* /system/* /web/* /oauth/*
    handle @web {
        reverse_proxy http://127.0.0.1:3000
    }
    @streaming path /api/v1/streaming/*
    handle @streaming {
        reverse_proxy http://127.0.0.1:4000
    }

    # Root: Mastodon public local timeline (no login required)
    handle {
        rewrite * /public/local
        reverse_proxy http://127.0.0.1:3000
    }
}
```

**How it works:**
1. User visits `privseai.com/`
2. Caddy internally rewrites the path to `/public/local` (URL stays clean in browser)
3. Proxies to Mastodon Rails (port 3000) which renders the local timeline
4. Mastodon SPA JavaScript sees `/public/local` as the route and loads live local posts

**Why `/public/local`:**
- Shows only posts from local users (not federated)
- No login/registration wall — anonymous visitors see content immediately
- Works with Mastodon's SPA routing (the initial state JSON includes the route)

### Alternative: Remove Custom Nav from Mastodon

The DADA navigation is injected via Mastodon's custom layout at `/root/mastodon/custom/views/layouts/application.html.haml`. To remove it:

```haml
    # Remove these two lines from <head>:
    -# -# ── DADA Navigation ──
    -# %link{ rel: 'stylesheet', href: '/dada-nav.css' }/
    -# %script{ src: '/dada-nav.js', defer: true }
```

Then restart Mastodon web:
```bash
docker restart mastodon-web-1
```

To add it back, uncomment the lines and restart again.

### Pitfalls

- **Internal rewrite keeps browser URL as `/`**, but Mastodon SPA sees `/public/local` as its route. Navigation within the SPA (clicking a post) changes the browser URL to `privseai.com/@user/123` — this works because Caddy's `@web` handler catches those paths.
- **No-cache headers essential**: Without `Cache-Control: no-cache`, Cloudflare caches the initial page response and returns stale content for hours:
  ```caddyfile
  header {
      Cache-Control "no-store, no-cache, must-revalidate, proxy-revalidate, max-age=0"
      Pragma "no-cache"
      Expires "0"
  }
  ```
- **Cloudflare multi-zone**: `privseai.com` may have its **own Cloudflare zone** separate from other domains (e.g., `ontvkorea.com`). Always purge cache on the CORRECT zone:
  ```bash
  # List zones to find the right one
  curl -s "https://api.cloudflare.com/client/v4/zones?name=privseai.com" ...
  # Purge the correct zone
  curl -s -X POST "https://api.cloudflare.com/client/v4/zones/$ZONE_ID/purge_cache" ...
  ```
- **The `handle` block with `rewrite` must come AFTER the `@web` handle block** in Caddyfile ordering. Caddy evaluates `handle` blocks in order — if the root handler comes first, `/public/local` would be caught by it instead of the `@web` handler.
