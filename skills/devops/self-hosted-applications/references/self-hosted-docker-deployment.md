---
name: self-hosted-docker-deployment
description: Deploy third-party Docker Compose applications (Sentry, GitLab, Matomo, etc.) on a production server with existing services — pre-deployment assessment, resource tuning, interactive installer handling, reverse proxy integration, and post-deployment verification.
version: 1.0.0
author: Hermes Agent
tags: [devops, docker, docker-compose, self-hosted, deployment, caddy]
---

# Self-Hosted Docker Compose Deployment

## Overview

Deploy a third-party Docker Compose application (Sentry, GitLab, Matomo, Plausible, MinIO, etc.) onto a production server that **already has other services running**. The challenge isn't the app itself — it's fitting it into existing resource constraints, avoiding port conflicts, handling interactive installers, and wiring up a reverse proxy subdomain.

## When to Use

- User says "install Sentry" / "set up GitLab" / "deploy Matomo"
- User shares a GitHub link to a self-hosted Docker Compose repo
- Adding a new monitoring/analytics/collaboration tool to an existing server

## Step 1: Pre-Deployment Server Assessment

**Always run this BEFORE cloning or configuring anything.** A new Docker Compose app can consume 2–8 GB RAM and 5–20 GB disk.

```bash
# Essential checks
echo "=== DISK ===" && df -h / && echo "=== RAM ===" && free -h
echo "=== SWAP ===" && free -h | grep Swap && echo "=== DOCKER VERSION ===" && docker --version && docker compose version
echo "=== RUNNING CONTAINERS ===" && docker ps --format "table {{.Names}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}"
echo "=== DOCKER DISK USAGE ===" && docker system df
echo "=== PORT USAGE ===" && ss -tlnp
echo "=== EXISTING REVERSE PROXY ===" && systemctl is-active caddy 2>/dev/null || systemctl is-active nginx 2>/dev/null || echo "No web proxy found"
```

**Decision table (resource fit):**

| Server has | Can run? | Notes |
|-----------|----------|-------|
| < 10 GB disk free | ⚠️ Minimal | Only small apps (Plausible, MinIO edge) |
| < 4 GB RAM free | ⚠️ Check app docs | Sentry full stack needs ~6 GB, errors-only ~4 GB |
| < 2 GB RAM free | ❌ | Do not attempt full Sentry/GitLab |
| **No swap configured** | ⚠️ **High risk** | Memory exhaustion → kernel panic → server reboot loop. **Always configure swap first.** |
| Port conflict on app's default port | ❌| Change bind port in .env or docker-compose.override.yml |

### ⚠️ CRITICAL: Swap Check

Without swap, when all containers consume the available RAM the kernel kills processes (OOM). If there's no process left to kill, the **kernel panics and the entire server reboots**. For large deployments like Sentry (72 containers), this is a real risk.

```bash
# Check swap
free -h | grep Swap
# "Swap: 0B" means NO swap — configure it now:
sudo fallocate -l 8G /swapfile        # 8G for 16GB RAM, 32G for heavy workloads (Sentry/Kafka)
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile
echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab

# Set swappiness=30 — lower than default 60 means swap starts later (less disk I/O),
# but early enough to prevent OOM kernel panics when Docker stacks spike memory.
# Without this, servers with heavy workloads (70+ containers) crash-loop on reboot.
echo 'vm.swappiness=30' | sudo tee /etc/sysctl.d/99-swap.conf
sudo sysctl -p /etc/sysctl.d/99-swap.conf
```

**⚠️ Pitfall — "df -h shows enough but app fails on disk":** Docker images consume space during pull/build BEFORE runtime storage starts. Check `docker system df` for the current image cache size. A Sentry install with all images can pull ~10 GB of images alone. If free disk is < 20 GB, consider `docker system prune -a` first or install on a separate volume.

### Check Target Port

```bash
PORT=<app_port>  # e.g. 9000 for Sentry
ss -tlnp | grep ":$PORT " || echo "Port $PORT is free"
```

### Check Existing Reverse Proxy

```bash
# Find all reverse proxy configs
grep -r "reverse_proxy\|proxy_pass" /etc/caddy/ /etc/nginx/ 2>/dev/null | head -20
```

## Step 2: Clone and Configure

```bash
cd /opt && sudo git clone <repo_url>
cd <repo_name>
```

