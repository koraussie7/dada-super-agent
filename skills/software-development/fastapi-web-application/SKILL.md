---
name: fastapi-web-application
description: Build full-stack web applications with FastAPI + Jinja2 — project structure, templates, dark theme CSS, and API routes. Covers the complete stack from skeleton to serving.
category: software-development
triggers:
  - user asks to build a web app / platform / UI
  - user asks to create a dashboard / landing page / video platform / SaaS
  - user asks to set up FastAPI with templates
  - user asks to create a modern dark-theme website
  - user mentions Jinja2 or Starlette templates
  - user wants to integrate IPFS / blockchain / decentralized content into a web app
  - user asks for a privacy proxy or content snapshot system
  - user asks for URL-to-IPFS conversion or IPFS gateway
---

# FastAPI Web Application

Build a production-ready web app with **FastAPI** + **Jinja2** + modern CSS.

## Quick Start

```bash
mkdir -p myapp/{templates/{components,pages},static/{css,js,img}}
cd myapp
python3 -m venv venv
venv/bin/pip install fastapi uvicorn jinja2 python-multipart aiofiles
```

## Project Structure

```
myapp/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI app + uvicorn runner
│   ├── config.py            # Settings, paths, domain
│   ├── templates.py         # SHARED Jinja2Templates instance
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── pages.py         # Page routes (HTML)
│   │   └── api.py           # API routes (JSON)
│   ├── static/
│   │   ├── css/main.css     # Global stylesheet
│   │   └── js/upload.js     # Client-side JS
│   └── templates/
│       ├── base.html        # Layout (navbar + footer)
│       ├── components/
│       │   ├── navbar.html
│       │   └── footer.html
│       └── pages/           # One file per route
│           ├── home.html
│           ├── dashboard.html
│           └── ...
├── venv/
└── videos/                   # Uploaded media (outside app/)
```

## CRITICAL: Starlette Jinja2Templates API

**Starlette's `Jinja2Templates.TemplateResponse` uses a different signature than older versions or Flask.**

```python
# ✅ CORRECT (Starlette / FastAPI)
templates.TemplateResponse(request, "template.html", {"key": "value"})

# ❌ WRONG — will pass the template name as 'request' and the dict as 'name'
templates.TemplateResponse("template.html", {"key": "value"})
```

**The fix:** First positional arg is always `request`, second is template name string, third is context dict.

### Shared Template Instance Pattern

Create a single `app/templates.py` that all routes import from:

```python
# app/templates.py
from pathlib import Path
from fastapi.templating import Jinja2Templates

TEMPLATES_DIR = Path(__file__).resolve().parent / "templates"
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))
```

Then in `main.py` and `pages.py`, import the shared instance:

```python
from app.templates import templates
```

This avoids the "unhashable type: 'dict'" error that occurs when creating multiple Jinja2Templates instances.

## Base Template

```html
<!DOCTYPE html>
<html lang="ko">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{% block title %}MyApp{% endblock %}</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&display=swap" rel="stylesheet">
    <link rel="stylesheet" href="/static/css/main.css">
    {% block head %}{% endblock %}
</head>
<body>
    {% include 'components/navbar.html' %}
    <main>{% block content %}{% endblock %}</main>
    {% include 'components/footer.html' %}
    {% block scripts %}{% endblock %}
</body>
</html>
```

## Dark Theme CSS Architecture

The preferred design system for this user's business/payment sites:

