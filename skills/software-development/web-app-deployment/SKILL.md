---
name: web-app-deployment
description: Deploy Python/FastAPI web apps behind Caddy reverse proxy — systemd, static files, Caddyfile pitfalls, permissions.
triggers:
  - "Deploying a FastAPI/Flask app to production"
  - "Setting up Caddy reverse proxy"
  - "Static files returning 404 behind Caddy"
  - "systemd service for uvicorn"
  - "Adding favicon or OG image to a deployed site"
  - "SPA menu system with multiple themes behind Caddy"
  - "Trailing-slash redirect for Caddy reverse_proxy"
  - "Rebranding a deployed project (name, logo, links)"
  - "Static HTML site on a sub-path with file_server"
  - "Currency exchange calculator site behind Caddy"
---

# Web App Deployment (Caddy + systemd)

## Prerequisites
- Caddy installed and running
- Python virtualenv set up
- Root/sudo access for systemd

## 1. Application Setup

### systemd Service
Create `/etc/systemd/system/<app>.service`:

```
[Unit]
Description=My App
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/opt/<app>
ExecStart=/opt/<app>/venv/bin/python run.py
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

Enable and start:
```bash
systemctl daemon-reload
systemctl enable <app>
systemctl start <app>
systemctl status <app>
```

### Run Script (run.py)
```python
import uvicorn
if __name__ == "__main__":
    uvicorn.run("app.main:app", host="127.0.0.1", port=8200, reload=False)
```

## 2. Caddyfile Configuration

### CRITICAL: `handle` vs `handle_path`

| Directive | Behavior |
|-----------|----------|
| `handle /static/* { root * /app/static; file_server; }` | Looks up at `/app/static/static/css/file.css` — **WRONG** |
| `handle_path /static/* { root * /app/static; file_server; }` | Strips prefix, looks up at `/app/static/css/file.css` — **CORRECT** |

### Correct Caddyfile Structure
```
muhantube.com {
    # Static files FIRST (before catch-all reverse_proxy)
    handle_path /static/* {
        root * /root/byse/app/static
        file_server
    }

    # Catch-all → FastAPI
    handle {
        reverse_proxy localhost:8200
    }
}
```

### File Permissions
Caddy typically runs as `caddy` user. Static files must be readable:
```bash
chmod 644 /app/static/css/main.css
chmod -R 755 /app/static/
```
Files created as `root:root` with `600` permissions return **403**.

### Root URL Redirect (SPA menus)
If the page uses JS routing (checks `location.pathname`), root URL may show blank:

**Option A — Caddy redirect (preferred):**
```caddy
@root { path / }
handle @root {
    redir / /menu1/ 308
}
```

**Option B — JS fallback (in menu.js):**
```javascript
var match = location.pathname.match(/^\/menu(\d)\/?$/);
if (!match && location.pathname === "/") {
    match = ["/menu1/", "1"];
}
if (!match) return;
```

Use Option A for SEO (redirect is permanent); add Option B as belt-and-suspenders for users who hit the root URL before the redirect fires.

## 3. Favicon Setup

### SVG Favicon
```html
<link rel="icon" type="image/svg+xml" href="/static/favicon.svg">
```

### Permissions
Same as other static files: `chmod 644`.

## 4. OG Image / Social Preview
Create SVG OG image and serve it:
```caddy
handle /og-image.svg {
    root * /var/www/app
    file_server
}
```
Update shell.html references from `.png` to `.svg`. Check file permissions.

## 5. Static HTML Site on a Sub-Path

For a pure HTML/CSS/JS site (no backend) served under a Caddy sub-path:

```caddy
# Caddyfile
handle_path /currency* {
    root * /var/www/privseai/currency
    file_server
}
```

The `*` suffix in `handle_path /currency*` matches both `/currency` and `/currency/` (and any sub-path). Use `handle_path` (not `handle`) so the prefix is stripped before file lookup.

### Required permissions
```bash
chmod 755 /var/www/app
chmod 644 /var/www/app/index.html
```

### Adding to menu
1. Add entry in `menu.js` SECTIONS array
2. Add `.i-<name>` class in `menu.css`
3. Optionally add SVG icon to `_shared/icons/<name>.svg`
4. See `references/dada-video-money.md` for full menu entry reference

## 6. Git Init (Best Practices)

```bash
# .gitignore first!
cat > .gitignore << 'EOF'
__pycache__/
*.pyc
*.pyo
venv/
*.egg-info/
dist/
.env
EOF

git init
git add -A
git commit -m "init: project name"
git rm -r --cached venv/   # Remove venv if already tracked
git branch -m main
```

## Pitfalls
- **`handle` vs `handle_path`**: The #1 gotcha. Use `handle_path` when you need the prefix stripped.
- **Trailing-slash redirect**: If you have `handle /path/* { ... }` but `/path` (no slash) falls through, add `redir /path /path/ 308` BEFORE the handle block.
- **Permission 403**: Caddy runs as non-root user. Always `chmod 644` static files.
- **systemd restart loop**: Use `Restart=always` with `RestartSec=5` to avoid tight loops.
- **Blank root URL**: SPAs with JS routing need redirect or JS fallback for `/`.
- **Static before proxy**: Caddy's `handle` blocks are evaluated in order — put static file handlers BEFORE the catch-all.
- **OG image 404**: File must exist AND have a Caddy handler. Add `handle` block for exact path.
- **venv in git**: Always add `venv/` to `.gitignore` BEFORE `git add`. If tracked, `git rm -r --cached` without deleting.
- **Shared shell + symlinks**: When multiple theme directories share one shell.html, use `ln -sf /path/to/shell.html /var/www/app/menuN/index.html`. Each menu subdir must have its own index.html or returns 404.
- **Reverse proxy fallback**: Always verify the upstream app is running before adding the proxy block (e.g., `curl http://127.0.0.1:8771/` first).

## Verification
```bash
curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:8200/
curl -s -o /dev/null -w "%{http_code}" https://yourdomain.com/static/css/main.css
systemctl status <app> --no-pager | head -5
caddy validate --config /etc/caddy/Caddyfile
```
