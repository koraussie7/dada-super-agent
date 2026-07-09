# Identifying Active Backend for a Domain

When the same domain has multiple potential backends (Docker container, standalone PHP app, static files), the Caddyfile is the single source of truth for which one is serving the domain.

## Common Scenario

Multiple web app implementations exist on the same server:

| Implementation | Location | Access |
|---------------|----------|--------|
| Docker WordPress | `127.0.0.1:8084` | Internal port |
| Standalone PHP+SQLite | `/var/www/store/` | Caddy `php_fastcgi` |
| Docker nginx (Mastodon) | `127.0.0.1:3000` | Internal port |

Only the Caddyfile determines which one is publicly accessible.

## Debugging Which Backend is Active

### 1. Check the Caddyfile

```bash
grep -n "domain.com" /etc/caddy/Caddyfile*
```

If the domain exists in a Caddyfile block, it shows the backend:

```caddy
example.com {
    root * /var/www/store          # → PHP app
    php_fastcgi unix//run/php/php8.3-fpm.sock
    file_server
}
```

vs.

```caddy
example.com {
    reverse_proxy localhost:8084   # → Docker container
}
```

### 2. Check for Duplicate/Conflicting Configs

```bash
# Search ALL files in /etc/caddy/ for the domain
grep -rn "example.com" /etc/caddy/

# Check if the domain appears in UNIMPORTED files
ls /etc/caddy/*.bak 2>/dev/null
grep -l "example.com" /etc/caddy/*.bak 2>/dev/null
```

### 3. Verify with curl

```bash
# Direct to the suspected backend
curl -sI http://127.0.0.1:8084/ | head

# Through Caddy on localhost
curl -sI --resolve example.com:443:127.0.0.1 https://example.com/ | head
```

### 4. Check If Docker is Even Involved

```bash
# See what Docker is running
docker ps | grep example

# Check if any Docker container has port mapping on the relevant port
docker port container-name
```

## Real Example

From a session where `k-store.privseai.com` showed unexpected content:

```bash
grep -n "k-store" /etc/caddy/Caddyfile
# Result: k-store.privseai.com → root */var/www/store + php_fastcgi

# NOT the Docker WordPress at 127.0.0.1:8084
```

The standalone PHP app at `/var/www/store/` was the active backend, not the Docker WordPress setup that had been configured separately.