```css
:root {
  --primary: #6366f1;           /* Indigo */
  --primary-dark: #4f46e5;
  --secondary: #8b5cf6;          /* Purple */
  --accent: #ec4899;             /* Pink */
  --accent-gradient: linear-gradient(135deg, #6366f1, #8b5cf6, #ec4899);
  --bg: #0b0f1a;                 /* Very dark slate */
  --bg-secondary: #111827;
  --bg-card: #1a2234;
  --bg-nav: rgba(11, 15, 26, 0.85);
  --text: #f1f5f9;
  --text-secondary: #94a3b8;
  --border: #1e293b;
  --navbar-height: 72px;
}

/* Sticky blur nav */
.navbar {
  position: fixed; top: 0; left: 0; right: 0;
  height: var(--navbar-height);
  background: var(--bg-nav);
  backdrop-filter: blur(16px);
  -webkit-backdrop-filter: blur(16px);
  border-bottom: 1px solid rgba(255,255,255,0.05);
  z-index: 1000;
}

/* Card hover lift */
.card:hover {
  transform: translateY(-4px);
  box-shadow: 0 8px 40px rgba(0, 0, 0, 0.4);
  border-color: var(--primary);
}

/* Gradient text */
.gradient-text {
  background: var(--accent-gradient);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}
```

## 4-Column Footer

```html
<div class="footer-grid">
  <div class="footer-brand">Company + description</div>
  <div class="footer-col">Platform links</div>
  <div class="footer-col">Resources</div>
  <div class="footer-col">Company</div>
</div>
<div class="footer-bottom">
  <span>&copy; 2026 Byse. All rights reserved.</span>
  <span>Domain info</span>
</div>
```

## Main App Entry

```python
# app/main.py
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from app.config import STATIC_DIR
from app.templates import templates
from app.routes import pages, api

app = FastAPI(title="MyApp")
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
app.include_router(pages.router)
app.include_router(api.router)

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse(request, "pages/home.html", {"request": request})
```

## Route Patterns

### Page routes (HTML responses)

```python
from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from app.templates import templates

router = APIRouter()

@router.get("/dashboard", response_class=HTMLResponse)
async def dashboard_page(request: Request):
    data = [...]  # sample or DB data
    return templates.TemplateResponse(request, "pages/dashboard.html", {
        "request": request,
        "videos": data
    })
```

### API routes (JSON responses)

```python
from fastapi import APIRouter, UploadFile, File
from fastapi.responses import JSONResponse
import aiofiles

router = APIRouter(prefix="/api")

@router.post("/upload")
async def upload_video(file: UploadFile = File(...)):
    # save file, return JSON
    return JSONResponse({"id": "abc123", "status": "processing"})

@router.get("/stream/{video_id}")
async def stream_video(request: Request, video_id: str):
    # Range-based video streaming
    # Return StreamingResponse with Content-Range headers (206)
```

## Serving

```bash
# Development
cd /root/myapp && venv/bin/python -c "
import uvicorn
uvicorn.run('app.main:app', host='127.0.0.1', port=8200)
"

# Production (reverse proxy + systemd)
```

### Production: systemd Service

Never inline Python in `ExecStart` — quoting breaks:

