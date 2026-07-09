# IPFS Privacy Proxy System for Link Directories

Build a privacy-enhancing layer over a FastAPI+SQLite link directory using IPFS snapshots + server-side proxy fallback. Every link can be accessed either via IPFS (fully decentralized, no origin server log) or via a server-side proxy (client IP never reaches the target).

## Architecture

```
User → Browser
        │
        ├─ /click/{id}           → Direct redirect (original URL)
        ├─ /click-safe/{id}      → IPFS first, proxy fallback (privacy mode)
        ├─ /proxy?url=...        → Server-side proxy (client IP hidden)
        ├─ /ipfs-gw/{cid}        → Local IPFS gateway (decentralized)
        └─ /ipfs/tool            → URL → IPFS converter UI
                                    │
                                    ├─ Static page → wget mirror + ipfs add → CID
                                    └─ Dynamic page → return proxy link fallback
```

## Components

### 1. IPFS Node (Kubo)

```bash
# Install Kubo (already installed at v0.32.0)
# Check status
ipfs id
# API: /ip4/127.0.0.1/tcp/5001
# Gateway: /ip4/127.0.0.1/tcp/8082
```

### 2. Snapshot Engine (wget + ipfs add)

Takes a URL, downloads the page with assets, uploads to IPFS:

```python
def snapshot_page(url: str) -> dict:
    tmpdir = tempfile.mkdtemp()
    try:
        # 1. Download with wget
        subprocess.run([
            "wget", "--quiet", "--mirror",
            "--convert-links", "--adjust-extension",
            "--page-requisites", "--no-parent",
            "--directory-prefix", tmpdir,
            "--no-host-directories",
            "--timeout=15", "--tries=2",
            url
        ], timeout=60)

        # 2. Find main HTML file
        main_html = next(Path(tmpdir).rglob("*.html"), None)
        if not main_html:
            return {"status": "failed", "message": "No HTML (dynamic content)"}

        # 3. Add to IPFS
        cid = subprocess.run(
            ["ipfs", "add", "-r", "-Q", "--cid-version=1", tmpdir],
            capture_output=True, text=True, timeout=120
        ).stdout.strip()

        # 4. Pin permanently
        subprocess.run(["ipfs", "pin", "add", cid], timeout=30)

        return {"status": "completed", "cid": cid, ...}
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)
```

### 3. Proxy Endpoint

For dynamic pages that can't be snapshotted:

```python
@app.get("/proxy")
async def proxy_url(url: str = Query(...)):
    if not is_safe_url(url):
        return HTMLResponse("Blocked", status_code=403)
    async with httpx.AsyncClient() as client:
        resp = await client.get(url, timeout=30, follow_redirects=True)
        return Response(content=resp.content, media_type=resp.headers.get("content-type"))
```

URL validation (block internal IPs):
```python
BLOCKED_DOMAINS = {"localhost", "127.0.0.1", "0.0.0.0", "::1", "10.", "172.16.", "192.168."}
def is_safe_url(url):
    if not url.startswith(("http://", "https://")): return False
    host = urlparse(url).hostname or ""
    return not any(host.startswith(b) for b in BLOCKED_DOMAINS)
```

### 4. IPFS Gateway (local serving)

Serve IPFS content through our own subdomain:

```python
@app.get("/ipfs-gw/{cid:path}")
async def ipfs_gateway(cid: str):
    gw_url = f"http://127.0.0.1:8082/ipfs/{cid.lstrip('/')}"
    async with httpx.AsyncClient() as client:
        resp = await client.get(gw_url, timeout=30)
        return Response(content=resp.content, media_type=detect_mime(cid))
```

MIME type detection by extension for proper content serving:
```python
mime_map = {
    ".html": "text/html; charset=utf-8", ".css": "text/css", ".js": "application/javascript",
    ".png": "image/png", ".jpg": "image/jpeg", ".webp": "image/webp", ".svg": "image/svg+xml",
    ".woff2": "font/woff2", ".mp4": "video/mp4", ".pdf": "application/pdf",
}
```

### 5. Database Schema

