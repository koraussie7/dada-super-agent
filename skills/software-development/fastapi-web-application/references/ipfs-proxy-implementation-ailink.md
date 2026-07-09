# IPFS + Proxy Implementation: ailink.privseai.com

Full implementation of an IPFS snapshot engine + privacy proxy for an AI tools directory site.

## Architecture

```
Cloudflare proxied → Caddy :443 → FastAPI :8766
                                     │
                                     ├── /proxy?url=X    → httpx → target (privacy forward)
                                     ├── /ipfs/snapshot   → wget → ipfs add → pin
                                     ├── /ipfs-gw/{cid}   → httpx → local ipfs gateway :8082
                                     └── /ipfs/tool       → converter UI page
```

## Key Files

| Path | Purpose |
|------|---------|
| `/var/www/ai-links/main.py` | FastAPI app with all IPFS + proxy routes |
| `/var/www/ai-links/database.py` | SQLite schema + tracking for snapshots |
| `/var/www/ai-links/templates/ipfs_tool.html` | URL → IPFS converter UI |
| `/var/www/ai-links/templates/base.html` | Nav link to IPFS tool |
| `/var/www/ai-links/templates/index.html` | IPFS hover badges on link cards |
| `/var/www/ai-links/templates/admin.html` | Snapshot stats in admin panel |
| `/etc/caddy/Caddyfile` | Domain config + redirect from old domain |

## IPFS Node

- Binary: `/usr/local/bin/ipfs` (kubo v0.32.0)
- API: `127.0.0.1:5001`
- Gateway: `127.0.0.1:8082`
- Peer ID: `12D3KooWHpHy7vo7dH6yJYczw45tzsVzkYu3TZDqADewYjPSdmwa`
- Storage: 50GB max, ~300MB used
- Service: systemd `ipfs.service`

## DB Schema

```sql
-- Main links table
CREATE TABLE links (id INTEGER PRIMARY KEY AUTOINCREMENT,
    category TEXT, name TEXT, url TEXT, description TEXT, tags TEXT,
    thumbnail_url TEXT, is_featured INTEGER DEFAULT 0,
    click_count INTEGER DEFAULT 0,
    created_at TEXT DEFAULT (datetime('now')),
    updated_at TEXT DEFAULT (datetime('now'))
);

-- IPFS snapshot tracking
CREATE TABLE ipfs_snapshots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    original_url TEXT NOT NULL,
    cid TEXT,
    status TEXT DEFAULT 'pending',  -- pending|processing|completed|failed
    ipfs_url TEXT, gateway_url TEXT,
    is_pinned INTEGER DEFAULT 0,
    message TEXT DEFAULT '',
    created_at TEXT DEFAULT (datetime('now'))
);
```

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/proxy?url=X` | Privacy proxy — client IP hidden |
| GET | `/ipfs/tool` | Converter UI page |
| POST | `/ipfs/snapshot` | URL → IPFS snapshot |
| GET | `/ipfs/snapshot/list` | All snapshot history |
| GET | `/ipfs/snapshot/{id}` | Single snapshot detail |
| GET/POST | `/ipfs/pin/{cid}` | Pin CID to local node |
| GET | `/ipfs-gw/{cid}` | Serve IPFS content (same origin) |
| GET | `/click/{id}` | Original URL redirect |
| GET | `/click-safe/{id}` | IPFS-first, then proxy |

## Snapshot Behavior

| Page Type | Result | Why |
|-----------|--------|-----|
| Static HTML (example.com) | ✅ IPFS CID returned | wget downloads full page |
| SPA (claude.ai, openai.com) | ❌ "No HTML - dynamic page" | JS-rendered, no static HTML |
| Proxy fallback | ✅ Always works | Proxy passes through to live site |

## Cron Job

- Schedule: Every 6 hours
- Action: Snapshot up to 5 links without existing snapshots
- Deliver: Local (no notification)

## Caddy Config

```caddy
ailink.privseai.com {
    tls admin@privseai.com
    reverse_proxy localhost:8766
    encode gzip zstd
}

ai-links.privseai.com {
    tls admin@privseai.com
    redir https://ailink.privseai.com{uri} 308
}
```

## Key Lessons

1. `update_snapshot()` must auto-calculate `ipfs_url`/`gateway_url` when `cid` is set — otherwise these fields stay empty in the DB.
2. For Cloudflare-proxied domains, Let's Encrypt certs are issued via HTTP-01 through Cloudflare — no special config needed. `caddy reload` after adding the domain.
3. The cert may already be issued (by a previous reload) but inactive until Caddy reloads. Always `caddy reload` after a config change.
4. Most modern AI tool sites are SPAs and can't be snapshotted with wget — the proxy fallback is essential.
5. IPFS pinning after every snapshot prevents garbage collection.