### Pre-Built Image Pattern (When Docker Build Fails or Times Out)

Some projects expect you to `docker build` from source, which can:
- **Timeout** on slow servers (Go/Rust compilation, npm install with 200+ deps)
- **Fail** due to missing build dependencies (CGO, GCC, Python headers)
- **Consume 10+ GB disk** for build cache+intermediate layers

**Fix:** Check Docker Hub or GitHub Releases for a pre-built image:

```bash
# Check if a pre-built image exists
docker search <vendor>/<app> 2>/dev/null
# Or check the project's README for Docker pull instructions
# Or check GitHub Releases for pre-built binaries

# Pull image first, compose later
docker pull <vendor>/<app>:latest
```

Apply in docker-compose by replacing `build:` with `image:`:

```yaml
# Instead of:
#   build: .
# Use:
services:
  myapp:
    image: vendor/app:latest   # pre-built
    # ... rest of config stays the same
```

For Go single-binary apps, **skip Docker entirely** — download the release binary:

```bash
# Find the right binary from GitHub releases
curl -sL "https://api.github.com/repos/<owner>/<repo>/releases/latest" | \
  python3 -c "import json,sys; [print(a['browser_download_url']) for a in json.load(sys.stdin)['assets'] if 'linux' in a['name'] and 'amd64' in a['name']]"

# Download and install
cd /opt && mkdir <app> && cd <app>
curl -sL <binary_url> -o <app>.tar.gz || curl -sL <binary_url> -o <app>
tar xzf <app>.tar.gz 2>/dev/null
chmod +x <app>
mv <app> /usr/local/bin/<app>

# Run as systemd service instead of Docker
cat > /etc/systemd/system/<app>.service << 'SERVICE'
[Unit]
Description=<App Name>
After=network.target
[Service]
ExecStart=/usr/local/bin/<app> --config /opt/<app>/config.toml
Restart=always
[Install]
WantedBy=multi-user.target
SERVICE
systemctl daemon-reload && systemctl enable --now <app>
```

**⚠️ Pitfall — permission denied on runtime dir:** When running as systemd service, ensure the binary's WorkingDirectory or data directory is accessible by the service user. For root services, this is fine; for unprivileged users, set `User=` in the service file and `chown` the data dir.

### Resource Tuning (Critical Step)

Most self-hosted apps have default configs tuned for "throw more hardware at it" — not for shared servers. **Always reduce these before first start:**

| Parameter | Default | Tuned (15 GB RAM / 90 GB disk) | Why |
|-----------|---------|-------------------------------|-----|
| `SENTRY_EVENT_RETENTION_DAYS` | 90 | 30 | ClickHouse eats disk fast |
| `SENTRY_TASKWORKER_CONCURRENCY` | 4 | 2 | Each worker = ~500 MB RSS |
| ClickHouse max memory | unlimited | 4 GB | Without limit, ClickHouse grabs all free RAM |
| Kafka heap | 4 GB | 1 GB | GC pauses acceptable for small deployments |
| Postgres shared_buffers | auto | 512 MB | Doesn't need more for low event volume |

Edit `.env` before running the install script:

```bash
# Example: Sentry
sed -i 's/SENTRY_EVENT_RETENTION_DAYS=90/SENTRY_EVENT_RETENTION_DAYS=30/' .env
sed -i 's/SENTRY_TASKWORKER_CONCURRENCY=4/SENTRY_TASKWORKER_CONCURRENCY=2/' .env
```

### Change Default Port (if conflicted)

```bash
# .env
SENTRY_BIND=<free_port>
```

## Step 3: Handle Interactive Installers

**THIS IS THE MOST COMMON FAILURE POINT.** Many self-hosted apps (Sentry, GitLab) have interactive `./install.sh` scripts that prompt for:

- Data sharing consent (yes/no)
- Admin email/password
- License acceptance
- Domain name

### If Running Foreground

```bash
# Simply pipe "yes" or "no" answers
yes "n" | sudo ./install.sh          # Auto-answer "no" to all prompts
echo "y" | sudo ./install.sh         # Auto-answer "yes"
printf "y\nadmin@example.com\n" | sudo ./install.sh  # Multiple answers
```

### If Using Background (notify_on_complete)

Background processes have **no stdin by default**. The install script will immediately exit when it hits the first prompt. **Workaround:** Use `yes` pipe:

