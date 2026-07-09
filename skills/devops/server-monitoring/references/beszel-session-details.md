# Beszel Deployment — privseai.com (Session May 2026)

## Configuration

| Setting | Value |
|---------|-------|
| Server IP | 185.55.243.225 (225server) |
| Hostname | privseai |
| Hub Port (internal) | 8091 (mapped from container 8090) |
| Hub URL | https://privseai.com/z/ |
| APP_URL | `https://privseai.com/z` |
| Subpath | `/z/` |
| Version | 0.18.7 |
| Admin Email | koraussie@gmail.com |\n\n## Monitored Servers\n\n| Server | IP | Hostname | OS | Agent Port | Connection |\n|--------|-----|----------|----|-----------|------------|\n| 225server (hub) | 185.55.243.225 | privseai | Ubuntu | 45876 | WebSocket (local Docker) |\n| 110server | 185.55.240.110 | p2p | Ubuntu | 45876 | WebSocket (SSH key auth, port 2222) |\n| VPS3 | 15.204.211.233 | vps-6fc99282 | Ubuntu 24.04 | 45876 | WebSocket (SSH password + port 2222, user=ubuntu) |\n\n## Agent Keys & Tokens\n\nAll agents use the same hub public key but each gets a unique token:\n\n| Server | Token |\n|--------|-------|\n| 225server | `d009b254-ee36-4089-bbc0-83a66b1f078a` |\n| 110server | `732271c4-b56a-4a82-baa4-fc69f54fd50d` |\n| VPS3 | `89d4adff-d70b-4d44-820c-83c34185d848` |

## Docker Compose (`/opt/beszel/docker-compose.yml`)

```yaml
services:
  beszel:
    image: henrygd/beszel
    container_name: beszel
    restart: unless-stopped
    environment:
      - APP_URL=https://privseai.com/z
    ports:
      - 127.0.0.1:8091:8090
    volumes:
      - ./beszel_data:/beszel_data

  beszel-agent:
    image: henrygd/beszel-agent
    container_name: beszel-agent
    restart: unless-stopped
    network_mode: host
    volumes:
      - /var/run/docker.sock:/var/run/docker.sock:ro
    environment:
      LISTEN: 45876
      KEY: "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIIni3gFwPYjM1SycDo+BDdsBhASFn617InnkPRzdLZrW"
      HUB_URL: "https://privseai.com/z"
      TOKEN: "d009b254-ee36-4089-bbc0-83a66b1f078a"
```

## Caddy Block (in `/etc/caddy/Caddyfile.part`)

Added to the `privseai.com` site block, before the default Flutter SPA handler:

```
# ── Beszel Server Monitoring (/z) ──
handle_path /z/* {
    reverse_proxy localhost:8091
}
redir /z /z/ 308
```

## Verified Behaviour

- `curl -sL -H "Host: privseai.com" http://localhost/z/` → serves Beszel HTML with `BASE_PATH: "/z/"` and `HUB_URL: "https://privseai.com/z"`
- `/z/login` returns HTTP 200 with login form
- Admin registration completed via browser web UI (not API)
- Docker data persists at `/opt/beszel/beszel_data/`

## Caddy Crash Recovery (May 26 2026)

Caddy was killed (SIGKILL by OOM or other process) and couldn't restart because nginx was occupying port 80 and 443:

```bash
# Symptom
journalctl -u caddy -n 10
# → "listen tcp :443: bind: address already in use"
# → "listen tcp :80: bind: address already in use"

# Check who's on the ports
ss -tlnp | grep -E ':80 |:443 '

# Fix: stop nginx, start caddy
systemctl stop nginx
systemctl start caddy

# After Caddy is up, verify
ss -tlnp | grep caddy
# → port 80 (HTTP redirect) + port 443 (HTTPS) bound
```

After Caddy restart, Beszel agent automatically reconnected via WebSocket (no manual intervention needed).

## iptables DNAT Discovery

Beszel Docker container (`henrygd/beszel`) maps host:8091 → container:8090. An **iptables DNAT rule** unexpectedly redirects host port 8091 to the Docker bridge IP (172.20.0.2:8090):

```bash
iptables -t nat -L -n | grep 809
# DNAT  tcp  --  0.0.0.0/0  127.0.0.1  tcp dpt:8091 to:172.20.0.2:8090
```

This causes `/_/` paths at Beszel's URL to serve **PocketBase** admin HTML instead of a Beszel route. Beszel's root `/` correctly serves Beszel HTML. The DNAT rule appears to be auto-created by Docker's port publishing when the native PocketBase (also on 8090) creates a conflicting route.

**Takeaway**: If your Beszel hub is at a subpath like `/z/` and some paths serve PocketBase content, check for iptables DNAT rules redirecting the backend port.

## Openclaw Gateway

- Managed via systemd user service
- Service name: `openclaw-gateway.service`
- Restart: `systemctl --user restart openclaw-gateway.service`
- Port: 18789
- Auth token: `dada-clawx-2024`
- Uses a built-in supervisor that auto-restarts the process on crash