```sql
CREATE TABLE IF NOT EXISTS ipfs_snapshots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    original_url TEXT NOT NULL,
    cid TEXT,
    status TEXT DEFAULT 'pending',  -- pending/processing/completed/failed
    ipfs_url TEXT,                   -- ipfs://{cid}
    gateway_url TEXT,                -- https://ipfs.io/ipfs/{cid}
    is_pinned INTEGER DEFAULT 0,     -- pinned to local node
    message TEXT DEFAULT '',
    created_at TEXT DEFAULT (datetime('now'))
);
```

### 6. Click Routes

```python
@app.get("/click/{link_id}")
def click_link(link_id: int, ipfs: int = Query(0)):
    # ipfs=1 → redirect to IPFS snapshot (if exists)
    # Default → redirect to original URL

@app.get("/click-safe/{link_id}")
def click_link_safe(link_id: int):
    # IPFS first, proxy fallback (fully private)
```

### 7. UI Components

- **IPFS Tool Page** (`/ipfs/tool`): Form + result display + recent snapshots table
- **Link card hover actions**: 🛡️ (safe click) + 📌 (snapshot this URL)
- **Admin stats**: IPFS snapshot count, pinned count, failed count
- **Auto-snapshot admin button**: Snapshots up to 5 links without existing snapshots

### 8. CSS Spinner for Snapshots

```css
.spinner {
    display: inline-block; width: 20px; height: 20px;
    border: 3px solid #e5e7eb; border-top-color: #3b82f6;
    border-radius: 50%; animation: spin 0.8s linear infinite;
}
@keyframes spin { to { transform: rotate(360deg); } }
```

## Cron Job

Every 6 hours, auto-snapshot up to 5 links that don't have completed snapshots:

```bash
# Run via Hermes cron:
python3 -c "from main import auto_snapshot_links; print(f'Snapshotted {auto_snapshot_links()} links')"
```

## Key Behaviors

| URL Type | Snapshot Result | Fallback |
|----------|----------------|----------|
| Static HTML page (example.com) | ✅ IPFS CID (bafybei...) | N/A |
| SPA/Web app (claude.ai, chatgpt.com) | ❌ "No HTML (dynamic)" | Proxy 200 OK |
| Dynamic docs (platform.openai.com) | ❌ "Timeout" | Proxy 200 OK |
| Blocked/safe URL | ❌ Validation fail | Error 403 |

## Pitfalls

- **Most modern sites are SPAs**: wget can't snapshot JS-rendered content. The proxy fallback is essential — explain this to the user upfront.
- **IPFS gateway timeout**: First request to an unpinned CID triggers IPFS retrieval from the network, which can take 5-30s. Pin immediately after adding.
- **No unlimited storage**: IPFS repo has a 50GB max by default. Monitor with `ipfs stats repo`. The snapshot engine creates temp files in `/tmp/`.
- **CID version**: Use `--cid-version=1` for `ipfs add` to get modern CIDs (bafy... prefix). CIDv0 (Qm... prefix) is deprecated for new content.
- **Cloudflare proxy + Let's Encrypt**: For domains behind Cloudflare, Caddy auto-issues certs via HTTP-01 challenge through the proxy. Works if port 80 is open. Cert appears in `/var/lib/caddy/.local/share/caddy/certificates/`.
- **No client IP leak**: The proxy route uses `httpx.AsyncClient` which doesn't forward client IP. The IPFS gateway serves from the local node only.
- **Old domain redirect**: When changing subdomains, add a 308 redirect block in Caddyfile:
  ```
  old-domain.com {
      tls admin@example.com
      redir https://new-domain.com{uri} 308
  }
  ```

## Admin Commands

```bash
# Check IPFS status
ipfs id
ipfs pin ls --type=recursive | wc -l
ipfs stats repo

# Manually snapshot a URL
curl -X POST http://localhost:8766/ipfs/snapshot -d "url=https://example.com"

# List all snapshots
curl http://localhost:8766/ipfs/snapshot/list

# Pin a CID
curl -X POST http://localhost:8766/ipfs/pin/{cid}

# Trigger auto-snapshot (via admin page)
curl http://localhost:8766/admin/auto-snapshot

# Check service logs
journalctl -u ai-links.service --no-pager -n 30
```