```bash
terminal(background=True, notify_complete=True, command="cd /opt/app && yes 'n' | sudo ./install.sh 2>&1")
```

**⚠️ Pitfall — `yes` never stops:** The `yes` command keeps sending the answer forever. After the installer finishes, `yes` continues running as a zombie. For short installers this is fine (it dies when the pipe closes). For long installers, it's harmless but check `ps aux | grep yes` afterward and kill any stragglers.

### Common Prompts by App

| App | Prompts | Suggested Answer |
|-----|---------|-----------------|
| Sentry | "Share data upstream?" | `n` (no benefit for self-hosted) |
| Sentry | Admin user creation | Created automatically by install.sh |
| GitLab | Root password | Set via env var `GITLAB_ROOT_PASSWORD` |
| Matomo | Database setup | Usually automated with MySQL container |

### 🐛 Container-to-Container DNS Flakiness

Multi-container apps that rely on **Docker service name resolution** (e.g., Horizon→Redis, workers→database) can suffer from **intermittent DNS resolution failures** — especially on hosts with many containers.

**Symptom:** App healthchecks pass, but background workers (queue processors, schedulers, transcoders) fail with `getaddrinfo for <service> failed: Temporary failure in name resolution`. Users see incomplete processing.

**Diagnosis:** See [`references/docker-dns-resolution.md`](references/docker-dns-resolution.md) — covers root causes, fixes (static IPs, `links`, `network_mode: host`), and the Loops/Pixelfed Horizon+Redis pattern as a real-world example.

## Step 4: Post-Install Verification

```bash
# Check all containers are running
docker compose ps

# Check the app responds
curl -s -o /dev/null -w "%{http_code}" http://localhost:<PORT>

# Check cross-container DNS resolution (common failure point for queue workers)
docker compose exec <web-service> getent hosts <dependency-service> 2>/dev/null
# Expected: 172.x.x.x IP, not an error

# Check resource usage
docker stats --no-stream

# Logs (check for errors)
docker compose logs --tail=20 <service_name>
```

## Step 5: Reverse Proxy Integration

If the server has **Caddy** (common on this setup):

### Subdomain Pattern (Preferred)

```caddy
sentry.privseai.com {
    reverse_proxy localhost:9000
    encode gzip zstd
}
```

### Sub-path Pattern (if no subdomain available)

```caddy
privseai.com {
    handle /sentry/* {
        reverse_proxy localhost:9000
    }
    # ... existing handlers stay
}
```

**Reload Caddy:**
```bash
systemctl reload caddy
# or
caddy reload --config /etc/caddy/Caddyfile
```

**⚠️ Pitfall — DNS propagation:** After setting up a Caddy subdomain, Caddy auto-fetches a Let's Encrypt cert. This requires the DNS A record to already point to the server's IP. Set up the DNS record **before** reloading Caddy, or Caddy will fail to obtain the cert and serve with `tls internal` (self-signed), causing Cloudflare 525 errors if proxied.

### UFW Check

```bash
# If the app is reverse-proxied by Caddy, NO new UFW rule needed
# If accessed directly on a custom port:
ufw allow <PORT>/tcp comment 'App name'
```

## Step 6: Final Reporting

Report to the user in this format:

```
## ✅ 설치 완료

| 항목 | 상태 | 상세 |
|------|------|------|
| 🐳 App | ✅ | Running on port 9000 |
| 🌐 도메인 | ✅/⏳ | sentry.privseai.com (DNS pending) |
| 💾 디스크 | 🟢 | XX GB free (was YY GB before) |
| 📦 보관 기간 | 30일 | 기본 90→30일로 조정 |
```

## Known Deployments

| App | Est. Image Pull Size | Est. Runtime RAM | Est. Disk/Year (low volume) |
|-----|---------------------|------------------|---------------------------|
| Sentry (full) | ~8 GB | 4–6 GB | 5–10 GB |
| Sentry (errors-only) | ~4 GB | 3–4 GB | 2–5 GB |
| GitLab CE | ~3 GB | 3–5 GB | 10–20 GB (repo storage) |
| Plausible | ~1 GB | ~500 MB | ~1 GB |
| Matomo | ~1.5 GB | ~500 MB | ~2 GB |
| MinIO | ~300 MB | ~200 MB | Configurable |
| Open Design | ~1 GB | ~384 MB (container limit) | < 1 GB |
| Phantom AI | ~2 GB | 2–8 GB | ~5 GB |
| Beszel | ~50 MB | ~100 MB | < 1 GB |
| Pixelfed | ~2 GB | 1–2 GB | 2–5 GB (image storage) |
| Umami | ~150 MB | ~100 MB | < 1 GB |

