# FastAPI + Static Frontend Catch-All Pattern

## Overview

When a FastAPI backend serves both API endpoints AND a static frontend (HTML/JS/CSS) from a Caddy subpath, the cleanest approach is a **catch-all route in FastAPI** that falls back to `index.html` for SPA routing.

## Architecture

```
Browser → Caddy (handle /app/* { reverse_proxy localhost:PORT })
                         ↓
          FastAPI (prefix="/app")
           ├── /app/api/*          → API routes
           └── /app/               → catch-all: serve static files or index.html
```

## FastAPI Code

```python
import os
from fastapi import FastAPI
from fastapi.responses import FileResponse

app = FastAPI()

FRONTEND = "/var/www/project/frontend"  # directory with index.html, detail.html, etc.

# ── API routes (MUST come before catch-all) ──

@app.get("/app/api/info")
def get_info():
    return {"status": "ok"}

# ── Frontend catch-all (AFTER all API routes) ──

@app.get("/app/")
@app.get("/app/{rest_of_path:path}")
async def serve_frontend(rest_of_path: str = ""):
    # Prevent API paths from being caught by static file serving
    if rest_of_path.startswith("api/"):
        raise HTTPException(404)

    # Try exact file first, fall back to index.html (SPA pattern)
    fp = os.path.join(FRONTEND, rest_of_path if rest_of_path else "index.html")
    if os.path.isfile(fp):
        return FileResponse(fp)

    fp = os.path.join(FRONTEND, "index.html")
    if os.path.isfile(fp):
        return FileResponse(fp)

    raise HTTPException(404)
```

**Key rules:**
1. API routes MUST be defined BEFORE the catch-all (FastAPI evaluates routes in definition order)
2. The catch-all path parameter uses `{rest_of_path:path}` (Starlette `path` type — includes slashes)
3. Protect `/api/` sub-paths from being swallowed by the catch-all
4. `index.html` fallback enables SPA routing (Flutter, React, Vue)

## Caddy Config

```caddyfile
handle /app/* {
    reverse_proxy 127.0.0.1:PORT
    encode gzip zstd
}
```

Use `handle` (NOT `handle_path`) to preserve the `/app` prefix so FastAPI's router prefix matches.

## systemd Service

```ini
[Unit]
Description=Project Backend
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/var/www/project/backend
ExecStart=/usr/bin/python3 /var/www/project/backend/main.py
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
```

## When to Use This Pattern vs Alternatives

| Pattern | When to Use |
|---------|-------------|
| **FastAPI catch-all** | Static HTML files served from same port as API; no React/Vue build step; simple CRUD frontends |
| **Caddy file_server** | Purely static frontend (no backend API on the same origin); SPA with Flask/Go backend on different port |
| **nginx + reverse_proxy** | Legacy setup; multi-site PHP; need PHP-FPM alongside static files |

## Pitfalls

- **Route order matters:** API routes after the catch-all will never match. Always define API first.
- **`rest_of_path:path` vs `rest_of_path:str`:** Without `:path`, the route won't match slashes — `/app/page/sub` returns 404.
- **File permissions:** If the FastAPI process runs as a non-root user, ensure the frontend directory is readable. `chmod 755 /var/www/project/frontend` and `chmod 644 *.html`.
- **Caddy `handle_path` strips prefix:** If you accidentally use `handle_path /app/*`, FastAPI receives `/` instead of `/app/` — all routes break. Always use `handle /app/*`.
- **Cloudflare cache:** If behind Cloudflare, purge cache after frontend changes — old `index.html` may be cached at the edge.
- **Initial request 404:** The first background process might fail with "address already in use" if systemd service is already running. This is harmless — the running service handles traffic.
