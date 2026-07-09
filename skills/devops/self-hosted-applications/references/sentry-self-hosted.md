---
name: sentry-self-hosted
description: Install, configure, and maintain Sentry self-hosted (getsentry/self-hosted) for error tracking and performance monitoring. Covers server prep, install automation, resource optimization, reverse proxy setup, and day-2 operations.
---

# Sentry Self-Hosted

Install and operate [Sentry self-hosted](https://github.com/getsentry/self-hosted) on a Linux server with Docker.

## Prerequisites

- Docker 19.03.6+ & Docker Compose v2+
- Minimum 8GB RAM (recommended: 16GB+ for feature-complete profile)
  - ⚠️ **Full Sentry starts ~72 containers** (ClickHouse, Kafka, PostgreSQL, Redis, Snuba, Relay, etc.)
  - If RAM < 8GB, use `COMPOSE_PROFILES=errors-only` (starts fewer services)
- Minimum 30GB free disk (recommended: 50GB+; images alone pull ~10GB)
- CPU with SSE 4.2 support (all modern x86_64 CPUs)
- Port 9000 free (default Sentry web UI port)
- **SWAP configured** — without swap, memory exhaustion causes kernel panics and server reboot loops

### ⚠️ CRITICAL: Check Swap Before Installing

Sentry's 72 containers demand significant RAM under load. If the server has no swap and runs out of memory, **the entire server will crash and enter a reboot loop** (seen in production: 11 consecutive reboots).

```bash
# Check if swap is configured
free -h | grep Swap
# If "Swap: 0B" → configure swap FIRST (see server-maintenance skill)
```

## Quick Install

```bash
# 1. Clone
cd /opt
sudo git clone https://github.com/getsentry/self-hosted.git
cd self-hosted

# 2. Optimize .env for your server resources
#    Adjust these based on available RAM and disk:
#    SENTRY_EVENT_RETENTION_DAYS — 30 for small disks, 90 for spacious
#    SENTRY_TASKWORKER_CONCURRENCY — 2 per 8GB RAM, 4 per 16GB+
#    SENTRY_BIND — port (default 9000)
nano .env

# 3. Install (handles image pulls, DB migrations, config generation)
#    The script will ask about sending telemetry — pipe 'n' to skip interactively:
yes "n" | sudo ./install.sh

# 4. Start all services
sudo docker compose up --wait -d

# 5. Create admin user
sudo docker compose exec sentry sentry createuser \
  --email admin@example.com \
  --password <strong-password> \
  --superuser
```

## Resource Optimization

| Setting | Default | Recommendation | Reason |
|---------|---------|---------------|--------|
| `SENTRY_EVENT_RETENTION_DAYS` | 90 | 30 | ClickHouse storage; 90d on <100GB disk fills fast |
| `SENTRY_TASKWORKER_CONCURRENCY` | 4 | 2 per 8GB RAM | Each worker ≈ 500MB RSS; too many = OOM |
| `COMPOSE_PROFILES` | feature-complete | feature-complete | Use `errors-only` for minimal footprint |

## Handling the Interactive Install

The `install.sh` script pauses for user input in two places:

1. **Telemetry prompt** — "Would you be willing to let us automatically send data..."
   → Pipe `yes "n" |` before `sudo ./install.sh`

2. **Admin user prompt** — "Would you like to create a user account now?"
   → Answered via `yes` pipe as "n"; create later with `sentry createuser`

## Post-Install: Caddy Reverse Proxy

If using Caddy, add to your Caddyfile:

```
sentry.yourdomain.com {
    reverse_proxy localhost:9000
}
```

Then reload: `caddy reload` or `systemctl reload caddy`

## Day-2 Operations

```bash
# Check all services are healthy
cd /opt/self-hosted && docker compose ps

# View logs
docker compose logs --tail=50 -f sentry

# Create additional users
docker compose exec sentry sentry createuser

# Clean completed/failed jobs from queue (run periodically via cron)
docker compose exec -T sentry sentry cleanup --days 30

# Update Sentry to latest
cd /opt/self-hosted && git pull && docker compose pull && docker compose up --wait -d
```

## Common Pitfalls

- **Install hangs on prompt**: The script reads from stdin. Always use `yes "n" |` or `yes "" |` when running non-interactively.
- **docker compose up takes forever**: First run pulls ALL service images (70+ containers). Be patient (5-15 min).
- **Out of disk**: ClickHouse + Kafka accumulate data fast. Set `SENTRY_EVENT_RETENTION_DAYS=30` and monitor disk with `docker system df`.
- **Port conflict**: Check with `ss -tlnp | grep ':9000'` before starting.
- **OOM kills**: If Sentry containers get OOM-killed, reduce concurrency or add swap.

### 🐛 Server-Wide Crash / Reboot Loop

This is the **most severe failure mode** — it happened in production and caused 11 consecutive server reboots.

**Root cause:** Sentry's 72 containers (ClickHouse, Kafka, PostgreSQL, Snuba, etc.) simultaneously consume memory during startup. On a server with **no swap** and limited RAM (15GB with other services running), the kernel panics from memory exhaustion. The server reboots, Docker restarts all containers, and the cycle repeats.

**Prevention:**

```bash
# 1. ALWAYS check swap before installing
free -h              # If Swap: 0B, configure it first
sudo fallocate -l 8G /swapfile
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile
echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab

# 2. Reduce Sentry's memory footprint
sed -i 's/SENTRY_EVENT_RETENTION_DAYS=90/SENTRY_EVENT_RETENTION_DAYS=30/' .env
sed -i 's/SENTRY_TASKWORKER_CONCURRENCY=4/SENTRY_TASKWORKER_CONCURRENCY=2/' .env
```

**Recovery (if already in crash loop):**
1. SSH in during the brief window the server is up
2. `docker compose -p sentry-self-hosted down -v` — tears down all 72 containers + volumes
3. The server stabilizes once containers are removed

### 🐌 `docker ps` hangs after Sentry start

With 72 Sentry containers running, `docker ps` may hang or timeout. Use alternative query commands:

```bash
# Instead of docker ps:
docker container ls --all --format '{{.Names}} {{.Status}}' | grep sentry | head -15
# Filter by image:
docker container ls --all --filter "ancestor=ghcr.io/getsentry" --format '{{.Names}} {{.Status}}'
```

### 💥 Cleanup can kill OTHER running services

Running `docker compose -p sentry-self-hosted down -v` to clean up 72 containers creates enough Docker daemon load that **other unrelated containers may exit** during the process. Always snapshot first:

```bash
# Before cleanup
docker ps --format '{{.Names}} {{.Status}}' | tee /tmp/pre-cleanup.txt

# After cleanup, check for casualties
diff /tmp/pre-cleanup.txt <(docker ps --format '{{.Names}} {{.Status}}')

# Restart any that were affected
docker start synapse watchtower shadowbox 2>/dev/null || true
cd /root/liberty-web/puter-apps/drop-shipping && docker compose up -d 2>/dev/null
cd /opt/livesync && docker compose up -d 2>/dev/null
```

### 🧹 Full Uninstall / Cleanup

If the deployment fails or is no longer needed:

```bash
# 1. Stop and remove all containers + volumes + networks
cd /opt/self-hosted 2>/dev/null || true
docker compose -p sentry-self-hosted down -v --remove-orphans

# 2. Remove all Sentry Docker images
docker images --format '{{.Repository}}:{{.Tag}}' | grep -i sentry | xargs -r docker rmi
docker images --format '{{.Repository}}:{{.Tag}}' | grep -i getsentry | xargs -r docker rmi

# 3. Remove any remaining Sentry volumes
docker volume ls --format '{{.Name}}' | grep -i sentry | xargs -r docker volume rm

# 4. Delete the repo (if exists)
rm -rf /opt/self-hosted

# 5. Verify nothing remains
docker ps -a --format '{{.Names}}' | grep -i sentry  # Should be empty
docker images --format '{{.Repository}}' | grep -i sentry  # Should be empty
docker volume ls --format '{{.Name}}' | grep -i sentry  # Should be empty
```
