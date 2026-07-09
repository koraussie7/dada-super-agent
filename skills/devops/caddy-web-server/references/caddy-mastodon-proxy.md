# Caddy → Mastodon Reverse Proxy (Public Timeline)

Proxy a Mastodon instance behind Caddy, showing only the public local timeline at the root — no login/registration landing page.

## Architecture

```
Browser → Caddy (port 443) → rewrite / → /public/local → Mastodon web (127.0.0.1:3000)
                           → /api/*, /auth/*, etc. → Mastodon web (127.0.0.1:3000)
                           → /api/v1/streaming/* → Mastodon streaming (127.0.0.1:4000)
```

## Caddy Config

```caddy
mastodon.example.com {
    tls admin@example.com

    # Mastodon Web UI (SPA — all API, auth, and asset paths)
    @web path /api/* /auth/* /settings/* /explore/* /public/* /about/* /terms/* /privacy/* /tags/* /embed/* /media_proxy/* /avatars/* /headers/* /emoji/* /assets/* /packs/* /system/* /web/* /oauth/*
    handle @web {
        reverse_proxy http://127.0.0.1:3000
    }

    # Mastodon Streaming (WebSocket)
    @streaming path /api/v1/streaming/*
    handle @streaming {
        reverse_proxy http://127.0.0.1:4000
    }

    # Root: show public local timeline (no login page)
    # rewrite * /public/local internally so URL stays clean
    handle {
        rewrite * /public/local
        reverse_proxy http://127.0.0.1:3000
    }

    header {
        Strict-Transport-Security "max-age=31536000; includeSubDomains"
        X-Content-Type-Options "nosniff"
        X-Frame-Options "DENY"
    }
}
```

## Mastodon Docker Ports

| Service           | Internal Port    | Purpose                |
|-------------------|------------------|------------------------|
| mastodon-web      | 127.0.0.1:3000   | Web UI + REST API      |
| mastodon-streaming| 127.0.0.1:4000   | WebSocket streaming   |
| mastodon-sidekiq  | (no port)        | Background jobs       |
| mastodon-redis    | 6379             | Cache + Sidekiq queue |
| mastodon-db       | 5432             | PostgreSQL            |

## Public Timeline Paths

| Path               | Content                                |
|--------------------|----------------------------------------|
| /public/local      | Local timeline (this instance only)    |
| /public            | Federated timeline (all known servers) |
| /explore           | Trending posts (if trends enabled)     |
| /public/tag/X      | Tag timeline for #X                    |

## Pitfalls

- **`handle` order matters**: Asset/API paths must be handled BEFORE the catch-all root handler.
- **Mastodon is a SPA**: The server returns the same HTML shell for all routes. The JS router uses the URL path to load the right timeline. The `rewrite` must set the correct path BEFORE proxying. **Known issue**: some mobile browsers report a 404 (Mastodon's elephant error page) after the rewrite because the SPA router reads the browser URL (not the internally-rewritten path). If this happens, configure `landing_page` in Mastodon's `.env.production` instead of using a Caddy rewrite.
- **Host header**: Mastodon validates the Host header. Caddy passes it through by default.
- **Cloudflare**: `privseai.com` has its own zone separate from `ontvkorea.com`. Always purge cache on the correct zone. Add anti-cache headers to Caddy config to prevent stale content:
  ```caddy
  header {
      Cache-Control "no-store, no-cache, must-revalidate, proxy-revalidate, max-age=0"
      Pragma "no-cache"
      Expires "0"
  }
  ```
- **Registrations open**: The root rewrite to `/public/local` avoids the sign-up landing page. Alternatively, set `SINGLE_USER_MODE=true` in `.env.production` or configure `landing_page` via Mastodon admin.
- **Noindex**: Mastodon sets `<meta content='noindex' name='robots'>` by default.
