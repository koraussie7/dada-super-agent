# Instance Server Topology

## Overview

This Hermes instance uses a two-server architecture:

| Role | Name | IP | Hostname | Description |
|------|------|-----|----------|-------------|
| **Agent Host** | 110-server | 185.55.240.110 | p2p | Hermes agent process runs here. Config, Docker, databases live here. |
| **Sandbox** | 225-server | 185.55.243.225:2222 | privseai | Terminal/file tools execute here via SSH backend. |

## Connection Flow

```
User (Telegram/CLI)
  → Hermes Agent Process (110-server / 185.55.240.110)
    → SSH Backend (225-server / sandbox / privseai)
      → Terminal/File/Code tools execute on the sandbox
```

## Accessing the Agent Host from the Sandbox

From the sandbox (where terminal commands run), SSH into the agent host.

**SSH directionality is ONE-WAY**: the sandbox (225) can SSH into the agent host (110), but NOT vice versa. All cross-server operations (rsync, tar pipes, remote commands) must be initiated FROM the sandbox.

```bash
# ✅ Correct: initiated from sandbox, pulling from agent host
rsync -avz root@185.55.240.110:/source/path/ /dest/path/

# ❌ Won't work: initiated from agent host, pushing to sandbox
# The agent host doesn't have SSH keys for the sandbox
```

## SSH Config (on sandbox)

Located at `/root/.ssh/config`:

```
Host 110-server
    HostName 100.116.169.93   # Tailscale IP
    Port 2222
    User root
    StrictHostKeyChecking accept-new
    IdentityFile ~/.ssh/id_ed25519
```

The `id_225to110` key pair at `/root/.ssh/id_225to110` is used for SSH from 225 → 110 over the public IP.

## 110-Server Resource Profile (as of 2026-06-20)

- **Disk**: 117G total, ~69% used (80G used, 37G free) — improved from earlier 97% after cleanup
- **RAM**: 15G total, ~6.1G used (8.9G available)
- **Swap**: 2G, ~583M used
- **CPU**: 4 vCPU (Intel Xeon Gold 6230 @ 2.10GHz), load ~5.3-5.8
- **OS**: Ubuntu 22.04.5 LTS, kernel 5.15.0-179, up 12 days
- **Timezone**: Asia/Seoul (KST), NTP synced
- **Main space consumers**: Docker (images ~39G, containers 556M, build cache ~11G, volumes ~1.5G), /root projects, Kubernetes (k3s stuck in activating state for 1+ week)
- **Key Docker containers**: Mastodon (v4.5.10), Pixelfed, Phantom (Ollama+Qdrant), Loops (Laravel), Matrix Synapse, Umami (analytics), Elasticsearch
- **Databases**: MySQL 9 (Loops), MySQL 8 (Pixelfed), Postgres 15 (Mastodon, Umami), Elasticsearch 7.17 (Mastodon)
- **Networking**: nginx reverse proxy, Caddy (storage serving), Tailscale (100.116.169.93), UFW + fail2ban active
- **SSL**: 15 Let's Encrypt certs, all valid (nearest expiry: 29 days)
- **Failed services**: k3s (stuck activating), rclone-webdav, sigma-bot (venv missing), mongod, certbot (auto-renew failed)

## 225-Server Resource Profile (as of 2026-06-20)

- **Disk**: 232G total, ~80% used (186G used, 46G free)
- **RAM**: 15G total, ~6G used (9.6G available)
- **Swap**: 8G, ~2.4G used
- **CPU**: 4 vCPU, load ~2.0-4.0
- **OS**: Ubuntu 24.04.4 LTS, kernel 6.8.0-124, up 2 days 17h
- **Hermes home** (`/root/.hermes`): 7.2G
- **Docker**: Version 29.5.3, compose v5.1.4, running authentik (server, worker, postgres, redis)
- **Services**: authentik (auth), MinIO (port 9005), previously attempted loops-fork (abandoned)

## Backup Data (225 Server)

Data migrated from 110 server is stored at `/data/110-backup/`:

| Path | Contents | Size |
|------|----------|------|
| `/data/110-backup/root/` | Project files from /root | 14G |
| `/data/110-backup/home/` | User home directories | 16G |
| `/data/110-backup/www/` | Web server files from /var/www | 4.6G |
| `/data/110-backup/logs/` | System logs from /var/log | 1G |
| `/data/110-backup/docker-images/` | Docker image tar.gz bundles | 5.8G |
| `/data/110-backup/docker-volumes/` | Docker volume data (partial) | pending |
