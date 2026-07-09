# Obsidian LiveSync with CouchDB (Docker)

Unlike the WebDAV approach (rclone serve webdav), Obsidian LiveSync uses **CouchDB** as its sync backend. The Self-hosted LiveSync plugin connects directly to CouchDB, providing real-time bidirectional sync with conflict resolution.

## Architecture

```
Obsidian (Windows/Mac/Phone)
  │  HTTPS + Basic Auth
  ▼
Caddy (reverse proxy, Cloudflare SSL)
  │
  ▼
CouchDB 3.x (Docker, port 5984)
  │
  ▼
/var/lib/couchdb/ (data volume)
```

## Prerequisites

- Server with Docker installed
- Domain/subdomain DNS pointing to server (e.g., `livesync.example.com`)
- Cloudflare proxying the domain (orange cloud)
- Caddy running on the server

## Setup Procedure

### 1. Create CouchDB Docker Container

```bash
# Create data directories
mkdir -p /var/lib/couchdb/data /var/lib/couchdb/config

# Start CouchDB 3.x
docker run -d \
  --name couchdb-for-ols \
  --restart unless-stopped \
  -p 127.0.0.1:5984:5984 \
  -e COUCHDB_USER=olsadmin \
  -e COUCHDB_PASSWORD="<strong-password>" \
  -v /var/lib/couchdb/data:/opt/couchdb/data \
  -v /var/lib/couchdb/config:/opt/couchdb/config \
  couchdb:3.5.1
```

**Key flags:**
- `--restart unless-stopped` — auto-restart after reboot
- `-p 127.0.0.1:5984:5984` — bind to localhost ONLY (Caddy proxies from outside)
- `COUCHDB_USER` / `COUCHDB_PASSWORD` — creates the admin user on first boot

### 2. Create CouchDB Database

```bash
# Wait for CouchDB to start
sleep 5

# Create the database
curl -s -u "olsadmin:<password>" \
  -X PUT http://127.0.0.1:5984/obsidian-livesync

# Verify
curl -s -u "olsadmin:<password>" \
  http://127.0.0.1:5984/_all_dbs
# → ["obsidian-livesync"]
```

### 3. Configure Caddy Reverse Proxy

Add to `/etc/caddy/Caddyfile`:

```caddy
livesync.example.com {
    tls /etc/letsencrypt/live/example.com/fullchain.pem /etc/letsencrypt/live/example.com/privkey.pem

    reverse_proxy localhost:5984

    encode gzip zstd
}
```

**About `tls internal` vs Let's Encrypt:**
- If behind Cloudflare (orange cloud), `tls internal` works (self-signed for Cloudflare→origin, Cloudflare provides valid cert to browser)
- If using a Let's Encrypt cert from another domain, reference it with `tls /path/to/fullchain.pem /path/to/privkey.pem`
- Caddy runs as the `caddy` user — ensure cert directories are readable:
  ```bash
  chmod 755 /etc/letsencrypt /etc/letsencrypt/live /etc/letsencrypt/archive
  ```

Reload Caddy:

```bash
caddy fmt --overwrite /etc/caddy/Caddyfile
caddy validate --config /etc/caddy/Caddyfile
systemctl reload caddy
```

### 4. Generate Setup URI

The Setup URI encodes all connection details into one string for the Obsidian plugin:

```
https://olsadmin:<password>@livesync.example.com/obsidian-livesync
```

Components:
| Part | Value |
|------|-------|
| Protocol | `https://` |
| Username | `olsadmin` |
| Password | `<the password you set>` |
| Host | `livesync.example.com` |
| Database | `obsidian-livesync` |

### 5. Configure Obsidian (Client Side)

On the Windows/macOS Obsidian app:

1. **Community Plugins** → Search & install **Self-hosted LiveSync**
2. Enable the plugin
3. Open plugin settings
4. Click **"Use Setup URI (Recommended)"** — this is the first option in the dialog
5. Paste the URI: `https://olsadmin:<password>@livesync.example.com/obsidian-livesync`
6. Click **"Connect/Confirm"**
7. The plugin will verify connectivity and start syncing

### 6. Verify

```bash
# Server-side health check
curl -s -u "olsadmin:<password>" https://livesync.example.com/
# → {"couchdb":"Welcome","version":"3.5.1",...}

# CouchDB health
curl -s -u "olsadmin:<password>" https://livesync.example.com/_up
# → {"seeds":{},"status":"ok"}

# Check database
curl -s -u "olsadmin:<password>" https://livesync.example.com/obsidian-livesync
# → {"db_name":"obsidian-livesync","doc_count":...,"update_seq":...}
```

## Monitoring

```bash
# Docker container status
docker ps --filter name=couchdb-for-ols --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"

# CouchDB logs
docker logs --tail 20 couchdb-for-ols

# Disk usage of CouchDB data
du -sh /var/lib/couchdb/
```

## Common Pitfalls

### ❌ Cloudflare SSL mode mismatch
If Cloudflare is on **Full (Strict)** mode and your origin uses `tls internal` (self-signed), you'll get **525 SSL Handshake Failed**.
- **Fix:** Change Cloudflare SSL/TLS mode to **Full** (not Full Strict), OR use a valid Let's Encrypt cert.

### ❌ CouchDB refuses connections (ECONNREFUSED)
Usually means CouchDB hasn't finished starting or the Docker container is down.
- **Check:** `docker ps | grep couchdb`
- **Logs:** `docker logs couchdb-for-ols`

### ❌ "401 Unauthorized" in Obsidian plugin
Wrong username or password in the Setup URI.
- **Verify credentials:** Test with curl:
  ```bash
  curl -s -u "olsadmin:<password>" http://127.0.0.1:5984/
  ```
  If this works but the domain doesn't → Caddy auth stripping or path issue.

### ❌ "Could not reach server" in plugin
The Obsidian plugin cannot connect to the Caddy proxy.
- **Check HTTPS:** `curl -s -o /dev/null -w "%{http_code}" https://livesync.example.com/`
- **Check DNS:** `dig livesync.example.com +short`
- **Check Cloudflare:** Ensure orange cloud is enabled for the subdomain
- **Check Caddy:** `systemctl status caddy | tail -5`

### ❌ Sync is slow or documents not appearing
- CouchDB uses eventual consistency — changes propagate within seconds
- Check the LiveSync plugin's **"Check status"** feature
- Ensure both devices are on the same CouchDB database name

### ❌ High memory usage alarm in CouchDB logs
CouchDB 3.x may trigger `system_memory_high_watermark` alarms when the server has limited RAM (< 2GB free). This is a warning, not an error — CouchDB adjusts memory usage. If persistent, consider adding swap or increasing RAM.
