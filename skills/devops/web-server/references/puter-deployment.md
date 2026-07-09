# Puter Web OS — Deployment & Configuration

## Architecture

Puter is a Node.js web OS with two logical components sharing one process:

| Component | URL | Purpose |
|-----------|-----|---------|
| **GUI** | `puter.domain.com` or root domain | Desktop, taskbar, app launcher, user-facing JS SPA |
| **API** | `api.domain.com` | `/whoami`, `/version`, file operations, app list — all backend logic |

**Critical:** Puter's Express backend uses `subdomain: 'api'` middleware to route API requests. Requests to the API **must** arrive with `Host: api.domain.com` or Puter returns 404.

## Caddy Configuration

### Required: Separate Subdomains

Puter cannot serve GUI + API from the same domain with Caddy's path-based routing. The `subdomain: 'api'` middleware checks `req.hostname`, not the URL path. You MUST use two Caddy site blocks:

```caddy
# GUI — user-facing desktop
puter.domain.com {
    encode gzip zstd

    # GUI static bundles (served directly for performance)
    handle_path /dist/* {
        root * /opt/puter-dist
        file_server
    }

    handle_path /sdk/* {
        root * /opt/puter-sdk
        file_server
    }

    # Everything else → Puter
    handle {
        reverse_proxy localhost:4100 {
            header_up X-Forwarded-Proto https
            header_up Host puter.domain.com
        }
    }
}

# API — must match Puter's subdomain: 'api' middleware
api.domain.com {
    encode gzip zstd

    handle_path /dist/* {
        root * /opt/puter-dist
        file_server
    }

    handle_path /sdk/* {
        root * /opt/puter-sdk
        file_server
    }

    handle {
        reverse_proxy localhost:4100 {
            header_up X-Forwarded-Proto https
            header_up Host api.domain.com    # Required! Puter checks req.hostname
        }
    }
}
```

### Host Header Override

The `header_up Host` directive is the key. Without the correct Host, Puter returns `{"error":"Not Found","message":"Not Found","code":"not_found"}` on API routes and the GUI breaks after login (white screen, JS errors).

### GUI at Root Domain

To serve Puter's GUI directly at `domain.com` (no subdomain), pass the root domain as the Host header. The API must then be served from a subdomain:

```caddy
domain.com {
    # GUI static bundles
    handle_path /dist/* { root * /opt/puter-dist; file_server }
    handle_path /sdk/* { root * /opt/puter-sdk; file_server }

    handle {
        reverse_proxy localhost:4100 {
            header_up Host api.domain.com  # Puter's GUI JS calls API at api.domain.com
        }
    }
}
```

## DNS Setup

All three records must point to the same server:

| Record | Target |
|--------|--------|
| `puter.domain.com` → server IP | GUI access |
| `api.domain.com` → server IP | API access |
| `domain.com` → server IP | Root GUI (optional) |

## SQLite Database — Bulk App Registration

Puter stores all data in `volatile/runtime/puter-database.sqlite`.

### Key Tables

| Table | Purpose |
|-------|---------|
| `apps` | All registered apps. `owner_user_id` controls which user owns them. |
| `user` | User accounts. `password` uses bcrypt (`$2b$...`). |
| `user_to_app_permissions` | Cross-user app access (not needed for owned apps). |
| `sessions` | Active login sessions. |
| `app_opens` | App launch tracking. |

### Bulk Insert Pattern

```python
import sqlite3, uuid

conn = sqlite3.connect("puter-database.sqlite")
cur = conn.cursor()

# Owner user must exist first
user_id = 3  # from `SELECT id FROM user WHERE username='dada'`

for i, biz in enumerate(businesses):
    app_name = f"ekt-{i+1}"
    app_uid = f"app-ekt-{uuid.uuid4()}"

    existing = cur.execute(
        "SELECT id FROM apps WHERE name = ?", (app_name,)
    ).fetchone()

    if existing:
        cur.execute(
            "UPDATE apps SET title=?, index_url=?, owner_user_id=?, approved_for_listing=1 WHERE name=?",
            (biz['name'], app_url, user_id, app_name)
        )
    else:
        cur.execute(
            "INSERT INTO apps (uid, name, title, index_url, owner_user_id, approved_for_listing) VALUES (?, ?, ?, ?, ?, 1)",
            (app_uid, app_name, biz['name'], app_url, user_id)
        )

conn.commit()
conn.close()
```

### Important Rules

- **`owner_user_id` is sufficient**: Apps owned by a user appear in that user's App Center automatically. No `user_to_app_permissions` entry needed.
- **`approved_for_listing=1`**: Required for the app to be findable in App Center search.
- **`index_url`**: Points to the app's HTML file (can be on any reachable URL).
- **Database copy pattern**: `docker cp puter:/opt/puter/volatile/runtime/puter-database.sqlite /tmp/` → modify → `docker cp /tmp/... puter:/opt/puter/volatile/runtime/puter-database.sqlite`. The `volatile/` directory is the only host-mounted volume.

## Volume Persistence

```yaml
# Docker mount check
docker inspect puter --format '{{json .Mounts}}'
```

Only `volatile/` is host-mounted (bind mount). The config.json, Node.js source, and GUI bundles live **inside** the Docker image and reset on container recreate. To override config, either:
- Mount a custom config: `-v /host/config.json:/opt/puter/config.json`
- Or modify the Dockerfile to bake config in

## Troubleshooting

### API Returns `{"error":"Not Found"}`

Puters' Express `subdomain: 'api'` middleware rejects requests with wrong Host header. Fix: ensure Caddy sends `header_up Host api.yourdomain.com`.

### GUI Loads But Shows Blank Page After Login

The GUI SPA loaded from the root domain but the JS makes API calls using `window.location.origin` which is the root domain, not the API subdomain. Fix: Set `api_base_url` in the GUI's boot config (passed in the HTML `gui()` call) to `https://api.yourdomain.com`.

### App Data Exists in DB But Not Visible

- Check which user is logged in (`localStorage.getItem('user')` in browser console)
- Apps owned by `owner_user_id=3` only appear for user `id=3`
- The `user_to_app_permissions` table controls cross-user visibility; add rows if needed
