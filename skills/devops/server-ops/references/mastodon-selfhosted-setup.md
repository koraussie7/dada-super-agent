# Mastodon Self-Hosted Setup (privseai.com)

## Architecture

- **Docker Compose**: `/root/mastodon/docker-compose.yml`
- **Data**: PostgreSQL (`postgres14/`) + Redis (`redis/`) + uploads (`public/system/`)
- **Caddy reverse proxy**: `Caddyfile.mastodon` at `/etc/caddy/Caddyfile.mastodon`
- **SMTP relay**: Host Postfix at `172.25.0.1:587` (no auth — `SMTP_AUTH_METHOD=none`)
- **Cloudflare**: `privseai.com` has its OWN zone (ID: `becd687e88dcf8b61036c0b07895eec2`), NOT under ontvkorea.com zone. Always purge cache on the correct zone.

## Caddy Config for Public Timeline (No Login)

Show Mastodon's public local timeline at root `/` without requiring login:

```caddy
privseai.com {
    tls admin@privseai.com

    # App API/asset paths first
    @web path /api/* /auth/* /public/* /assets/* /packs/* /system/* /web/* /oauth/*
    handle @web {
        reverse_proxy http://127.0.0.1:3000
    }
    @streaming path /api/v1/streaming/*
    handle @streaming {
        reverse_proxy http://127.0.0.1:4000
    }

    # Root: show public local timeline
    handle {
        rewrite * /public/local
        reverse_proxy http://127.0.0.1:3000
    }

    # Anti-cache headers for Cloudflare
    header {
        Cache-Control "no-store, no-cache, must-revalidate, proxy-revalidate, max-age=0"
        Pragma "no-cache"
        Expires "0"
    }
}
```

**Pitfall**: The Caddy `rewrite` changes the path internally (browser URL stays at `/`). The Mastodon SPA then reads the internal path `/public/local` and renders the local timeline. This works for initial load but some SPA navigation may not behave as expected — the user may get a 404 if the router resets to the browser URL.

## Custom Views (DADA Nav Injection)

Mastodon supports overriding layout templates via Docker volume mounts. In `docker-compose.yml`:

```yaml
web:
  volumes:
    - ./custom/views/layouts/application.html.haml:/mastodon/app/views/layouts/application.html.haml
    - ./custom/public/dada-nav.css:/mastodon/public/dada-nav.css
    - ./custom/public/dada-nav.js:/mastodon/public/dada-nav.js
```

The custom `application.html.haml` can inject CSS/JS:

```haml
-# ── DADA Navigation ──
%link{ rel: 'stylesheet', href: '/dada-nav.css' }/
%script{ src: '/dada-nav.js', defer: true }
```

### 🔴 Dual-Layer Architecture: HAML + JS Must Stay in Sync

| Layer | File | Purpose |
|-------|------|---------|
| **HAML** | `custom/views/layouts/application.html.haml` | Server-rendered nav — visible on initial page load, before JavaScript executes |
| **JS** | `custom/public/dada-nav.js` | Client-side injector — re-creates nav via DOM manipulation; includes MutationObserver + 30s interval that re-injects nav |

**Critical rule:** Update BOTH files when changing nav items. If they diverge, the JS layer overwrites the HAML layer within milliseconds, creating a flash of wrong content.

**Current nav structure (2026-05-31):**
```haml
%nav#dada-nav.dada-nav{ role: "navigation", "aria-label": "DADA Navigation" }
  %a.dada-nav-logo{ href: "https://app.privseai.com" } DADA
  .dada-nav-links
    %a{ href: "https://nspotv1.com/tv/broadcast" } 📺 TV
    %a{ href: "https://peertube.kbizhub.com" } 🎬 Videos
    %a{ href: "https://jusomoa.site" } 🔗 다링크
    %a{ href: "https://chat.privseai.com" } 👤 내정보
```

**Bottom tab bar (current):**
```haml
%nav#dada-tabbar.dada-tabbar{ role: "navigation", "aria-label": "DADA Tab Bar" }
  %a.dada-tab-item{ href: "https://app.privseai.com", "data-tab": "apps" }
    %span.dada-tab-icon D
    %span.dada-tab-label DADA
  %a.dada-tab-item{ href: "https://api.privseai.com/#/shopping", "data-tab": "shopping" }
    %span.dada-tab-icon 🛒
    %span.dada-tab-label 쇼핑
  %a.dada-tab-item{ href: "https://loops.privseai.com", "data-tab": "loops" }
    %span.dada-tab-icon 📱
    %span.dada-tab-label 숏츠
  %a.dada-tab-item{ href: "https://chat.privseai.com", "data-tab": "chat" }
    %span.dada-tab-icon 💬
    %span.dada-tab-label Chat
  %a.dada-tab-item{ href: "https://privseai.com/explore", "data-tab": "explore" }
    %span.dada-tab-icon 🔍
    %span.dada-tab-label 탐색
```

When changing nav items, bump `?v=N` in both `<link>` (CSS) and `<script>` (JS) tags, then `docker restart mastodon-web-1`. Verify with browser_console.

### Haml Template Pitfalls

**⚠️ Unbalanced Brackets from unquoted `#{}` interpolation:**

WRONG — causes `Haml::SyntaxError (Unbalanced brackets.)`:
```haml
%link{ rel: 'icon', sizes: #{size}x#{size}, href: frontend_asset_path(icons/favicon-#{size}x#{size}.png) }/
```