**Beszel 세부 설치 가이드:** [`references/beszel.md`](references/beszel.md) — APP_URL 설정, Caddy subpath 프록시, 포트 충돌 해결, 첫 접속 방법

**Custom UI Injection into Containerized Apps:** [`references/containerized-app-ui-customization.md`](references/containerized-app-ui-customization.md) — Inject navigation bars, branding, or scripts into a Docker-hosted Rails app by combining volume-mount layout overrides with reverse proxy static file serving. Covers Mastodon (실제 사례), CSP constraints, SPA resilience with MutationObserver, and the version-mismatch pitfall between local source and Docker image.

**1Panel:** [`references/1panel.md`](references/1panel.md) — Open-source VPS control panel install, Caddy reverse proxy, access with security entrance path.

**Mastodon Operations:** [`references/mastodon-operations.md`](references/mastodon-operations.md) — Account creation via Rails console, trends management and fixes, media upload permissions, API token generation, bot-flag impact on trends, and the key discovery that injected navigation JS is served by the Caddy file_server (not the Docker volume-mount path).

**Open Design (Claude Design alternative):** [`references/open-design.md`](references/open-design.md) — Docker Compose deployment of the open-source Claude Design alternative. 150 DESIGN.md systems, 155 skills, 12 agent adapters including Hermes. Caddy subdomain configuration, CLI mode, and MCP server integration for agent-native UI generation.

**Umami Analytics:** [`references/umami.md`](references/umami.md) — Self-hosted web analytics (Next.js + PostgreSQL) deployed on 110 server with Caddy reverse proxy from 225 server. Multi-server Docker deployment, port binding choice for cross-server access, Cloudflare grey-cloud DNS.

**Next.js Docker Debugging:** [`references/nextjs-docker-debugging.md`](references/nextjs-docker-debugging.md) — Debugging Next.js apps in Docker when the dashboard shows empty data despite a healthy DB. Covers Server Action cache staleness after container restart (common in Umami, Sentry, Plausible, and other self-hosted Next.js apps).

**Beszel 특이사항:**\n- **매우 가벼움** — 단일 Go 바이너리, Docker 이미지 ~50MB, 런타임 메모리 ~100MB\n- **포트 기본값 8090** — 다른 서비스(PocketBase 등)와 충돌 시 docker-compose의 ports 매핑 변경으로 해결\n- **자체 인증 내장** — 첫 접속 시 admin 계정 생성, 추가 auth 설정 불필요\n- **Hub + Agent 구조** — Hub(중앙 대시보드)와 Agent(모니터링 대상)로 구성, Agent는 Docker 소켓 마운트 또는 바이너리 방식\n- **GitHub**: https://github.com/henrygd/beszel\n- **문서**: https://www.beszel.dev/guide/hub-installation\n\n**Pixelfed:** [`references/pixelfed.md`](references/pixelfed.md) — ActivityPub image sharing platform (Instagram alternative). Docker Compose with PHP 8.4 + MySQL 8 + Redis. Federeates with Mastodon automatically. Note: MySQL 9 incompatible (md5 generated column issue), switch to `mysql:8`.

## Pitfalls

