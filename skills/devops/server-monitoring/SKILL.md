---
name: server-monitoring
category: devops
description: Install, configure, and manage self-hosted server monitoring tools (Beszel, Vigil) — Docker Compose setup, Go binary deployment, Caddy reverse proxy with subpath, agent deployment, user creation.
trigger: user asks to install a monitoring tool, set up Beszel, add server monitoring, or configure dashboard access
---

# Server Monitoring Setup

Install and configure self-hosted server monitoring solutions (primarily [Beszel](https://github.com/henrygd/beszel)).

## Prerequisites

- Docker and Docker Compose installed
- Caddy (or similar reverse proxy) running
- Domain configured for the server

## Beszel Hub Installation (Docker Compose)

1. Create the compose file at `/opt/beszel/docker-compose.yml`:

```yaml
services:
  beszel:
    image: henrygd/beszel
    container_name: beszel
    restart: unless-stopped
    environment:
      - APP_URL=https://yourdomain.com/<subpath>
    ports:
      - 127.0.0.1:8091:8090       # bind to localhost only if behind reverse proxy
    volumes:
      - ./beszel_data:/beszel_data
```

2. Start the container:
```bash
cd /opt/beszel && docker compose up -d
```

3. Verify: `curl -s http://localhost:8091` should return HTTP 200

## Caddy Reverse Proxy with Subpath

When proxying under a subpath (e.g., `domain.com/z/`), add to the Caddy site block:

```
handle_path /z/* {
    reverse_proxy localhost:8091
}
redir /z /z/ 308
```

The `APP_URL` environment variable in the Docker container must include the subpath so Beszel generates correct base paths in its frontend.

## First Admin Account Creation

On first visit to the Beszel URL, a registration form appears:

1. Navigate to the hub URL in a browser
2. Enter Email, Password, and Confirm Password
3. Click "Create account"
4. The dashboard loads — you're logged in as admin

> **API note**: Beszel runs on PocketBase internally. Direct API user creation (`POST /api/collections/users/records`) returns 403 ("Only superusers can perform this action") before the first account is created. The first admin must be created via the web UI.

## Adding Systems (Agents)

After logging into the hub:

1. Click **"Add System"** button in the top bar
2. Choose installation method (Docker / Binary)
3. Copy the generated command/compose snippet
4. Run it on the target server
5. The system appears in the dashboard within seconds

### Agent Connection Modes

Beszel supports two connection modes:

| Mode | Direction | Config needed |
|------|-----------|--------------|
| **SSH** (default) | Hub → Agent | `KEY` + `LISTEN`. Hub connects to agent at host:port. |
| **WebSocket** (recommended for Docker) | Agent → Hub | `KEY` + `HUB_URL` + `TOKEN`. Agent proactively connects to hub. |

For Docker-on-Docker (hub and agent on same host), **WebSocket mode is more reliable** because the hub container often cannot reach the agent's host IP directly.

### Multi-Server Agent Deployment

When deploying agents on multiple remote servers, the standard workflow:

1. **Hub → Add System** (web UI): fill in Name + Host/IP → dialog generates a key+token pair
2. **Before clicking "Add System"**, note the Token value from the dialog
3. SSH to the target server and install the agent with that Token
4. Wait for the agent's WebSocket to connect (check `docker logs beszel-agent`)
5. **Then** click **"Add System"** in the hub to save the system record

> **⏱ Token sync timing**: The token shown in the dialog is already generated on the server. If you click "Add System" first, then update the agent's token, the agent gets 401 on its first retry (~10s interval). **Best practice**: update agent's docker-compose with the token → `docker compose up -d --force-recreate beszel-agent` → wait for `WebSocket connected` log → THEN click "Add System". The agent's retry succeeds once the token is saved.

### SSH Agent Deployment Command Template

```bash
ssh <user>@<host> [-p <port>] "mkdir -p /opt/beszel && cat > /opt/beszel/docker-compose.yml << 'EOF'
services:
  beszel-agent:
    image: henrygd/beszel-agent
    container_name: beszel-agent
    restart: unless-stopped
    network_mode: host
    volumes:
      - /var/run/docker.sock:/var/run/docker.sock:ro
    environment:
      LISTEN: 45876
      KEY: \"<hub-public-key>\"
      HUB_URL: \"https://domain.com/<subpath>\"
      TOKEN: \"<token-from-dialog>\"
EOF
cd /opt/beszel && docker compose up -d"
```

> ⚠️ `docker compose up -d` pulls images (may be slow). In Hermes terminal, use `background=true` for this command.

### Agent Log Diagnostics

```bash
docker logs beszel-agent --tail 5
# ✅ "WebSocket connected host=..." + "Stopping SSH server" → connected
# ❌ "unexpected status code: 401" → token mismatch
# ⚠️ "HUB_URL environment variable not set" → running in SSH mode
```

### Local Agent via Docker Compose

Add alongside the hub service in the same compose file (for monitoring the hub's own host):

```yaml
beszel-agent:
  image: henrygd/beszel-agent
  container_name: beszel-agent
  restart: unless-stopped
  network_mode: host
  volumes:
    - /var/run/docker.sock:/var/run/docker.sock:ro
  environment:
    KEY: "<public key from hub>"
    LISTEN: 45876                   # PORT is deprecated, use LISTEN
    HUB_URL: "https://domain.com/z" # required for WebSocket mode
    TOKEN: "<token from hub>"       # required for WebSocket mode
```

> **LISTEN vs PORT**: `PORT` is deprecated. `LISTEN` is the current env var name.

### Key + Token Sync

When reusing an existing agent key (not using the auto-generated one):

1. Open **"Add System"** dialog — key+token pair is pre-generated
2. If **Public Key** already matches your agent's key, good
3. Copy the **Token** value from the dialog
4. Update `TOKEN:` in the agent's docker-compose, then `docker compose up -d --force-recreate beszel-agent`
5. Then click **"Add System"** to save the system record
6. Agent's WebSocket retries (~10s interval) succeed once the token is in the DB

### Diagnosing Agent Issues

```bash
docker logs beszel-agent --tail 20

# Success → "INFO WebSocket connected host=..."
#            "INFO Stopping SSH server"
# 401     → Token mismatch. Update TOKEN or re-add system.
# No HUB_URL → Running in SSH mode. Hub will connect to agent.
```

### Managing via PocketBase API

Beszel uses PocketBase internally. Systems, users, config are PocketBase collections:

```bash
# Auth
TOKEN=$(curl -s -X POST "https://domain.com/z/api/collections/users/auth-with-password" \
  -H "Content-Type: application/json" \
  -d '{"identity":"admin@...","password":"..."}' | python3 -c "import sys,json;print(json.load(sys.stdin)['token'])")

# List systems
curl -s -H "Authorization: Bearer $TOKEN" "https://domain.com/z/api/collections/systems/records"

# Update system host
curl -s -X PATCH "https://domain.com/z/api/collections/systems/records/<id>" \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"host":"172.20.0.1"}'

# Delete system
curl -s -X DELETE "https://domain.com/z/api/collections/systems/records/<id>" \
  -H "Authorization: Bearer $TOKEN"
```

## Pitfalls

- **Port conflicts**: Beszel defaults to port 8090. If already in use (e.g., PocketBase), map to a different port internally and via reverse proxy.
- **Subpath misconfiguration**: Without the correct `APP_URL` and `handle_path`, CSS/JS assets fail to load because BASE_PATH defaults to `/`.
- **First admin via API**: You cannot create the first Beszel admin account via the PocketBase API — it must be done through the web UI registration form.
- **Caddy redirect order**: Add the `handle_path /z/*` block **before** the default catch-all handler, and add a `redir /z /z/ 308` for the trailing slash.
- **Docker restarts**: Using `kill -9` on Openclaw gateway doesn't work because it has a built-in supervisor that auto-restarts it. Use `systemctl --user restart openclaw-gateway.service` instead.
- **iptables DNAT causing Beszel ↔ PocketBase port confusion**: When both Beszel (Docker, mapped to host:8091) and native PocketBase (port 8090) run on the same server, an `iptables DNAT` rule may redirect host port 8091 to a docker-bridge IP:8090. This means `/_/` URLs served by Beszel's reverse proxy may actually hit PocketBase's admin UI instead of a Beszel route. Diagnostics:
  ```bash
  # Check for DNAT rules on monitoring ports
  iptables -t nat -L -n | grep 809
  # DNAT ... tcp dpt:8091 to:172.20.0.2:8090  → 8091 redirected to container
  # Verify what IP:port Beszel container actually uses
  docker inspect beszel --format '{{.Name}} {{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}'
  ```
  The `/_/` path is PocketBase's admin dashboard path. If you see PocketBase login at a Beszel subpath, an iptables DNAT rule is likely redirecting the traffic, not a routing bug.

## References

See `references/beszel-session-details.md` for configuration specifics from a real deployment.

## Vigil — Lightweight Go Binary Monitor

[Vigil](https://github.com/baudsmithstudios/vigil) is a single-binary system monitor (~20 MB Docker, ~15 MB native binary) for lightweight host monitoring. Unlike Beszel's Hub+Agent architecture, Vigil is a **single process** that runs on one host and collects locally.

### When to Use Vigil vs Beszel

| Tool | Best For | Architecture | RAM |
|------|---------|-------------|-----|
| **Beszel** | Multi-server monitoring (hub + agents) | Hub + Agent (WebSocket/SSH) | ~100 MB |
| **Vigil** | Single-server, ultra-light, TUI dashboard | Single binary, SQLite | ~2 MB |

### Binary Installation (No Docker)

```bash
# 1. Find the latest Linux amd64 binary
RELEASE_URL=$(curl -sL "https://api.github.com/repos/baudsmithstudios/vigil/releases/latest" | \
  python3 -c "import json,sys; [print(a['browser_download_url']) for a in json.load(sys.stdin)['assets'] if 'linux_amd64' in a['name']]")

# 2. Download and install
cd /opt && mkdir -p vigil && cd vigil
curl -sL "$RELEASE_URL" -o vigil.tar.gz
tar xzf vigil.tar.gz
chmod +x vigil
mv vigil /usr/local/bin/vigil

# 3. Create config
mkdir -p /root/vigil/data
cat > /root/vigil/config.toml << 'TOML'
db_path = "/root/vigil/data/vigil.db"
interval = "10s"
retention = "720h"
theme = "dark"
[docker]
socket = "/var/run/docker.sock"
[[alerts]]
metric = "cpu_percent"
threshold = 90.0
above = true
message = "CPU 90% 초과"
[[alerts]]
metric = "mem_percent"
threshold = 90.0
above = true
message = "메모리 90% 초과"
TOML

# 4. Run as systemd service
cat > /etc/systemd/system/vigil.service << 'SERVICE'
[Unit]
Description=Vigil System Monitor
After=network.target
[Service]
ExecStart=/usr/local/bin/vigil --config /root/vigil/config.toml --headless
Restart=always
RestartSec=5
WorkingDirectory=/root/vigil
[Install]
WantedBy=multi-user.target
SERVICE
systemctl daemon-reload && systemctl enable --now vigil

# 5. Verify
systemctl status vigil --no-pager
vigil --config /root/vigil/config.toml --once --json | python3 -c "import json,sys; d=json.load(sys.stdin); print(f'CPU: {d[\"cpu\"][\"percent_total\"]}% | RAM: {d[\"memory\"][\"percent\"]}% | DISK: {d[\"disks\"][0][\"percent\"]}%')"
```

### Config Format Rules

| Field | Type | Example | Notes |
|-------|------|---------|-------|
| `interval` | duration string | `"10s"`, `"5m"` | Must include unit (s/m/h). `10` fails with "missing unit" |
| `retention` | duration string | `"720h"` | 30 days |
| `[[alerts]]` | table array | See above | NOT `[alerts]` — must use `[[alerts]]` TOML syntax |
| `docker.socket` | string | `"/var/run/docker.sock"` | Empty = disabled; absolute path required |
| `db_path` | string | `"/data/vigil.db"` | Defaults to `/data/vigil.db` |

### Collected Metrics

- **CPU**: per-core percent, total percent, user/system/iowait/idle
- **Memory**: total/used/available/cached/buffers, swap stats
- **Disk**: mount-level usage %, per-device I/O rates and latency
- **Network**: per-interface bytes/errors/drops
- **Docker containers**: per-container CPU%, memory, status
- **Load**: 1/5/15 min averages
- **Temperature**: system thermals (if available)

### Alerts

Configured via `[[alerts]]` TOML table arrays with threshold, direction (`above`), message, and optional `delta_threshold` / `sustained_ticks`. Alerts are logged to SQLite and can be sent via Discord webhook, generic webhook, or ntfy.sh.

### Pitfalls

- **`interval = 10` without unit fails** — Always use duration format (`"10s"`)
- **`[alerts]` instead of `[[alerts]]` fails** — Alerts is a TOML array of tables, not a section
- **Dashboard is TUI-only** — Vigil's UI is a terminal dashboard (bubbletea). For headless collection, use `--headless` flag. For JSON output, use `--once --json`.
- **vcgencmd warnings on non-Pi** — Vigil probes Raspberry Pi throttle/voltage state. Non-Pi systems show harmless `exec: "vcgencmd" not found` warnings in --once output. These are safe to ignore.