CORRECT — quote the strings containing `#{}`:
```haml
%link{ rel: 'icon', sizes: "#{size}x#{size}", href: frontend_asset_path("icons/favicon-#{size}x#{size}.png") }/
```

Rule: Inside `%tag{ RubyHash }`, any string containing `#{}` interpolation must be wrapped in `"` quotes. Unquoted text like `icons/favicon-` is parsed as an undefined Ruby variable reference, breaking bracket matching.

**⚠️ Hyphenated data attributes in Haml:**

WRONG — older Haml versions reject `'data-key':` string-key syntax:
```haml
%script{ defer: true, src: '...', 'data-website-id': 'uuid' }
```

CORRECT — use HTML-style `()` attribute syntax:
```haml
%script(defer src="https://umami.privseai.com/script.js" data-website-id="7d3644bc-...")
```

Or use raw HTML output:
```haml
!= '<script defer src="https://example.com/script.js" data-website-id="uuid"></script>'
```

### Injecting Umami Analytics into Mastodon

Add to `<head>` in `application.html.haml`:

```haml
-# ── Umami Analytics ──
%script(defer src="https://umami.privseai.com/script.js" data-website-id="generated-uuid-here")
```

Then `docker restart mastodon-web-1`. Verify with:
```bash
curl -sL -H "Host: privseai.com" http://127.0.0.1/ | grep "umami"
```

The `dada-nav.js` creates a navigation bar injected into `<body>`. It references Caddy-served static files:

```caddy
handle /dada-nav.css { root * /var/www/dada-nav; file_server }
handle /dada-nav.js { root * /var/www/dada-nav; file_server }
```

**To remove** the injected nav:
1. Edit `custom/views/layouts/application.html.haml` — comment out or remove the link/script tags
2. `docker restart mastodon-web-1`
3. Purge Cloudflare cache

**Pitfall**: `docker compose restart` does NOT reload volumes. Use `docker restart <container>` for file changes.

## SMTP Configuration

Mastodon sends confirmation/notification emails via SMTP. Connects to host Postfix:

```env
SMTP_SERVER=172.25.0.1
SMTP_PORT=587
SMTP_FROM_ADDRESS=mastodon@privseai.com
SMTP_AUTH_METHOD=none
```

Postfix on host must allow relaying from Docker network:

```ini
mynetworks = 127.0.0.0/8, 172.25.0.0/16, 172.24.0.0/16
```

**Pitfall**: If Postfix SPF records don't include the server IP, recipient mail servers may reject. Check: `dig TXT privseai.com | grep v=spf1`. If missing, add: `v=spf1 ip4:185.55.243.225 ~all`.

**Pitfall**: The `172.25.0.1` address is the Docker host gateway. It only works from within the `external_network` Docker network that the Mastodon containers use.

## Auto-Posting from External Sources (aagag.com → Mastodon)

Script at `/root/scripts/post-aagag-to-mastodon.py`:

1. Fetches aagag.com homepage HTML
2. Extracts article URLs and titles
3. For each new (unposted) article, fetches the full page content + images
4. Posts to Mastodon as `@dada` via API with media attachments
5. Auto-favs and auto-boosts with `@koraussie` for visibility
6. Tracks posted URLs in `/root/.aagag-posted.json` (last 200)

### Cron Job

Runs every 2 minutes:

```cron
*/2 * * * * cd /root && python3 /root/scripts/post-aagag-to-mastodon.py >> /var/log/aagag-mastodon.log 2>&1
```

### Script Pattern

```python
MASTODON_URL = "https://privseai.com"
ACCESS_TOKEN = "..."  # @koraussie token (for fav/boost)
DADA_TOKEN = "..."    # @dada token (for posting)

# Upload media first, then create status with media_ids[]
result = subprocess.run(["curl", "-s", "-X", "POST",
    f"{MASTODON_URL}/api/v1/media",
    "-H", f"Authorization: Bearer {DADA_TOKEN}",
    "-F", f"file=@{local_path};type={mime_type}"], ...)
media_id = json.loads(result.stdout).get('id')

# Post status with media
result = subprocess.run(["curl", "-s", "-X", "POST",
    f"{MASTODON_URL}/api/v1/statuses",
    "-H", f"Authorization: Bearer {DADA_TOKEN}",
    "--data-urlencode", f"status={status}",
    "--data-urlencode", "visibility=public",
    "--data-urlencode", f"media_ids[]={media_id}"], ...)
```

### Pitfalls

- **Docker host gateway** within containers: `172.25.0.1` = host; `172.25.0.X` within external_network
- **Sidekiq busy**: Check `docker exec mastodon-sidekiq-1 ps aux` — if Sidekiq is at max busy (e.g., `5 of 5 busy`), post-creation notifications are delayed, not failed
- **503 from Caddy/Cloudflare**: Check which Cloudflare zone is being purged — `privseai.com` has its own zone ID (`becd687e88dcf8b61036c0b07895eec2`), NOT the ontvkorea.com zone
- **Session token validity over time** — Mastodon access tokens don't expire unless explicitly revoked, but stored tokens in scripts should be checked periodically

## Feedpushr (RSS Aggregator)

Feedpushr is a self-hosted RSS feed aggregator running on 225 server.

- **Docker Compose**: `/root/feedpushr/docker-compose.yaml`
- **Data**: `/root/feedpushr/data/feedpushr.db` (boltdb)
- **Port**: `localhost:8070` (internal 8080)
- **Domain**: `feedpushr.privseai.com`