- **Entrypoint scripts blocking on external services** — Some Docker entrypoint scripts have hard waits for external services (Qdrant, Redis, DB) that block startup indefinitely if the service isn't available. Phantom's entrypoint loops until Qdrant responds at the configured URL. **Fix:** If the compose doesn't include the dependency, either (a) add the missing service, (b) mount a custom entrypoint that skips the wait, or (c) set the URL to an empty string + check if the entrypoint handles that gracefully. Some images also publish a `:latest` tag on Docker Hub — try `docker pull <image>:latest` and run without the entrypoint override first.
- **install.sh runs `docker compose pull` first** — this pulls ALL images before any prompt. If disk is tight, it may fail mid-pull with "no space left on device." Always check `docker system df` before starting.
- **Docker compose profiles matter** — Sentry's `COMPOSE_PROFILES=feature-complete` starts Kafka, ClickHouse, Redis, etc. For minimal installs, use `errors-only` profile (Sentry docs).
- **ClickHouse is the memory hog** — It aggressively uses all available RAM. In production with other services, limit it via `ClickHouse config.xml` or Docker memory limits.
- **Some apps expect a FQDN at install time** — Sentry's mail config needs `SENTRY_MAIL_HOST`. If email isn't needed, leave it blank or set to `localhost`.
- **MySQL 9 + Laravel `md5()` in generated columns** — Laravel Pulse uses `md5()` in generated column expressions, which MySQL 9.0+ disables by default. Error: `Expression of generated column 'key_hash' contains a disallowed function: md5`. **Fix:** Downgrade to `mysql:8` in docker-compose.yml and add `log_bin_trust_function_creators=1` via a my.cnf volume mount. Also remove old data directory before switching image tags (mysql:9 data dir is incompatible with mysql:8).
- **MySQL 8.4 drops `default_authentication_plugin`** — MySQL 8.4+ removed the `default_authentication_plugin=mysql_native_password` variable. If you set it in my.cnf, the server will refuse to start with `unknown variable 'default_authentication_plugin'`. Use `authentication_policy=mysql_native_password` instead, or omit entirely (caching_sha2_password is the default).
- **First boot is slow** — The first `docker compose up` may take 2–5 minutes as services discover each other, databases initialize, and migrations run. Don't assume failure — check logs.
- **Restart after install may be needed** — Some apps (Sentry, GitLab) need a `docker compose down && docker compose up -d` after install to pick up config changes.

### 🐛 Server-Wide Crash / Reboot Loop (Memory Exhaustion)

**Scenario:** You deploy Sentry (or any large Docker Compose app) on a server with no swap. The 70+ containers simultaneously consume memory. The kernel runs out of killable processes and **panics — the entire server reboots**. Docker restarts all containers on boot, and the **crash loop begins** (seen in production: 11 consecutive reboots).

**Prevention is simple: check swap before deploying.** See the Critical Swap Check in Step 1.

**If you're already in a crash loop:**
1. SSH in during the brief uptime window
2. Run the compose down for the offending project immediately:
   `docker compose -p <project-name> down -v --remove-orphans`
3. The server stabilizes once those containers are removed
4. Configure swap, then retry the deployment

### 🐌 `docker ps` hangs with 70+ containers

When a Docker Compose stack starts 70+ containers (Sentry feature-complete), simple commands like `docker ps` can **timeout** due to the sheer number of container state queries. This is not a Docker daemon crash — it's a query bottleneck.

**Symptoms:**
```bash
timeout 10 docker ps  # hangs, returns nothing
docker container ls --all  # works but slow
```

**Workaround:**
```bash
# Use targeted queries to avoid the bottleneck
docker container ls --all --format '{{.Names}} {{.Status}}' | grep '<app>' | head -20
# Or list specific images
docker container ls --all --filter "ancestor=<image>" --format '{{.Names}} {{.Status}}'
```

### 💥 Cleanup of 70+ containers can impact OTHER services

Stopping and removing 70+ containers in one `docker compose down -v` command creates a burst of Docker daemon activity (stop, remove, volume unmount, network cleanup). This can cause **collateral damage to other running containers on the same daemon**.

**Observed in production:** During Sentry cleanup, synapse (Matrix), watchtower, outline-vpn (Shadowbox), and dropshipping containers all exited simultaneously despite having no Docker Compose relationship to Sentry.

**Root cause:** The Docker daemon's containerd/runC backends hit contention when processing 70+ concurrent teardown operations. Health check goroutines stall, and other containers lose their health check responses and get killed.

**Mitigation:**
```bash
# Before cleanup, snapshot other running services
docker ps --format '{{.Names}} {{.Status}}' | tee /tmp/pre-cleanup-services.txt

# After cleanup, verify they all survived
diff /tmp/pre-cleanup-services.txt <(docker ps --format '{{.Names}} {{.Status}}') || echo 'Some services exited during cleanup — restart them'

# Restart any casualties immediately
# For standalone containers:
docker start <service-name>
# For compose projects:
cd <compose-dir> && docker compose up -d
```

### 🧹 Failed Deployment Cleanup

If a deployment fails and needs a full reset:

