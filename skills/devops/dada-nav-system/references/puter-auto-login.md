# Puter Auto-Login Setup

## Overview

Puter (puter.muhantube.com) has an auto-login landing page at `/auto/` that:
1. Logs in automatically as `dada` / `dada2024`
2. Creates 11 DADA service shortcuts via Puter.js SDK
3. Redirects to Puter desktop

## Architecture

```
https://puter.muhantube.com/auto/
  → Caddy handle_path /auto* → /var/www/privseai/puter-landing/index.html
  → Page authenticates via fetch('https://puter.muhantube.com/login', { ... })
  → Sets cookies + localStorage (puter_auth_token)
  → Creates Puter apps via puter.apps.create({ ... })
  → Redirects to https://puter.muhantube.com
```

## Files

| File | Purpose |
|------|---------|
| `/var/www/privseai/puter-landing/index.html` | Auto-login landing page |
| `/etc/caddy/Caddyfile.puter` | Caddy routes for puter.muhantube.com |
| `/var/www/privseai/puter-add/index.html` | Manual "add to Puter" page |

## Caddy Configuration

In `/etc/caddy/Caddyfile.puter` — the `/auto*` handler must come BEFORE the Puter reverse_proxy catch-all:

```caddy
puter.muhantube.com {
    tls internal

    # Auto-login landing page FIRST
    handle_path /auto* {
        root * /var/www/privseai/puter-landing
        file_server
    }

    # Puter Web OS SECOND
    handle {
        reverse_proxy localhost:4100 {
            header_up Host puter.localhost
        }
    }
    encode gzip zstd
}
```

## Auto-Login Credentials

- Username: `dada`
- Password: `dada2024`

## Auto-Login Script Flow

The JavaScript in `/var/www/privseai/puter-landing/index.html`:

1. Loads Puter.js SDK from `https://puter.muhantube.com/puter.js/v2/`
2. Calls `fetch('https://puter.muhantube.com/login', { method:'POST', body: JSON.stringify({username, password}) })`
3. On success: stores token in `cookie` + `localStorage` + `sessionStorage`
4. Creates Puter apps via `puter.apps.create()` for each DADA service
5. Redirects to Puter desktop

The 11 DADA services registered: privseai.com, loops, live, pics, fan, chat, pay, puter, menu, app, explore.

## Menu Integration

Menu #12 "🚀 Puter" at https://privseai.com/menu links to `puter.muhantube.com/auto`.
