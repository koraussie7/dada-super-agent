# DADA-AI Multi-Server Architecture

## Overview

Three-machine setup (2026-05-19):

```
                    Internet
                       │
                       ▼
            ┌── Caddy (225 Server) ──┐
            │  185.55.243.225        │
            │  TLS termination       │
            │  Reverse proxy         │
            └────────┬───────────────┘
                     │
        ┌────────────┼────────────────┐
        ▼            ▼                ▼
    localhost    110 Server      VPS3
    :8000        185.55.240.110  15.204.211.233
    DADA API     ┌────────────┐  ┌─────────────┐
    LocalAI      │ Matrix     │  │ Monitor     │
    Flutter web  │ Synapse    │  │ Health      │
    Caddy static │ :8008      │  │ checks      │
                 │ Whisper    │  │ Lightweight │
                 │ STT :8090  │  │ jobs        │
                 │ Flutter    │  │             │
                 │ build      │  │ 2 core      │
                 │ Loops      │  │ 1.9GB       │
                 │ Docker     │  │             │
                 │ 4 core     │  │             │
                 │ 7.8GB      │  │             │
                 └────────────┘  └─────────────┘
```

## Domain & Subdomain Mapping

| Domain | Target | Purpose |
|--------|--------|---------|
| `privseai.com` | Caddy → localhost:8000 (API) + static files | Main Flutter app |
| `dada.privseai.com` | Caddy → localhost:8000 (API) | DADA Flutter app |
| `matrix.dada.privseai.com` | Caddy → 185.55.240.110:8008 | Matrix Synapse |
| `stt.dada.privseai.com` | Caddy → 185.55.240.110:8090 | Whisper STT |

All subdomains use Caddy auto-HTTPS (Let's Encrypt). Cloudflare DNS records exist for each.

## Server Details

### 225 Server (privseai — Hermes host)
- **IP**: 185.55.243.225
- **OS**: Ubuntu 22.04, 4 cores, 15GB RAM
- **Services**: Caddy (80/443), DADA FastAPI (8000), Flutter SDK (3.41.9), Hermes Agent
- **Role**: Edge server, API backend, static files, Hermes control

### 110 Server (build farm)
- **IP**: 185.55.240.110
- **OS**: Ubuntu 22.04, 4 cores, 7.8GB RAM
- **Services**: Matrix Synapse (8008 Docker), Whisper STT (8090), Loops Docker stack (3pl-web, 3pl-api, loops-app, loops-db), Flutter SDK (3.41.9)
- **Role**: Heavy compute (Flutter builds), messaging backend, STT, video platform
- **SSH**: `ssh root@185.55.240.110` (key auth from 225)

### VPS3 (lightweight)
- **IP**: 15.204.211.233
- **OS**: Ubuntu 24.04, 2 cores, 1.9GB RAM
- **Role**: Monitoring, health checks, lightweight cron jobs
- **SSH**: `ssh ubuntu@15.204.211.233` (key auth from 225)

## Caddyfile Structure

Located at `/etc/caddy/Caddyfile`. Key sections:

```caddyfile
# Main app
privseai.com {
    tls /path/to/cert
    root * /var/www/privseai/build/web
    file_server
    handle /api/* { reverse_proxy localhost:8000 }
    handle /ai/* { reverse_proxy localhost:8000 }
    # ... more routes ...
}

# Remote machine proxy
matrix.dada.privseai.com {
    reverse_proxy 185.55.240.110:8008
}

stt.dada.privseai.com {
    reverse_proxy 185.55.240.110:8090
}
```

## Cross-Server Communication

### SSH Keys
- 225 → 110: `root@185.55.240.110` (ed25519 key)
- 225 → VPS3: `ubuntu@15.204.211.233` (ed25519 key)

### Helper Scripts
- `~/.hermes/scripts/run-on-110.sh` — Execute cmd on 110
- `~/.hermes/scripts/run-on-vps3.sh` — Execute cmd on VPS3
- `~/.hermes/scripts/worker-stats.py` — All 3 servers status

### Firewall
110 server UFW: ports 22, 80, 443, 3000, 8000, 8008, 8081, 8090, 9876-9879 open