```ini
# /etc/systemd/system/myapp.service
[Unit]
Description=MyApp
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/root/myapp
ExecStart=/root/myapp/venv/bin/python /root/myapp/run.py
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

And create a separate `run.py`:

```python
# run.py
import uvicorn
uvicorn.run("app.main:app", host="127.0.0.1", port=8200, reload=False)
```

### Caddy Reverse Proxy: handle vs handle_path

**Critical:** `handle /static/*` does NOT strip the `/static/` prefix on disk. Use **`handle_path`** to serve static files:

```caddy
muhantube.com {
    # ❌ WRONG — looks for /root/app/static/static/css/main.css
    handle /static/* {
        root * /root/app/static
        file_server
    }

    # ✅ CORRECT — strips /static/, finds /root/app/static/css/main.css
    handle_path /static/* {
        root * /root/app/static
        file_server
    }

    # App backend
    handle {
        reverse_proxy localhost:8200
    }
}
```

### File Permissions for Static Assets

Files created via `write_file` default to `600` (owner-only). Reverse proxies (Caddy, nginx) run as a different user and return **403**. Fix:

```bash
chmod -R 755 /root/myapp/app/static/
```

---

## IPFS Integration for Privacy-First Web Content

**Class-level pattern:** Add IPFS-based content addressing + privacy proxy to any FastAPI web app. Covers snapshot engine (wget → IPFS add → pin), privacy proxy (httpx forward), IPFS gateway serving, and URL converter tooling.

### Architecture

```
User → [FastAPI app]
          |
          ├── Static page → IPFS snapshot → ipfs://cid → served via local gateway
          └── Dynamic SPA  → Proxy fallback → httpx → target (user IP hidden)
```

### IPFS Node Setup

```bash
# Install kubo (v0.32+)
wget -qO- https://dist.ipfs.tech/kubo/v0.32.0/kubo_v0.32.0_linux-amd64.tar.gz | tar xz
cd kubo && bash install.sh && ipfs init

# systemd service
cat > /etc/systemd/system/ipfs.service << 'UNIT'
[Unit]
Description=IPFS Daemon
After=network.target
[Service]
ExecStart=/usr/local/bin/ipfs daemon
Restart=always
User=root
[Install]
WantedBy=multi-user.target
UNIT
systemctl daemon-reload && systemctl enable --now ipfs.service
```

### Helper Functions

```python
import subprocess, tempfile, shutil, httpx, re, os
from pathlib import Path
from urllib.parse import urlparse, quote

def ipfs_add_dir(dir_path: str) -> str | None:
    """Add dir to IPFS, return root CIDv1"""
    r = subprocess.run(["ipfs", "add", "-r", "-Q", "--cid-version=1", dir_path],
                       capture_output=True, text=True, timeout=120)
    return r.stdout.strip() if r.returncode == 0 else None

def ipfs_pin(cid: str) -> bool:
    r = subprocess.run(["ipfs", "pin", "add", cid], capture_output=True, timeout=30)
    return r.returncode == 0
```

### Snapshot Engine (wget → IPFS → pin)

Works for **static pages** only. Modern SPAs fail — always provide a proxy fallback.

```python
def snapshot_page(url: str) -> dict:
    """Download page + assets, upload to IPFS"""
    tmpdir = tempfile.mkdtemp()
    try:
        safe_host = re.sub(r'[^a-zA-Z0-9.-]', '_', urlparse(url).hostname or "x")
        out_dir = Path(tmpdir) / safe_host; out_dir.mkdir(parents=True)

        subprocess.run(["wget", "--quiet", "--mirror", "--convert-links",
            "--adjust-extension", "--page-requisites", "--no-parent",
            "--directory-prefix", str(out_dir), "--no-host-directories",
            "--timeout=15", "--tries=2",
            "--user-agent=Mozilla/5.0", url], capture_output=True, timeout=60)

        if not list(out_dir.rglob("*.html")):
            return {"status": "failed", "message": "No HTML - dynamic page"}

        cid = ipfs_add_dir(str(out_dir))
        if not cid:
            return {"status": "failed", "message": "IPFS add failed"}
        ipfs_pin(cid)

        return {"status": "completed", "cid": cid,
                "ipfs_url": f"ipfs://{cid}",
                "gateway_url": f"https://ipfs.io/ipfs/{cid}",
                "local_gateway": f"/ipfs-gw/{cid}"}
    except subprocess.TimeoutExpired:
        return {"status": "failed", "message": "Timeout (dynamic page)"}
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)
```

### Privacy Proxy Endpoint

```python
from fastapi import Query, Response

BLOCKED_PREFIXES = {"localhost", "127.0.0.1", "0.0.0.0", "::1", "10.", "172.16.", "192.168."}

def is_safe_url(url: str) -> bool:
    if not url or not url.startswith(("http://", "https://")):
        return False
    return not any(urlparse(url).hostname.startswith(b) for b in BLOCKED_PREFIXES)

@app.get("/proxy")
async def proxy_url(url: str = Query(...)):
    """Forward request — client IP never reaches target"""
    if not is_safe_url(url):
        return HTMLResponse("Blocked", 403)
    async with httpx.AsyncClient() as client:
        resp = await client.get(url, headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        }, timeout=30, follow_redirects=True)
        return Response(content=resp.content[:50*1024*1024],
            media_type=resp.headers.get("content-type", "text/html"),
            headers={"Cache-Control": "no-store", "X-Robots-Tag": "noindex"})
```

### IPFS Gateway (same origin, no CORS)

```python
MIME_MAP = {".html": "text/html; charset=utf-8", ".css": "text/css",
            ".js": "application/javascript", ".png": "image/png",
            ".jpg": "image/jpeg", ".svg": "image/svg+xml",
            ".webp": "image/webp", ".mp4": "video/mp4"}

@app.get("/ipfs-gw/{cid:path}")
async def ipfs_gateway(cid: str):
    """Serve IPFS content via local gateway — same origin, no CORS"""
    ext = os.path.splitext(cid)[1].lower()
    async with httpx.AsyncClient() as client:
        resp = await client.get(f"http://127.0.0.1:8082/ipfs/{cid.lstrip('/')}",
                                timeout=30, follow_redirects=True)
        return Response(content=resp.content,
            media_type=MIME_MAP.get(ext, resp.headers.get("content-type", "application/octet-stream")),
            headers={"Cache-Control": "public, max-age=86400"})
```

### Click Routing: IPFS-First, Proxy Fallback

```python
@app.get("/click-safe/{link_id}")
def click_safe(link_id: int):
    link = db.get_link(link_id)                        # your data access
    snap = db.get_snapshot_by_url(link["url"])          # check IPFS snapshot
    if snap and snap["status"] == "completed" and snap["cid"]:
        return RedirectResponse(url=f"/ipfs-gw/{snap['cid']}")
    return RedirectResponse(url=f"/proxy?url={quote(link['url'])}")
```

### DB Tracking Schema

```sql
CREATE TABLE IF NOT EXISTS ipfs_snapshots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    original_url TEXT NOT NULL,
    cid TEXT,
    status TEXT DEFAULT 'pending',     -- pending|processing|completed|failed
    ipfs_url TEXT, gateway_url TEXT,
    is_pinned INTEGER DEFAULT 0,
    message TEXT DEFAULT '',
    created_at TEXT DEFAULT (datetime('now'))
);
```

**Pitfall:** When updating a snapshot's `cid`, auto-derive `ipfs_url`/`gateway_url` in the same query so they never get orphaned as empty strings.

### Pitfalls

1. **SPAs fail snapshot** — ChatGPT, Claude, Midjourney are JS-rendered. Always provide proxy fallback.
2. **Pin after every snapshot** — unpinned content gets garbage-collected by IPFS.
3. **Use CIDv1** (`--cid-version=1`) — CIDv0 incompatible with some public gateways.
4. **Same-origin gateway avoids CORS** — serve IPFS through your app's domain, not an external gateway.
5. **`update_snapshot` must auto-calc URLs** — when cid is set, derive ipfs_url/gateway_url automatically.
6. **Cloudflare + Let's Encrypt** — proxied subdomains get certs via HTTP-01 challenge through Cloudflare. Caddy auto-handles. `caddy reload` after adding a domain to pick up the cert.
7. **Caddy reload for new domain** — cert may already be issued but inactive until reload. Always reload after adding a domain block.
8. **wget on dynamic pages** produces 0-byte or 1-file output — check file count before adding to IPFS.

---

## Adult Content / 19+ Gating Pattern

Hide an entire category by default with a click-to-reveal toggle. Works for any sensitive content that shouldn't show on the main page without user action.

### Python Route: Filter by Query Parameter

```python
@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    links = db.get_all_links()
    categories = {}
    adult_mode = request.query_params.get("adult") == "1"   # extract in Python
    for link in links:
        # Filter out 19+ links unless adult mode is active
        if link["category"].startswith("19금") and not adult_mode:
            continue
        categories.setdefault(link["category"], []).append(link)
    # Also filter the category filter-tag list
    display_categories = [c for c in CATEGORIES if not c.startswith("19금") or adult_mode]
    return render("index.html", categories=categories,
                  adult_mode=adult_mode,    # pass as plain bool
                  display_categories=display_categories)
```

### Template: Toggle Button + Section Anchoring

```jinja
<!-- Toggle button above category loop -->
<div class="flex justify-center mb-6">
  {% if adult_mode %}
    <a href="/">🔞 19+ 카테고리 표시중 • 숨기기</a>
  {% else %}
    <a href="/?adult=1">🔞 19+ 카테고리 보기 (성인인증)</a>
  {% endif %}
</div>

<!-- Filter tags use display_categories (19+ hidden unless adult_mode) -->
{% for cat in display_categories %}
  <a href="/category/{{ cat }}">{{ cat }}</a>
{% endfor %}

<!-- Section loop with id anchor for 19+ -->
{% for cat, links in categories.items() %}
<section {% if cat.startswith("19금") %}id="19"{% endif %}>...</section>
{% endfor %}
```

### Direct Category Access

Category pages always show content — user navigated there intentionally:

```python
@app.get("/category/{cat:path}")
def category_page(request: Request, cat: str):
    return render("index.html", categories={cat: links},
                  adult_mode=True, display_categories=CATEGORIES)
```

### Key Points

- **Extract `request.query_params` in Python** — pass `adult_mode: bool` to template, don't evaluate in Jinja2
- **Filter early** — strip 19+ items from `categories` dict and `display_categories` list before rendering
- **Toggle links** — show → `/?adult=1`, hide → `/` (removes param)
- **Always expose in admin** — admin page passes `CATEGORIES` unchanged so 19금 appears in edit dropdown

---

## Pitfalls

1. **TemplateResponse argument ordering** — Starlette expects `(request, name, context)`, not `(name, context)`. See the reference for the exact error message.
2. **Multiple Jinja2Templates instances** — creating separate instances in main.py AND pages.py causes cache corruption and "unhashable type: 'dict'" errors. Use the shared `templates.py` pattern.
3. **Static file directory** — must be an absolute path; use `Path(__file__).resolve().parent` to compute reliably.
4. **Template include paths** — `{% include 'components/navbar.html' %}` should be relative to the templates directory root, not the page template.
5. **systemd ExecStart quoting** — never inline Python `-c "..."`. Use a separate `run.py` script file instead.
6. **Caddy handle vs handle_path** — `handle /path/*` keeps the prefix on disk; use `handle_path` to strip it for static file serving.
7. **Static file permissions** — `write_file` creates files as `600` (owner-only). Reverse proxies (Caddy/nginx) return 403. Always `chmod -R 755 static/` after creation.
8. **CSS split across multiple files** — For complex sites, split CSS into `main.css` (variables, reset, components) and `sections.css` (page-specific section styles). Link both in `base.html`.
9. **Jinja2 3.1.6 cache incompatibility** — Even with correct `(request, name, context)` argument ordering and a single `Jinja2Templates` instance, `TypeError: unhashable type: 'dict'` can still fire on Jinja2 >= 3.1.6. The Starlette wrapper conflicts with how Jinja2 3.1.6 constructs its cache key. **Workaround**: bypass Starlette's wrapper entirely — use raw `jinja2.Environment` + `FileSystemLoader` and return `HTMLResponse(html)` directly. See `references/starlette-templating-api.md` → Root Cause 2 for the complete fix.
10. **`{% continue %}` and `{% break %}` are NOT supported in Jinja2** — trying to use `{% continue %}` inside a `{% for %}` loop raises `TemplateSyntaxError: Encountered unknown tag 'continue'`. Jinja2 deliberately omits these control-flow tags. **Workaround**: use `{% if %}{% else %}{% endif %}` wrappers around the section content instead. Or better, filter the data in Python before passing to the template — avoids the problem entirely.
11. **`request.query_params.get()` in Jinja2 templates can fail silently** — FastAPI's `Request.query_params` is a `QueryParams` object accessible in templates, but using it inside `{% if %}` blocks can produce TemplateSyntaxError or unexpected behavior. **Always extract query parameter values in the Python route and pass them as plain template variables.**

---

See also: `references/link-harvesting-directories.md` — scraping Korean link directories (주소랜드, jusogo.markets, wepplication.github.io/links) with curl+regex and browser_console table extraction.
