# caddy-defender Installation (Caddy WAF Module)

## Overview

**caddy-defender** ([github.com/JasonLovesDoggo/caddy-defender](https://github.com/JasonLovesDoggo/caddy-defender)) is a Caddy v2 module that adds WAF-level request inspection, rate limiting, IP block/allow lists, user-agent filtering, and optional CAPTCHA challenges.

It turns Caddy into a web application firewall and anti-abuse gateway.

## Features

| Feature | Description |
|---------|-------------|
| Request inspection | SQLi, XSS, path traversal, command injection pattern detection in query strings, headers, POST bodies |
| Rate limiting | Per-IP request counting with configurable thresholds, burst sizes, ban durations |
| IP block/allow lists | CIDR support, custom error pages for blocked IPs |
| User-agent blocking | Block known bad or empty user-agent strings |
| CAPTCHA challenge | Google reCAPTCHA challenge for rate-limited or suspicious visitors |
| Prometheus metrics | Request counts, blocks, rate-limit hits |
| Custom response pages | Fully customizable HTML for bans, CAPTCHA, inspection failures |
| Lua scripting | Custom Lua scripts in request flow (advanced) |

## Installation

caddy-defender must be compiled into a custom Caddy binary using `xcaddy`:

```bash
# 1. Install xcaddy
go install github.com/caddyserver/xcaddy/cmd/xcaddy@latest
export PATH=$PATH:$(go env GOPATH)/bin

# 2. Build custom Caddy with caddy-defender
xcaddy build \
  --with github.com/JasonLovesDoggo/caddy-defender@latest

# 3. Install (assuming current Caddy at /usr/bin/caddy)
cp /usr/bin/caddy /usr/bin/caddy.backup  # backup
cp /tmp/caddy /usr/bin/caddy             # swap

# 4. Verify
caddy list-modules | grep defender
# Should show the defender module
```

### Prerequisites

- **Go 1.21+** — for building with xcaddy
- **Caddy v2.7+** — base server
- **xcaddy** — Go-based build tool

### Docker Build

```dockerfile
FROM caddy:builder AS builder
RUN xcaddy build v2.7.6 \
  --with github.com/JasonLovesDoggo/caddy-defender

FROM caddy:latest
COPY --from=builder /usr/bin/caddy /usr/bin/caddy
```

## Caddyfile Configuration

### Global Options Block

```caddyfile
{
    defender {
        inspect
        rate_limit 200 1m 10m
        block_bad_agents
        block_page /etc/caddy/blocked.html
        # captcha YOUR_SITE_KEY YOUR_SECRET_KEY
    }
}
```

### Per-Site Block

```caddyfile
example.com {
    root * /var/www/html
    file_server
    defender
}
```

### Per-Site Custom Settings

```caddyfile
example.com {
    defender {
        rate_limit 100 1m 5m
        inspect
        block_bad_agents off
    }
    reverse_proxy localhost:8080
}
```

## Verification

```bash
# Check defender module is loaded
caddy list-modules | grep defender

# Validate config
caddy validate --config /etc/caddy/Caddyfile

# Restart/reload
systemctl restart caddy
# or
caddy reload --config /etc/caddy/Caddyfile
```

## IP Whitelisting for Admin Access

To allow a specific IP (e.g., admin's MacBook) through defender without rate-limiting or inspection:

```caddyfile
defender {
    inspect
    rate_limit 200 1m 10m
    block_bad_agents
    whitelist 203.0.113.1/32       # Admin MacBook static IP
    whitelist 100.64.0.0/10        # Tailscale subnet (if applicable)
}
```

## Pitfalls

- Caddy must be compiled from source with the module — cannot be installed as a standalone plugin on a pre-built binary
- Always back up the current Caddy binary before replacing
- Test thoroughly on staging before production deployment
- The module modifies request pipeline significantly — incompatible with some other Caddy modules
- CAPTCHA feature requires Google reCAPTCHA API keys
- Rate limiting is in-memory by default; use Redis backend for multi-instance deployments
