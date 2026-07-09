# Cloudflare + Caddy Deployment for OTT Media Site

Deploy the OTT FastAPI site behind Caddy + Cloudflare for HTTPS, proxy, and domain management.

## Architecture

```
User → Cloudflare (proxy) → Caddy (reverse proxy) → FastAPI (localhost:PORT)
```

## Prerequisites

- Domain with nameservers pointed to Cloudflare
- Cloudflare proxy enabled (orange cloud)
- Cloudflare SSL/TLS set to **Full (strict)**
- Caddy installed on the server

## Step-by-Step

### 1. Caddy Configuration

Create a Caddyfile for your domain:

```
ontvkorea.com {
    tls admin@example.com
    header Access-Control-Allow-Origin "*"
    
    handle {
        reverse_proxy localhost:8070
    }
}
```

- Import this from the main Caddyfile: `import Caddyfile.mysite`
- The `reverse_proxy` target is the local port where FastAPI runs

### 2. Reload Caddy

```bash
sudo caddy reload --config /etc/caddy/Caddyfile
```

### 3. Cloudflare SSL/TLS Setting

- Dashboard → SSL/TLS → Overview
- Set to **Full (strict)**
- This ensures Cloudflare connects to your server via HTTPS, and Caddy's TLS cert is verified
- **Flexible** mode causes infinite redirect loops if Caddy redirects HTTP→HTTPS

### 4. Verify the Chain

```bash
# Test locally (bypass Cloudflare)
curl -s http://localhost:8070/ | head -5

# Test through Cloudflare (external)
curl -s https://yourdomain.com/ | head -5

# Check HTTP status
curl -so /dev/null -w "HTTP %{http_code}" https://yourdomain.com/
```

## Pitfalls

### Port Conflict
The default port 8000 is often used by other services (DADA-AI, Hermes gateway, etc.). Check before starting:

```bash
lsof -i :8000
ss -tlnp | grep 8000
```

Use an alternative port (8070, 8080, 8001) and update `.env`:
```
PORT=8070
```

### Venv Python Issue
When running the server via background process, the system-level `python3` may not have the required packages. Always use the explicit venv path:

```bash
# ❌ May use system python3 without deps
python3 main.py

# ✅ Use venv python explicitly
/root/.hermes/hermes-agent/venv/bin/python3 main.py

# With port override
PORT=8070 /root/.hermes/hermes-agent/venv/bin/python3 main.py
```

### Cloudflare Flexible Mode Loop
If Cloudflare SSL/TLS is set to **Flexible**:
- Cloudflare connects to your server via HTTP (port 80)
- Caddy sees HTTP and sends a 308 redirect to HTTPS
- Cloudflare receives the redirect and follows it... back to HTTP
- Infinite redirect loop

Fix: Change Cloudflare SSL/TLS to **Full (strict)**.
