# Caddy-Defender WAF Module

[caddy-defender](https://github.com/JasonLovesDoggo/caddy-defender) is a Web Application Firewall (WAF) module for Caddy. It provides rate limiting, request inspection, and malicious agent blocking.

## Installation via xcaddy

```bash
# 1. Install xcaddy
go install github.com/caddyserver/xcaddy/cmd/xcaddy@latest
export PATH=$PATH:$(go env GOPATH)/bin

# 2. Build Caddy with defender module
cd /tmp
xcaddy build \
  --with github.com/JasonLovesDoggo/caddy-defender@latest

# 3. Verify binary built
test -f /tmp/caddy

# 4. Backup and replace existing Caddy
cp /usr/bin/caddy /usr/bin/caddy.bak.$(date +%Y%m%d)
cp /tmp/caddy /usr/bin/caddy
```

## Configuration

Add a global options block at the top of your Caddyfile with defender settings:

```
{
    defender {
        inspect
        rate_limit 200 1m 10m
        block_bad_agents
    }
}

:80 {
    respond "Hello from Caddy with defender WAF"
}
```

### Defender Config Directives

| Directive | Description |
|-----------|-------------|
| `inspect` | Enable request inspection |
| `rate_limit <requests> <window> <ban_duration>` | Rate limiting: e.g. `200 1m 10m` = 200 req/min, 10m ban |
| `block_bad_agents` | Block known malicious user agents |

## Verification

```bash
# Confirm defender module is compiled in
caddy list-modules | grep defender

# Test HTTP serving
curl -s -o /dev/null -w "%{http_code}" http://localhost:80/
```

## Notes

- `xcaddy build` may fail transiently on first attempt (exit code 1) due to Go module download issues. Retrying typically succeeds.
- The Caddyfile at `/etc/caddy/Caddyfile` may be empty initially — create from scratch if so.
- Use `caddy reload` for zero-downtime config reloads; use `caddy start` for initial start after installation.
- If running on privileged ports (< 1024), ensure `setcap cap_net_bind_service=+ep /usr/bin/caddy` is set.