```bash
# 1. Stop and remove all containers + volumes + networks
cd /opt/<app> 2>/dev/null || docker compose -p <app> down -v --remove-orphans

# 2. Remove pulled images
docker images --format '{{.Repository}}:{{.Tag}}' | grep -i '<app>' | xargs -r docker rmi
docker images --format '{{.Repository}}:{{.Tag}}' | grep -i '<vendor>' | xargs -r docker rmi

# 3. Remove any leftover volumes
docker volume ls --format '{{.Name}}' | grep -i '<app>' | xargs -r docker volume rm

# 4. Delete the cloned repo
rm -rf /opt/<app>

# 5. Verify
docker ps -a --format '{{.Names}}' | grep -i '<app>'   # Empty
docker images --format '{{.Repository}}' | grep -i '<app>' # Empty
docker volume ls --format '{{.Name}}' | grep -i '<app>'   # Empty
```

### 🐛 Docker Named Volume Config Injection (Phantom, MinIO, etc.)

Some Docker Compose apps store their config files in **named volumes** (not bind mounts). When you edit files in the host project directory (`/root/app/config/`), those changes don't reach the container because the named volume has its own copy, initialized at first run.

**Symptom:** Editing config files on the host and restarting the container has no effect — the container still uses old values.

**Diagnosis:**
```bash
# Check if the app uses named volumes or bind mounts
docker inspect <container> --format '{{json .Mounts}}' | python3 -c "
import json,sys
for m in json.load(sys.stdin):
    kind = 'bind' if 'Bind' in str(m['Type']) else 'volume'
    print(f'  {kind}: {m[\"Destination\"]} -> {m.get(\"Source\", \"named-volume\")}')
"
```

**Fix — write directly to the named volume:**
```bash
# Find the volume name (compose project prefix)
docker volume ls | grep <project>

# Write config via an Alpine helper container
docker run --rm -v <project>_<volume>:/data alpine sh -c 'cat <<EOF > /data/config.yaml
# your config content
EOF'

# Recreate the container to pick up the new config
docker compose up -d <service>
```

**Pitfall — `docker compose restart` doesn't reload `.env`:**
Changes to `.env` (or config files referenced by `env_file:`) require a full container recreate:
```bash
# ❌ Env not reloaded
docker compose restart <service>

# ✅ Env loaded fresh
docker compose up -d <service>
```

This applies to all Docker Compose projects, not just Phantom. The `restart` command sends SIGHUP but never re-reads env vars or config files.

**Scenario:** A Next.js app (Umami, Sentry, Plausible, Cal.com, etc.) shows empty/zero data on dashboards, but the database has records. Container logs show `Error: Failed to find Server Action "x"`.

**Root cause:** Container restart (especially auto-restart after crash) preserves compiled Server Action IDs in the Docker image layer, but the kernel-level state they reference is invalidated. Next.js silently fails to execute Server Actions against the new runtime.

**Fix:** `docker compose restart <web-service>` — forces Next.js to recompile Server Actions with fresh IDs.

**Prevention:** After any container restart of a Next.js app, reload the browser tab. If zero-data persists, verify with:
```bash
docker compose logs <web-service> | grep -i "Failed to find Server Action"
```
If matches remain, do `docker compose down && docker compose up -d` for a full reset.

**Full reference:** [`references/nextjs-docker-debugging.md`](references/nextjs-docker-debugging.md) — covers why it happens, prevention strategies, and broader application to all self-hosted Next.js apps.

## WordPress Theme Customization in Docker

When deploying WordPress in Docker (WooCommerce store, blog, etc.) and needing custom CSS/theme changes:

**Key patterns:**
- **MU-Plugin for CSS injection** — survives theme updates, survives theme switches. File must be `644` and owned by `www-data` in the Docker WordPress container, or PHP will silently refuse to load it with "Permission denied" errors.
- **Blocksy `data-header` pitfall** — the `data-header="type-1"` attribute lives on `<body>`, not `<header>`. CSS selectors like `[data-header]` match the body, not the header; use `#header` or `header.ct-header` instead.
- **WooCommerce product shortcode** — `[products limit="8" columns="4"]` works in page content to embed product grids.

Full pattern guide with CSS selectors, LiteSpeed Cache notes, and permission fixes: [`references/wordpress-theme-customization.md`](references/wordpress-theme-customization.md)
