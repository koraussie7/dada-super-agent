---
name: server-ops
description: "Korean multi-server ops: Caddy, Docker, PM2, Nginx — direct execution, minimal narration."
version: 1.0.0
author: Hermes Agent (auto-curated)
license: MIT
metadata:
  hermes:
    tags: [server, ops, devops, korean, caddy, docker, pm2]
    languages: [ko]
    related_skills: [docker-compose-troubleshooting]
---

# Server Operations (Korean Ops)

## User Profile

This user (Danang) communicates in very short Korean commands (2-3 words).
**Do NOT narrate plans before executing.** The user finds lengthy explanations frustrating.
Just do it, then confirm with 1-2 lines of compact output.

**Signal vocabulary:**
- `아니` = "stop what you're doing / you're wrong / re-evaluate"
  - **Precision context:** When the user asks about a SPECIFIC thing (e.g., "구글맵 크롤링하는게있어") and you respond with a general survey of everything you found, the user will say `아니`. **Answer the specific question first, directly.** Only add broader context after the specific answer is confirmed. A `search-first` approach: if they ask about X, answer X — don't lead with everything you found while looking for X.
- `만작업` = "only work on X, stop touching everything else"
- `지워` = "delete/remove" — confirm target first, then execute
- `재시작` = "restart" — find the process and restart it
- `스톱` / `stop` = "stop your current activity, do NOT resume or continue any previous work"

## Multi-Server Topology

| Server | Host | SSH | Role |
|--------|------|-----|------|
| 225 (privseai) | 185.55.243.225 | root@225 (port **2222**) | **Main** (THIS machine — Hermes Agent runs here): Layer7 Frankfurt (Germany), eth0 IP 185.55.243.225/24. **NOT Vietnam** — the VNPT IP (113.189.59.155) is a NAT overlay, NOT the physical location. Caddy reverse proxy, Docker, PM2, OnlyFans, Loops-fork, RustFS S3, Flutter builds |
| 110 (p2p) | 185.55.240.110 | root@110 (port **22** or **2222**) | **Secondary** Docker host (Layer7 Paris, France): **Mastodon** (:3103/:4100), **Pixelfed** (:8088), Loops (:8080), Matrix (:8008), Umami (:3002), **kbizhub.com** (nginx→`127.0.0.1:3006` Python FastAPI). ~~3PL~~ (killed 2026-06). SSH key `~/.ssh/id_225to110` |
| VPS3 | 15.204.211.233 → 100.87.68.4 | ubuntu@vps3 (port **2222**, internal IP 100.87.68.4:2222) | Lightweight monitoring/cron. UFW allows SSH on 2222. `sudo ufw allow 2222/tcp` to open external SSH. Internal IP (100.x) bypasses public UFW — use as recovery path when public SSH fails. |

## Common Service Locations

| Service | Server | Type | Details |
|---------|--------|------|---------|
| Caddy | 225 | Reverse proxy | `/etc/caddy/Caddyfile` imports `Caddyfile.part` for site configs |
| Docker | 225 | Container runtime | `docker compose -f <path>` for per-project stacks |
| PM2 | 225 | Process manager | `pm2 list` / `pm2 restart <name>` — runs Openclaw, opencode, loops |
| Nginx | 225 | Legacy webserver | Installed but NOT active (Caddy handles 80/443) |
| Openclaw | 225 | Agent gateway | Bare `node` process `openclaw gateway --port 18789` (NOT PM2 on 225). Caddy domain: `openclaw.privseai.com` → `127.0.0.1:18789`. Telegram bot @dadaopenclaude_bot |
| Mem0 | 225 | Memory server | Docker self-hosted, port 8888, PostgreSQL pgvector :8432 |
| loops-fork | 225 | Pixelfed community | Docker stack, `/root/loops-fork`, localhost:225 |
| Loops (main) | 110 | Pixelfed video app | Docker stack, `/root/loops`, port 8080, S3 via 225's RustFS | MinIO-compatible, port 9000, serves `loops` bucket + `usadisk-videos` bucket (USADISK downloads) |
| Matrix Synapse | 110 | Chat server | Docker, port 8008 |
| Umami Analytics | 110 | Web analytics | Docker, `/root/umami/`, port 3002, proxied via 225 Caddy as `umami.privseai.com` |
| 3PL | ~~110~~ | ~~Logistics app~~ | ~~Docker stack (killed 2026-06-01: web, api, db stopped+removed)~~ |
| Mastodon | **225** | ActivityPub social (DADA Social) | Docker Compose at `/root/dada-universe/services/mastodon/docker-compose.yml` on 225 (unified stack). web :3000, streaming :4000. Caddy on 225: `privseai.com, social.privseai.com` both → localhost:3000 (root domain method with /@dada profile). PostgreSQL 14 (`db` service), Redis (`redis`), Elasticsearch (`es`) — **Docker Compose v2 DNS resolves service names only** (`db`, NOT `mastodon-db`). .env.production must use `DB_HOST=db`, `REDIS_HOST=redis`, `ES_HOST=es`. Custom nav at `/root/dada-universe/services/mastodon/custom/views/layouts/application.html.haml` (mounted to `/mastodon/app/views/layouts/application.html.haml`). |
| kbizlink | 110 | Next.js app | `/var/www/work-kbizlink`, port 3001, nginx proxied |

## Database Inventory (225 + 110)

| # | Engine | Server | Purpose |
|---|--------|--------|---------|
| 1 | MySQL 9 | 225 | Loops-fork DB (`loops-db`) |
| 2 | MySQL 9 | 110 | Main Loops DB (`loops-db`, 89 tables, 2 users) |
| 3 | MySQL 8.0.41 | 110 | 3PL DB (`3pl-db`) |
| 4 | MariaDB (native) | 110 | Port 3306, legacy system DB |
| 5 | PostgreSQL (native) | 225 | Port 5432 — 2 DBs: `medusa_store` (e-commerce), `peertube` (legacy/remote PeerTube backup) |
| — | PeerTube service | VPS3 (15.204.211.233) | NOT on 225 — Docker, port 9000, admin root/jaxizifekubusemevotu |
| 6 | MongoDB (native) | 110 | Port 27017 |
| 7 | Redis Stack Server | 225 | Loops-fork cache/queue (Docker) |
| 8 | Redis Stack Server | 110 | Main Loops cache/queue (Docker) |
| 9 | Redis (native) | 225 | Port 6379, system cache |
| 10 | CouchDB (Docker) | 225 | `couchdb-for-ols` |
| 11 | PocketBase (SQLite) | 225 | Port 8090, Flutter app backend |
| 12 | RustFS/MinIO S3 | 225 | Object storage (all Loops videos) |

## Service Migration & Dependency Audit

When migrating services FROM a secondary server (e.g., 110) TO main server (225), audit dependencies across ALL layers.

### Dependency Discovery

```bash
# 1. Reverse proxy — active config
grep -rn "240.110\|110\.\|:110\|240\.110" /etc/caddy/ /etc/nginx/

# 2. Reverse proxy — historical configs (backup files show previously-deleted dependencies)
grep -n "240.110" /etc/caddy/Caddyfile.bak* /etc/caddy/Caddyfile.part.bak* 2>/dev/null
# Common historical refs: loops (110:8080), Matrix (110:8008), minima-rpc (110:9005), other (110:8090)

# 2. Flutter web app compiled assets
grep -rno "240.110\|:9005\|240\.110" /var/www/privseai/build/web/assets/ | grep -v NOTICES

# 3. Docker env vars (running containers)
for svc in $(docker ps --format '{{.Names}}'); do
  docker inspect "$svc" | python3 -c "
import json, sys; c=json.load(sys.stdin)[0]
env=c['Config'].get('Env',[])
refs=[e for e in env if '240.110' in e]
if refs: print(c['Name']+':')
for r in refs: print('  '+r)
" 2>/dev/null
done

# 4. Backend config files
grep -rn "240.110\|240\.110\|110\." ~/dada-ai-server/ | grep -v node_modules | grep -v .git
```

### Migration Decision Guide

| Service | Difficulty | Data | Key Risk |
|---------|-----------|------|----------|
| Loops (Pixelfed) | Medium | DB+mig + S3 already on 225 | Horizon Redis DNS on 110 → resolves on 225 |
| Minima RPC | Low | Blockchain export/import | Check Caddy: `grep -n "240.110" /etc/caddy/Caddyfile.part` = `/minima-rpc/* → 110:9005`; Port may change (9005→?) |
| Matrix Synapse | High | Large DB, federation state | Federation continuity |
| Simple API | Low | Code + .env | Very low |

### Post-Migration Verify

1. `grep -n "<OLD_IP>" /etc/caddy/Caddyfile.part` → remove old ref
2. Add `reverse_proxy localhost:<NEW_PORT>`
3. `caddy reload --config /etc/caddy/Caddyfile`
4. `grep "240.110" /etc/caddy/Caddyfile.part` → zero hits = done

### Code Reference Remediation (Post-Migration)

After copying source code from the old server, fix ALL remaining references to the removed server. These exist in multiple layers:

```bash
# 1. Hardcoded IPs — covers bare IPs in strings, f-strings, and configs
grep -rn "185.55.240.110\|240\.110\|:110\b\|@110\b" <PROJECT_DIR> --include="*.py" --include="*.js" --include="*.ts" --include="*.dart" --include="*.yaml" --include="*.yml" 2>/dev/null | grep -v node_modules | grep -v .git | grep -v __pycache__

# 2. Domain names referencing the old server (equally important as IPs)
grep -rn "muhantube\.\|dada\.privseai\|old-server\.com" <PROJECT_DIR> --include="*.py" --include="*.js" --include="*.dart" 2>/dev/null | grep -v node_modules | grep -v .git

# 3. SSH key references (subprocess.run with server-specific SSH keys)
grep -rn "id_225to110\|ssh.*240\.110\|sshpass.*240\.110" <PROJECT_DIR> --include="*.py" 2>/dev/null | grep -v node_modules | grep -v .git

# 4. CORS origins (FastAPI/Flask allow_origins)
grep -rn "allow_origins\|CORS_ORIGINS\|cors" --include="*.py" <PROJECT_DIR>/ 2>/dev/null | grep -v node_modules

# 5. Env var defaults pointing to old server — check .env AND source code defaults
grep -rn "os.getenv\|os.environ" --include="*.py" <PROJECT_DIR>/ 2>/dev/null | grep -v node_modules | grep -v venv | grep -v __pycache__
```

### .env Resolution Chain

The running PM2/Docker process may load .env from a DIFFERENT path than expected. Always verify:

```bash
# 1. Check PM2 exec_cwd (the working directory of the process)
pm2 show <process-name> | grep "exec cwd"

# 2. Check the actual Python load_dotenv() call in the startup script
grep "load_dotenv" /path/to/startup.py

# 3. If load_dotenv() uses os.path.join relative to __file__,
#    the .env path is resolved relative to the script's directory,
#    NOT the PM2 cwd.
# Example: load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))
#   __file__ = /root/APP/server/app/main.py
#   → .env at /root/APP/server/.env (one up from app/, one down from APP/)

# Shortcut: check both locations
ls -la /root/APP/server/.env /root/APP/.env 2>/dev/null
```

### Multiple Codebases (Legacy + Modular)

The same project may exist as both a legacy single-file server AND a modular FastAPI server, each with its own copies of the same code. Both need fixing:

```bash
# Check which one is actually running
pm2 show <name> | grep "script path"

# But fix BOTH — the legacy file may be used as a reference or started later
# Pattern: find the running one first, then grep the other for the same patterns
```

### Pitfalls

- **Loops `APP_KEY`** — keeps Laravel sessions/cookies encrypted. Migrate .env AS-IS. Empty APP_KEY on 225's loops-fork breaks sessions (500 error on every page). Recovery: if `docker compose env_file` fails to load APP_KEY into the container (check with `docker exec loops-app bash -c 'echo $APP_KEY'`), create `.env` directly inside the container: `docker exec loops-app bash -c 'echo "APP_KEY=base64:..." >> /var/www/html/.env' && docker exec loops-app php artisan config:clear`.
- **Horizon Redis DNS** — Intermittent failure on 110 (`php_network_getaddresses: getaddrinfo for redis failed`). If video processing broken, check Horizon first.
- **Minima RPC port** — Minima uses 9001-9005. After moving, update BOTH Caddy route AND Flutter app endpoint.
- **Caddy vs Nginx on 443** — Both installable but only one can bind. 225: Caddy owns 80/443, Nginx inactive. Don't run both.
- **`FILESYSTEM_DISK` mismatch** — Running container may use `s3` while .env says `local`. Check `docker inspect` env, not just the file.
- **Video stored on RustFS (225) already** — 110's Loops already uses 225's S3. No video data migration needed — just DB + config.

### Systemd Service Management (Auto-Restart Kill Chain)

DADA bot processes (OpenClaw on 18789, litellm on 5051) are managed by systemd services with `Restart=always`:

```bash
# Find auto-restart source — check if PPID=1 (systemd-managed)
ps -o pid,ppid,cmd -p <PID>

# List all DADA services
systemctl list-unit-files | grep -iE "dada|openclaw|opencode" | grep enabled

# Kill a process AND its supervisor
systemctl stop <service>.service
systemctl disable <service>.service
kill -9 <PID>

# DADA services:
#   dada-agent.service       → OpenClaw gateway port 18789 (@dadasuperaiagent_bot)
#   dada-litellm.service     → liteLLM API on port 5051
#   dada-api-proxy.service   → API proxy on port 5050
#   opencode-bot.service     → OpenClaw gateway port 18791
#   tg-chatbot.service       → /opt/tg-bot/bot.py
```

### Hermes Dashboard Self-Hosting (Web UI + Caddy Reverse Proxy)

The Hermes Agent has a built-in web dashboard for config management, API keys, and session browsing. Setting it up on a server involves three phases:

**Phase 1 — Build the Web UI:**\n```bash\ncd /root/.hermes/hermes-agent\n# Install npm deps (one-time) — MUST run at monorepo root first\nnpm install\n# Build the dashboard frontend (outputs to hermes_cli/web_dist/)\ncd web && npm run build\n# Build output: ~1.8MB index.js, ~103KB CSS → hermes_cli/web_dist/\n```\n\n**Pitfall — build from wrong directory:** `npm run build` for the web UI must run from `web/`, NOT from the monorepo root. The root `npm run` has no `build:web` script. The build command is: `cd web && npm run build`. The output dir `hermes_cli/web_dist/` is relative to the monorepo root, so it's in the package directory (`web/../hermes_cli/web_dist/`). If the build fails with TS errors about missing `@nous-research/ui`, run `npm install` at the monorepo root first (this installs workspace packages).

**Phase 2 — Start the Dashboard:**
```bash
# The dashboard needs fastapi + uvicorn in the Hermes venv
/root/.hermes/hermes-agent/venv/bin/python3 -m pip install fastapi uvicorn aiofiles jinja2 python-multipart websockets

# Start on localhost (internal only — no auth exposure risk)
hermes dashboard --host 127.0.0.1 --port 9119 --skip-build

# Verify
ss -tlnp | grep 9119
curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:9119/   # → 200
```

**Common failures:**\n- `cannot import name 'IncEx' from 'pydantic.main'` — pydantic version mismatch. Run `pip install -e .` in the Hermes venv to sync deps, or install fastapi explicitly with `pip install fastapi uvicorn`. The IncEx class was added in pydantic 2.13+; older pydantic versions lack it when fastapi tries to import it.\n- `ModuleNotFoundError: No module named 'hermes_cli.web_dashboard'` — Dashboard is NOT a Python module; use the CLI entry point: `hermes dashboard ...` or `python3 -m hermes_cli.main dashboard ...`
- `ImportError: Web UI dependencies not installed` — missing fastapi/uvicorn. Install them explicitly in the Hermes venv.
- `✗ --skip-build was passed but no web dist found` — Build first with `cd web && npm run build`, then use `--skip-build`.

**Phase 3 — Caddy Reverse Proxy (External Access):**
```caddy
handle_path /dashboard* {
    reverse_proxy localhost:9119
}
```

Insert into the appropriate domain block in `/etc/caddy/Caddyfile` or `Caddyfile.part`, then reload:
```bash
caddy reload --config /etc/caddy/Caddyfile
```

**Persistence:** The dashboard process does NOT auto-restart on server reboot. Options:
- Add to PM2: `pm2 start hermes -- dashboard --host 127.0.0.1 --port 9119 --skip-build --name hermes-dashboard`
- Add to systemd service (preferred for production)
- Or use the Hermes Docker container with `HERMES_DASHBOARD=1` (s6-overlay manages it)

**Access:** `https://<domain>/dashboard/` — shows config editor, API key manager, session browser, cron job viewer, and plugin settings.

### Caddy vs Nginx Port Conflict

Nginx and Caddy both try to bind port 80/443. Check who owns the port:

```bash
ss -tlnp | grep :443   # who's on 443?
systemctl status caddy  # is caddy running?
```

When Caddy fails to start, diagnose with journalctl:

```bash
journalctl -u caddy --no-pager -n 10 | grep -i error
# → "listen tcp :443: bind: address already in use"  → nginx is on 443
# → "unrecognized directive: domain.com"              → syntax error in config
# → "code=killed, signal=KILL"                        → OOM or manual kill
```

Fix:
```bash
# If nginx is on 443 and you need Caddy:
systemctl stop nginx       # may need to also kill nginx processes
systemctl start caddy
caddy reload --config /etc/caddy/Caddyfile  # apply latest config

# If Caddy is on 443 and you need nginx:
systemctl stop caddy
systemctl start nginx

# You can also run both if Caddy uses non-standard port
# (but avoid conflicting site definitions)
```

### Postfix Catch-All for Domain Email Receiving

When Postfix has `mydestination` including `$mydomain`, it treats itself as the final destination for that domain. Without a matching local user or alias, unknown recipients bounce.

**Setup catch-all for domain:**

```bash
# Create or edit virtual alias file
echo "@kbizhub.com root" >> /etc/postfix/virtual

# Build the hash map
postmap /etc/postfix/virtual

# Enable virtual alias maps in Postfix
postconf -e "virtual_alias_maps = hash:/etc/postfix/virtual"

# Reload Postfix
postfix reload
```

**Test:**
```bash
mail -s "Test" something@yourdomain.com
# Check /var/mail/root for delivery
```

**Check current config:**
```bash
postconf mydestination           # shows which domains are treated as local
postconf virtual_alias_maps      # shows active alias maps
cat /etc/postfix/virtual         # alias entries
```

**Pitfalls:**
- Without virtual alias maps, unknown@yourdomain.com bounces with "unknown user"
- Creating individual aliases (`dm399@kbizhub.com root`) instead of catch-all works but requires adding each account name
- After editing `/etc/postfix/virtual`, ALWAYS run `postmap` to rebuild the hash, then `postfix reload`

### Mailgun API Authentication

Mailgun SMTP password doubles as API key for REST API calls:

```bash
# Auth: user=api, password=<SMTP password from /etc/postfix/sasl_passwd>
curl -s --user "api:<SMTP_PASSWORD>" "https://api.mailgun.net/v3/domains"
```

Useful for: domain verification, route management, credential listing without logging into dashboard.

### PM2 + Python Process Crash Loop (Wrong Interpreter)

**Root cause:** PM2 `fork_mode` defaults to using `node` as the interpreter. When the script path points to a Python venv binary (`venv/bin/uvicorn`), PM2 launches it under Node.js — Python import paths break (wrong venv context) → `ModuleNotFoundError` → crash loop. Symptom: `pm2 show <name>` shows restarts climbing rapidly (13+ in 1 minute).

**Fix — Use a bash wrapper script:**
```bash
# 1. Create a shell wrapper
cat > /path/to/start-server.sh << 'SCRIPT'
#!/bin/bash
cd /path/to/project
exec /path/to/venv/bin/uvicorn --app-dir . app.main:app --host 0.0.0.0 --port 8000 --workers 1
SCRIPT
chmod +x /path/to/start-server.sh

# 2. Delete old PM2 entry and recreate with bash interpreter
pm2 delete server-name 2>/dev/null
pm2 start /path/to/start-server.sh --name server-name --interpreter bash

# 3. Verify: pm2 show server-name → restarts = 0, status = online
#             ss -tlnp | grep PORT → uvicorn listening
```

**Pitfall:** If the old PM2 entry is not deleted first (`pm2 delete`), the new process may still use the old `node` interpreter path. Always delete before re-creating.

### DADA-AI Server Management (PM2 trap)

**PM2 auto-restart trap:** PM2 manages `dada-ai-server` (port 8000) via `start.sh` → `./venv/bin/uvicorn`. If you kill the port 8000 process, PM2 restarts it in <1s. Manually starting uvicorn then fails with `[Errno 98] Address already in use`. You will fight this in circles.

**Correct:** `pm2 restart dada-ai-server` (uses project venv at `/root/DADA-AI/server/venv/`).  
**To test manually:** `pm2 stop dada-ai-server` first, then start uvicorn, then `pm2 start dada-ai-server` when done.

## Operations Cheat Sheet

### Caddy
```bash
# Edit site config (SITES live in Caddyfile.part, not the main Caddyfile)
nano /etc/caddy/Caddyfile.part
# Check syntax
caddy fmt /etc/caddy/Caddyfile  # errors if invalid
# Reload (after ANY edit)
caddy reload --config /etc/caddy/Caddyfile
# Note: Caddyfile.part is imported by Caddyfile — always edit .part, reload Caddyfile
# ⚠️ After refactoring (splitting a root domain block into subdomain blocks),
#   check the bare/root domain still has a live config block:
#   grep "^example\.com\b" /etc/caddy/Caddyfile.* | grep -v ".bak"
#   A root domain missing its block = 525 SSL error through Cloudflare. 
#   Restore from .bak or add a redirect/subdomain reference block.

# ⚠️ Adding a subdomain alias to an existing site block
#   Caddy auto-provisions Let's Encrypt certs for ALL domains in the block:
#     privseai.com, social.privseai.com { ... }
#   No manual cert command needed — just add the domain and reload.
#   Certs stored at /var/lib/caddy/...certificates/.../<domain>/

# ⚠️ REVERSE_PROXY TARGET VERIFICATION:
# When debugging a reverse_proxy returning 502/525, verify the target BEFORE
# changing the config:
#   1. Check service on THIS server: ps aux | grep name; curl -s 127.0.0.1:PORT/health
#   2. Check Caddy target: grep -A2 'reverse_proxy' /etc/caddy/Caddyfile* | grep domain
#   3. Cross-ref topology table — misdirected proxy (e.g. pointing to
#      185.55.240.110 when service is localhost) is most common Caddy error
#   4. If REMOTE target, verify: timeout 3 bash -c 'echo > /dev/tcp/IP/PORT'
#   5. Fix: sed -i 's|reverse_proxy WRONG_IP:PORT|reverse_proxy 127.0.0.1:PORT|' Caddyfile
#   6. caddy reload; curl -sk https://domain.com/
```

### PM2 — Multi-Process Full-Stack Deployment (NestJS + Next.js)

For full-stack Node.js apps with separate backend (NestJS) and frontend (Next.js):

```bash
# 1. Backend (NestJS) — build + start
cd /root/project/backend
npm install && npm run build
pm2 start dist/main.js --name project-api

# 2. Frontend (Next.js) — build + start on different port
cd /root/project/web
npm install && npm run build
pm2 start npm --name project-web -- start -- -p 3001

# 3. Caddy routes: frontend receives /, backend receives /api/* with prefix strip
# fan.privseai.com {
#   handle /api/* {
#     uri strip_prefix /api
#     reverse_proxy localhost:5000
#   }
#   reverse_proxy localhost:3001
# }
```

**API path bridging:** When the frontend expects different API paths/response format than the backend provides, create an adapter controller (NestJS: new `@Controller()` class) that maps the frontend's expected routes to existing backend services and wraps responses in the expected format. Register it in the module's `controllers` array. This avoids modifying the frontend's built assets.

**Common pattern — database + backend + frontend + reverse proxy:**
```bash
# Full lifecycle
# 1. Create DB (PostgreSQL)
sudo -u postgres psql -c "CREATE DATABASE project_db;"
sudo -u postgres psql -c "ALTER USER postgres PASSWORD 'new_password';"

# 2. Backend
cd /root/project/backend && npm install && npm run build
npx prisma generate && npx prisma migrate deploy  # for Prisma ORM
pm2 start dist/main.js --name project-api

# 3. Frontend
cd /root/project/web && npm install && npm run build
pm2 start npm --name project-web -- start -- -p 3001

# 4. Caddy
# Add to /etc/caddy/Caddyfile, reload: caddy reload --config /etc/caddy/Caddyfile
```

### PM2 (General)
```bash
pm2 list                          # show all processes
pm2 restart <name>                # restart a process
pm2 logs <name> --lines 30        # view recent logs (--nostream for one-shot)
pm2 show <name>                   # details: restarts count, uptime, memory, script path
pm2 start <script> --name <name>  # add a new process
pm2 save                          # persist process list for reboot resurrection
pm2 startup                       # generate systemd service for auto-start on boot

# 🐍 PM2 + Python pitfall: silent exit
# If a Python script run by PM2 has no `if __name__ == "__main__"` block,
# PM2 shows "online" for 0s then "errored" with empty logs.
# Fix: add the entry point to the script, delete + re-start the PM2 process.

# 📡 Check Telegram bot health
TOKEN="<bot-token>"
curl -s "https://api.telegram.org/bot${TOKEN}/getMe"          # verify token valid
curl -s "https://api.telegram.org/bot${TOKEN}/getWebhookInfo"  # pending_update_count, errors

# Key processes on 225 server:
#   dada-super-agent-bot — standalone Python Telegram bot @dadasuperaiagent_bot, /root/dada-super-agent/
#   openclaw-gateway    — port 18789, agent gateway (also runs @dadasuperaiagent_bot via OpenClaw)
#   openclaude-bridge   — Claude API bridge
#   opencode-server     — OpenCode agent service
#   (openclaude user)   — run `sudo -u openclaude pm2 list` to see:
#     mythos-mcp        — MCP server (runs as openclaude)
#   mythos-mcp          — MCP server (root + openclaude user)
#   aionui-web          — AionUi dashboard
#   dada-ai-server      — DADA-AI backend
#   kbizhub-agent       — KbizHub agent service
```

### Docker Container Health Check Troubleshooting

Common pattern: container stays `unhealthy` or `health: starting` indefinitely.

**Diagnosis:**
```bash
# Inspect health check logs
docker inspect <name> --format '{{range .State.Health.Log}}Exit: {{.ExitCode}} {{.Output}}{{end}}' | head -5
# Check the configured health check command
docker inspect <name> --format '{{json .Config.Healthcheck}}' | python3 -m json.tool
```

**Fixes (from highest to lowest frequency):**

1. **Internal hostname not resolving** — Health check references a hostname that doesn't resolve inside the container (e.g., `puter.localhost`). Fix:
```bash
docker run --add-host <hostname>:127.0.0.1 ...
# docker-compose.yml: extra_hosts: - "puter.localhost:127.0.0.1"
```

2. **Health check endpoint doesn't exist** — Image's built-in check hits a non-existent path (e.g., `/test` → 404). Override:
```bash
docker run \
  --health-cmd "wget --no-verbose --tries=1 --spider http://127.0.0.1:PORT/ || exit 1" \
  --health-interval 30s --health-timeout 5s --health-start-period 40s --health-retries 3
# docker-compose.yml: healthcheck: { test: ["CMD","wget","--no-verbose","--tries=1","--spider","http://127.0.0.1:PORT/"], interval: 30s, timeout: 5s, start_period: 40s, retries: 3 }
```

3. **Volume permission denied** — Non-root container user (e.g., `uid=1000`) can't write to host-mounted volume:
```bash
mkdir -p /host/path && chown -R 1000:1000 /host/path
docker run -v /host/path:/container/path ...
```

4. **Boot takes longer than start_period** — Increase `--health-start-period` (60-90s for ES-heavy stacks).

### Docker Proxy Silent Failure (TCP OK, HTTP No Response)

**Symptom:** Container health check passes internally (`docker exec` curl to localhost works, container shows healthy), but external HTTP requests via the host's `127.0.0.1:<PORT>` timeout. TCP connection establishes (curl shows Connected to 127.0.0.1), HTTP request is sent, but no response ever arrives.

**Diagnosis:**
```bash
# 1. Container internal health check works
docker exec <container> curl -s localhost:<PORT>/health    # returns OK

# 2. Host to container via docker-proxy times out
curl -v -m 5 http://127.0.0.1:<PORT>/health               # TCP connected, HTTP sent, times out

# 3. Docker-proxy is running and listening
ss -tlnp | grep <PORT>                                     # docker-proxy listening on 127.0.0.1:<PORT>

# 4. Port mapping in iptables
iptables -t nat -L DOCKER -n | grep <PORT>                 # DNAT rule exists
```

**Root cause:** Two independent causes:

1. **UFW reload** (`ufw reload`) resets iptables rules, which can corrupt Docker's FORWARD chain and NAT rules. Docker containers continue running and pass internal health checks, but docker-proxy (userspace port forwarder) loses its connection tracking state.
2. **Missing `br_netfilter` kernel module** — without it, Docker's bridge iptables rules (DOCKER chain) never match, making all port forwarding depend on docker-proxy alone. The DOCKER chain shows ACCEPT rules with 0 packet counts when this module is absent.

Sometimes even `docker restart` doesn't fix it — the proxy binary itself may be in a broken state, or the kernel connection tracking was corrupted.

**Fixes (try in order):**

**Diagnosis — check `br_netfilter` module:**

Before attempting fixes, check if the `br_netfilter` kernel module is loaded. Without it, Docker's iptables bridge rules (DOCKER chain) never match, forcing ALL port forwarding through docker-proxy alone. First symptom: the DOCKER chain's ACCEPT rule for the container shows `0 packets`.

```bash
# Check if module is loaded
lsmod | grep br_netfilter
sysctl net.bridge.bridge-nf-call-iptables
# → "No such file or directory" = module NOT loaded

# Check DOCKER chain — if ACCEPT rules show 0 packets, br_netfilter is missing
iptables -L DOCKER -n -v | head -5
# → "0 0 ACCEPT 6 --  !docker0 docker0  0.0.0.0/0  172.17.0.2 tcp dpt:9000"
#   (0 packets = iptables rules not matching for bridge traffic)

# Fix: load the module and enable bridge iptables
modprobe br_netfilter
sysctl -w net.bridge.bridge-nf-call-iptables=1

# Persist across reboots
echo "br_netfilter" >> /etc/modules
echo "net.bridge.bridge-nf-call-iptables=1" >> /etc/sysctl.conf

# Verify — DOCKER chain packet count should now increment on access
```

**Fix 1 - Restart the container** (resets docker-proxy connection):
```bash
docker restart <container>
# Verify
curl -s -m 5 http://127.0.0.1:<PORT>/health
```

**Fix 2 - Restart Docker daemon** (regenerates all iptables rules):
```bash
systemctl restart docker
# Wait for containers to restart, then verify
```

**Fix 3 - Bypass docker-proxy via container IP directly:**
Requires that Tailscale hasn't broken bridge routing (see CRITICAL section above). Check first:
```bash
ping -c 1 $(docker inspect <container> --format '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}')
```
If ping fails (Tailscale policy routing issue), use Fix 4 instead.

**Fix 4 - Use `nsenter` to run commands inside the container's network namespace** (see `references/nsenter-docker-proxy-workaround.md`)

**Fix 5 - Docker exec + AWS SigV4 workaround:** When the container has `curl` but no Python/boto3, compute AWS Signature V4 headers on the host and execute via `docker exec curl` inside the container (see `references/docker-exec-sigv4-s3-workaround.md`).
This is the most reliable fix — it bypasses docker-proxy AND the host iptables entirely by running the client within the container's own network namespace. The container may not have the tools you need (e.g., Alpine containers lack Python/boto3), but you can run **host binaries** inside the container's network namespace:

```bash
# Get the container's PID
CONTAINER_PID=$(docker inspect --format '{{.State.Pid}}' <container>)

# Run any host command inside the container's network namespace
# Example: curl to localhost:PORT from inside the container's networking
nsenter -t $CONTAINER_PID -n curl -s http://localhost:<PORT>/health

# Example: use host's boto3 to talk to containerized S3/MinIO
nsenter -t $CONTAINER_PID -n python3 -c "
import boto3
client = boto3.client('s3',
    endpoint_url='http://localhost:9000',
    aws_access_key_id='...',
    aws_secret_access_key='...',
    config=botocore.client.Config(signature_version='s3v4'),
    region_name='us-east-1'
)
# Now listing works through container's network namespace
print(client.list_objects_v2(Bucket='my-bucket'))
"
```

**Key consideration: container PID may change** — if the container restarts between operations, the PID becomes stale. Always re-query the PID immediately before each `nsenter` call:
```python
# Bad — stale PID
PID = get_container_pid()
s3_download(PID, file)    # OK
s3_delete(PID, file)      # FAILS if container restarted in between

# Good — fresh PID each time
def s3_operation():
    pid = get_container_pid()  # re-query every time, don't cache
    nsenter -t $pid -n python3 ...
```

**Pitfall - `nsenter` fails with `No such file or directory`:** The container was restarted between getting the PID and using it. Always wrap `nsenter` in a try/except and re-query the PID on failure.

**Pitfall - Files stored as directories (RustFS/MinIO):** Some S3 implementations store objects as directories on disk (e.g., `du` shows 74GB but `ls -l` shows `drwxr-xr-x 3 rustfs rustfs 4096` for MP4 files listed as objects). `docker cp` will NOT extract the actual data — you MUST use the S3 API (boto3, mc, aws-cli) from inside the container's network namespace. The filesystem representation is internal metadata, not actual object content.

**Root cause:** UFW reload (`ufw reload`) resets iptables rules, which can corrupt Docker's FORWARD chain and NAT rules. Docker containers continue running and pass internal health checks, but the docker-proxy (userspace port forwarder) loses its connection tracking state. Restarting Docker regenerates all iptables rules.

**Pitfall - Running `ufw reload` after adding rules:** Always check container proxied services after any UFW rule change. If HTTP requests to forwarded ports time out, restart Docker or the affected containers.

### Docker (per-project)
```bash
cd /root/loops-fork
docker compose up -d              # start stack
docker compose down               # stop stack (add -v to remove volumes)
docker compose ps                 # check status
docker compose logs <service>     # view logs
docker compose exec <service> sh  # enter container

### Docker Image Migration (Cross-Server via save/load)
For moving Docker Compose apps between servers where images were built locally (no registry):

```bash
# STEP 1: Save images on source server
cd /opt/app
# Tag images with explicit names if they only have project prefix
docker images --format '{{.Repository}}:{{.Tag}}' | grep app_name
# Save all images of interest
docker save app_name-web:latest app_name-worker:latest | gzip > /tmp/app-images.tar.gz
echo "Saved: $(du -sh /tmp/app-images.tar.gz)"

# STEP 2: Rsync to target server via Tailscale
rsync -avz --progress -e 'ssh -p 2222' /tmp/app-images.tar.gz root@185.55.240.110:/tmp/
# ~574MB for a 3-image stack → ~112MB/s over Tailscale direct link

# STEP 3: Load images on target
ssh -p 2222 root@185.55.240.110 "gunzip -c /tmp/app-images.tar.gz | docker load"
# Each image: "Loaded image: app_name-web:latest" → verify with docker images

# STEP 4: Copy & adjust docker-compose.yml
# If source used build: context, change to image: tag:
#   build: ./Dockerfile → image: app_name-web:latest
# Adjust ports to avoid conflicts (3000→3103, 4000→4100)
# Update .env with new IPs (S3 endpoint, SMTP host via Tailscale)

# STEP 5: Start on target
ssh -p 2222 root@185.55.240.110 "cd /opt/app && docker compose up -d"

# STEP 6: Verify health
ssh -p 2222 root@185.55.240.110 "docker ps --filter name=app_name --format 'table {{.Names}}\t{{.Status}}\t{{.Ports}}'"

# STEP 7: Update Caddy proxy
# Change reverse_proxy targets from 127.0.0.1:PORT → 185.55.240.110:PORT
# caddy reload --config /etc/caddy/Caddyfile

# STEP 8: Stop old containers on source
cd /opt/app && docker compose stop && docker compose rm -f

# STEP 9: Verify public API
curl -s https://domain.com/api/v1/instance | python3 -c "import sys,json; d=json.load(sys.stdin); print(f'OK: {d[\"title\"]}')"
```

**Key decisions for image save/load vs rebuild:**
| Factor | save/load | rebuild on target |
|--------|-----------|------------------|
| Transfer size | Smaller (compressed layers) | Full source + deps |
| Time | Fast (~5 min for 574MB) | Slow (Composer/npm install) |
| Dependencies | Exact same | May differ (OS/arch) |
| Build tools needed | None | npm, Composer, gcc |

If the source build took 30+ min (PHP Composer, large npm audit), save/load is strictly better.
```

# Laravel artisan commands inside container
docker compose exec loops php artisan tinker --execute="\DB::table('pages')->insert([...])"
docker compose exec loops php artisan key:generate --force

### Editing Files Inside Docker Containers

When working with Dockerized apps (Loops, OwnCast, etc.), host `read_file`/`patch` tools cannot reach container filesystems. Use `docker exec` with shell commands instead:

```bash
# Read a file
docker exec <container> cat /path/in/container/file.vue

# Find specific lines
docker exec <container> grep -n "target text" /path/file.vue

# Edit with sed (replace first occurrence)
docker exec <container> sed -i 's/old_text/new_text/' /path/file.vue

# Edit specific line number
docker exec <container> sed -i '42s/old/new/' /path/file.vue

# Verify edits
docker exec <container> grep -n "new_text" /path/file.vue

# Copy file out → edit → copy back (for complex changes)
docker cp <container>:/path/file.vue /tmp/file.vue
# ... edit /tmp/file.vue with write_file or patch ...
docker cp /tmp/file.vue <container>:/path/file.vue
```

**Pitfalls:**
- `sed -i` with `g` flag replaces ALL occurrences — check line-specific targets first
- `docker cp` can overwrite files without confirmation
- Some containers lack `sed` (Alpine-based) — use `docker cp` instead
- After editing JS/Vue files in a Vite/Laravel app, rebuild with `npm run build` inside the container
- For template/view changes (Blade, HAML), a container restart suffices — no build needed
```

### Next.js (kbizlink)
```bash
cd /var/www/work-kbizlink
npx next build                    # build
npx next start -p 3001            # serve
# Kill old: kill $(lsof -ti:3001)
```

## Workflow

1. **Receive command** — short Korean, 2-3 words
2. **Quick state check** — `ls`, `ps aux`, `docker ps`, `lsof -i:<port>` to understand context
3. **Execute immediately** — no plan narration, no "I'll do X first, then Y"
4. **Confirm compact** — 1-2 lines, emoji prefix

### Mastodon Federation (Cloudflare Proxy Issue)

**Cloudflare orange cloud (proxied) breaks ActivityPub.** Mastodon uses HTTP Signatures for server-to-server federation. When Cloudflare proxies (`proxied=true`) the domain, it terminates TLS and re-encrypts — this can break the signature verification because the request body or headers may be modified.

**Symptoms of broken federation:**
- Other servers cannot follow your users
- Searches for remote users time out or return empty
- `/.well-known/webfinger` returns 404 without `Accept: application/jrd+json` header (returns 200 with it)
- ActivityPub actor endpoint (`/ap/users/:id`) returns 403 → **this is NORMAL** for unauthenticated requests; valid federation requests have HTTP Signatures and get 200.

**Fix: Set Cloudflare to DNS-only (gray cloud) for the Mastodon domain.**

```bash
# Via Cloudflare API
ZONE_ID="your-zone-id"
RECORD_ID=$(curl -s -H "Authorization: Bearer $CF_TOKEN" \
  "https://api.cloudflare.com/client/v4/zones/$ZONE_ID/dns_records?type=A&name=privseai.com" \
  | python3 -c "import json,sys; print(json.load(sys.stdin)['result'][0]['id'])")

curl -s -X PATCH \
  -H "Authorization: Bearer $CF_TOKEN" \
  -H "Content-Type: application/json" \
  "https://api.cloudflare.com/client/v4/zones/$ZONE_ID/dns_records/$RECORD_ID" \
  -d '{"type":"A","name":"example.com","content":"SERVER_IP","ttl":120,"proxied":false}'
```

**After switching to DNS-only:**
- Caddy handles TLS directly via Let's Encrypt (no Cloudflare SSL termination)
- ActivityPub HTTP Signatures work correctly (body reaches Mastodon unmodified)
- WebFinger: `curl -H "Accept: application/jrd+json" "https://domain/.well-known/webfinger?resource=acct:user@domain"` returns 200
- **Outbound federation also works** — you can resolve remote users
- All federation endpoints return proper Mastodon responses

**Pitfalls:**
- After switching to DNS-only, wait for DNS propagation (30-60s for TTL=120)
- Caddy must be able to get Let's Encrypt certs directly — ensure port 80 is accessible from internet (`tls admin@domain.com` works)
- Cloudflare's cache will still serve stale responses briefly
- ActivityPub actor endpoints (`/ap/users/:id`) return **403** without HTTP Signatures — this is CORRECT behavior, not a bug. Authorized federation requests include signatures and get 200.
- Some Cloudflare WAF rules can still interfere even in DNS-only mode if traffic routes through Cloudflare's proxy for other subdomains on the same zone

### Mastodon DB Recovery (Fresh DB After Volume Loss)

Postgres Docker volume can be reset by `docker compose down -v`, accidental cleanup, or corruption. The web container then enters a restart loop with `ActiveRecord::NoDatabaseError`.

**Full recovery workflow:**

```bash
# 1. Stop all containers, keep volumes
cd /root/dada-universe/services/mastodon
docker compose down

# 2. Start only DB, redis, es
docker compose up -d db redis es

# 3. Create database user + database
docker compose exec -T db psql -U postgres -c "CREATE ROLE mastodon WITH LOGIN PASSWORD 'mastodon_pass_2026' CREATEDB;"
docker compose exec -T db psql -U postgres -c "CREATE DATABASE mastodon OWNER mastodon;"

# 4. Verify .env.production has Docker Compose v2 service names
# DB_HOST=db (NOT mastodon-db)
# REDIS_HOST=redis (NOT mastodon-redis)
# ES_HOST=es (NOT mastodon-es)
# Docker Compose v2 resolves service names only, NOT container names

# 5. Run migration + seed
docker compose run --rm web bin/rails db:migrate
docker compose run --rm web bin/rails db:seed   # creates roles: Owner, Admin, Moderator

# 6. Create admin account
docker compose exec -T web bin/tootctl accounts create \
  username --email user@email.com --role Admin --confirmed --approve
# → generates random password, show user

# 7. Start all services
docker compose up -d

# 8. Verify
curl -sL -o /dev/null -w "%{http_code}" http://127.0.0.1:3000/   # → 200
curl -sL -H "Host: privseai.com" http://127.0.0.1:3000/ | head -5
```

**Pitfalls:**
- DB_HOST, REDIS_HOST, ES_HOST must use Docker Compose v2 **service names** (`db`, `redis`, `es`), NOT container names (`mastodon-db`, etc.). Old docker-compose v1 used project_service naming which Docker Compose v2 doesn't resolve.
- `docker compose restart` does NOT reload .env changes. Use `docker compose up -d` to recreate containers.
- The `--role Admin` string must match exactly (capital A) — check `SELECT name, position FROM user_roles` for available roles.
- After seed, roles exist but no users. Run `tootctl accounts create` to make the first admin.

### Mastodon (Self-Hosted on 225)

Deployment: Docker on **225** server
Containers: `mastodon-web-1`, `mastodon-sidekiq-1`, `mastodon-streaming-1`, `mastodon-db-1`, `mastodon-redis-1`, `mastodon-es-1`.

**Port conflict recovery** — If another container takes port 3103 (Mastodon web port on 110), check with `docker ps`: if web shows `3103/tcp` without a host binding (`0.0.0.0:3103->3103/tcp`), fix: `docker stop <offending> && docker rm mastodon-web-1 && docker compose up -d web`.

**TRUSTED_PROXY_IP** — Mastodon needs to know the reverse proxy's IP for correct remote IP detection. On 110, set `TRUSTED_PROXY_IP=127.0.0.1/8,::1,185.55.243.225` in .env.production. Singular env var name (not TRUSTED_PROXY_IPS). Without this, ActivityPub signatures fail and WebFinger returns wrong host.

**Haml Template — Version Cache Busting:**
When modifying `dada-nav.js` or `dada-nav.css`, always bump the `?v=N` parameter in `application.html.haml`:
```haml
%link{ rel: "stylesheet", href: "/dada-nav.css?v=6" }/
%script{ src: "/dada-nav.js?v=13", defer: true }
```
Increment N by 1 for each change. Without this, browsers serve cached old versions and the user won't see the update. Increment BOTH CSS and JS versions independently when both change.

### Loops Laravel APP_URL (window.appConfig Fix)

**Symptom:** Page loads HTML shell but Vue app shows blank/white screen. All API calls fail (CORS/connection refused from browser). `window.appConfig.app.url` shows `http://localhost`.

**Root cause:** The `APP_URL` env var defaults to `http://localhost` when not set in `.env`. This value is injected into the frontend as `window.appConfig.app.url` via `FrontendService::getAppData()` → `SettingsFileService::generatePublicConfig()`. The Axios base URL becomes `http://localhost` — browsers interpret this as the user's local machine, not the server.

**Fix:**

```bash
# 1. Set APP_URL in container .env
docker exec loops-app bash -c 'echo "APP_URL=https://loops.privseai.com" >> /var/www/html/.env'

# 2. Clear Laravel config cache
docker exec loops-app php artisan config:clear
docker exec loops-app php artisan cache:clear

# 3. Regenerate frontend settings cache (this injects app.url into window.appConfig)
docker exec loops-app php artisan tinker --execute="app(App\Services\SettingsFileService::class)->generatePublicConfig();"

# 4. Verify
curl -s https://loops.privseai.com/ | grep -oP 'app\.url[^,]+'
# → "app.url":"https://loops.privseai.com"
```

**Pitfall:** `config:clear` only clears the compiled config cache. The frontend settings are cached separately via Laravel's Cache facade — `cache:clear` OR explicit `generatePublicConfig()` call is required. Without step 3, the old `http://localhost` persists in the HTML despite the `.env` change.

### Loops Vite Frontend Build (Circular Dependency Fix)

**Symptom:** After running `npm run build`, the Vue app fails to mount in browser. JS console error: `"Class extends value undefined is not a constructor or null"`. The page shows blank white.

**Root cause:** Vite's `rollupOptions.output.manualChunks` splits `node_modules` into named vendor chunks (e.g., `vendor-vue`, `vendor-video`, `vendor-data`, `vendor`). When two chunks cross-import each other (e.g., `vendor` ← → `vendor-video`), the ES module circular dependency causes the second module to receive a partially-initialized module — class extensions resolve to `undefined`.

**Detection — check for circular imports between vendor chunks:**
```bash
# Check if vendor chunks import from each other
head -1 public/build/assets/vendor-*.js
# If vendor-XXX.js imports from vendor-video-XXX.js AND vice versa → circular
```

**Fix — merge all vendor chunks into one:**

In `vite.config.js`, change ALL vendor chunk return values to a single chunk name:

```
BEFORE — each named chunk:
  return 'vendor-vue'
  return 'vendor-meta'
  return 'vendor-data'
  return 'vendor-video'  ← this one causes circular dependency with 'vendor'
  return 'vendor'

AFTER — single chunk eliminates all cross-imports:
  return 'vendor-all'  (apply to ALL vendor return statements)
```

Then rebuild:
```bash
docker exec -u root -w /var/www/html loops-app npm run build
```

**If `npm install` fails with missing packages (e.g., `unplugin-auto-import`, `unplugin-vue-components`):**
```bash
# These packages are often in devDependencies — install explicitly
docker exec -u root -w /var/www/html loops-app npm install --include=dev
docker exec -u root -w /var/www/html loops-app npm run build
```

**Verification:**
```bash
# Check the new build has no vendor-video-*.js
ls /var/www/html/public/build/assets/vendor-*.js | sort
```

**Pitfalls:**
- Merging all vendor chunks increases the single vendor chunk to ~8MB (gzip: ~2.5MB) — still acceptable for production
- Always check the HTML modulepreload links after rebuild to ensure the new hashes are referenced
- The `@vite()` Blade directive reads `manifest.json` — no manual HTML changes needed after a rebuild
- If `npm run build` fails with `EACCES` on `.vite-temp/`, run as root: `docker exec -u root ...`

### Loops Docker .env Recovery:
When the Loops `.env` has an unquoted value with whitespace (e.g., `APP_NAME=Privseai Loops`), the container enters a restart loop at startup with "Failed to parse dotenv file". Fix by passing the corrected value as a `-e` flag:
```bash
docker run -d --name loops-app -e APP_NAME="Privseai Loops" ... loops-fork-loops
```
The `-e` flag overrides the env_file value for that single variable. For permanent fixes, edit `.env` in the docker-compose project root and `docker compose up -d` to recreate containers.

```bash
docker exec mastodon-web-1 bin/rails runner "<ruby code>"
```

**UI Text Customization (Locale Patching in Docker):**

To change navigation/UI labels in Korean Mastodon without rebuilding the Docker image (e.g., changing "게시물" → "app" on the profile posts tab):

**Step 1 — Identify and edit locale keys:**

```bash
# Frontend (React): key is "account.posts" in ko.json
# Backend (Rails views): key is "posts_tab_heading" in ko.yml
grep -n "게시물" /root/mastodon/app/javascript/mastodon/locales/ko.json
grep -n "posts_tab_heading" /root/mastodon/config/locales/ko.yml
```

Edit the files on the host at `/root/mastodon/`.

**Step 2 — Copy into running containers:**

```bash
docker cp /root/mastodon/app/javascript/mastodon/locales/ko.json \
  mastodon-web-1:/opt/mastodon/app/javascript/mastodon/locales/ko.json
docker cp /root/mastodon/config/locales/ko.yml \
  mastodon-web-1:/opt/mastodon/config/locales/ko.yml
# Also copy to sidekiq container if it exists
docker cp /root/mastodon/app/javascript/mastodon/locales/ko.json \
  mastodon-sidekiq-1:/opt/mastodon/app/javascript/mastodon/locales/ko.json
```

**Step 3 — Patch compiled JS files directly (the locale data is bundled by Vite):**

```bash
# Find the compiled ko locale JS file (hash suffix may vary)
ls /opt/mastodon/public/packs/intl/ko-*.js

# Patch the specific key
docker exec -u root mastodon-web-1 bash -c \
  'sed -i "s/\"account.posts\":\"게시물\"/\"account.posts\":\"app\"/g" \
    /opt/mastodon/public/packs/intl/ko-*.js'

# Re-create gzipped version (nginx gzip_static may serve it)
docker exec -u root mastodon-web-1 bash -c \
  'gzip -c /opt/mastodon/public/packs/intl/ko-*.js > /tmp/ko_new.js.gz \
    && cp /tmp/ko_new.js.gz /opt/mastodon/public/packs/intl/ko-*.js.gz'

# Repeat for sidekiq container
```

**Step 4 — Restart web container:**

```bash
docker restart mastodon-web-1
```

**Key locale keys on the profile page:**
| Key | Default (EN) | Korean | Location |
|-----|-------------|--------|----------|
| `account.posts` | Posts | 게시물 | Profile header posts count tab |
| `account.posts_with_replies` | Posts & replies | 게시물과 답장 | Profile filter |
| `account.filters.posts_only` | Posts | 게시물 | Profile filter dropdown |
| `posts_tab_heading` | Posts | 게시물 | Settings export table heading |

**Pitfalls:**
- The Mastodon web Docker image (`ghcr.io/mastodon/mastodon`) has Node.js but no `yarn`/`npm` at runtime — you cannot run `assets:precompile` inside the container. Direct JS patching (`sed`) is the only option.
- The compiled locale files are at `/opt/mastodon/public/packs/intl/ko-*.js` (note: `/opt/mastodon`, not `/mastodon`)
- Always patch BOTH the `.js` and `.js.gz` files (nginx may serve the gzip version)
- The sidekiq container also needs the locale files for admin views
- `docker compose restart` doesn't reload env changes, use `docker compose up -d` instead; but for locale changes only, `docker restart mastodon-web-1` suffices

**Enable Registration:**
```ruby
Setting.registrations_mode = 'open'
```

**Run Trends Refresh Scheduler:**
```ruby
Scheduler::Trends::RefreshScheduler.new.perform
```

**Check trending statuses:**
```bash
# Admin pending trends
curl -s "https://privseai.com/api/v1/admin/trends/statuses" \
  -H "Authorization: Bearer $TOKEN"

# Public trending
curl -s "https://privseai.com/api/v1/trends/statuses?limit=10" \
  -H "Authorization: Bearer $TOKEN"

# Admin approve a status for trending
curl -s -X POST "https://privseai.com/api/v1/admin/trends/statuses/{id}/approve" \
  -H "Authorization: Bearer $TOKEN"
```

**DB access:**
```bash
docker exec mastodon-db-1 psql -U mastodon -d mastodon -c "SELECT ..."
```

**DADA Nav System (v10 Dynamic Fetch):** The navigation system now uses a **dynamic fetch architecture**. `dada-nav.js` v10 fetches `privseai.com/menu` every 30 seconds and injects top/bottom nav bars via `innerHTML`. See `references/dada-nav-system.md` for full architecture, pitfalls (React outerHTML conflict, cache busting, systemd conflict), and file locations.

**Custom Views (DADA Nav Injection) — Legacy/Static Fallback:**
Mastodon supports overriding layout templates via Docker volume mounts. The custom `application.html.haml` injects CSS/JS nav over Mastodon. Path: `/root/mastodon/custom/views/layouts/application.html.haml` mounted to `/mastodon/app/views/layouts/application.html.haml`. The nav system has a **dual-layer architecture**: the HAML template (server-rendered, initial load) AND `dada-nav.js` (client-side JS injector that re-applies nav after React re-renders) — **BOTH must be updated in sync** when changing navigation links. Also bump version params (`?v=N`) for cache busting. After editing: `docker restart mastodon-web-1`. See `references/mastodon-selfhosted-setup.md` for full details and pitfalls.

**Nav structure — top bar (current as of 2026-05-31):**  
```haml
%nav#dada-nav.dada-nav{ role: "navigation", "aria-label": "DADA Navigation" }
  %a.dada-nav-logo{ href: "https://app.privseai.com" } DADA
  .dada-nav-links
    %a{ href: "https://nspotv1.com/tv/broadcast" } 📺 TV
    %a{ href: "https://peertube.kbizhub.com" } 🎬 Videos
    %a{ href: "https://jusomoa.site" } 🔗 다링크
    %a{ href: "https://chat.privseai.com" } 👤 내정보
```

**Nav structure — bottom tab bar (current as of 2026-05-31):**  
```haml
%nav#dada-tabbar.dada-tabbar{ role: "navigation", "aria-label": "DADA Tab Bar" }
  %a.dada-tab-item{ href: "https://app.privseai.com", "data-tab": "apps" }
    %span.dada-tab-icon D
    %span.dada-tab-label DADA
  %a.dada-tab-item{ href: "https://api.privseai.com/#/shopping", "data-tab": "shopping" }
    %span.dada-tab-icon 🛒
    %span.dada-tab-label 쇼핑
  %a.dada-tab-item{ href: "https://loops.privseai.com", "data-tab": "loops" }
    %span.dada-tab-icon 📱
    %span.dada-tab-label 숏츠
  %a.dada-tab-item{ href: "https://chat.privseai.com", "data-tab": "chat" }
    %span.dada-tab-icon 💬
    %span.dada-tab-label Chat
  %a.dada-tab-item{ href: "https://live.privseai.com", "data-tab": "live" }
    %span.dada-tab-icon 🔴
    %span.dada-tab-label 라이브팬
```

**To verify nav changes after restart:**
```bash
# Check hrefs of all nav links
docker exec mastodon-web-1 cat /mastodon/app/views/layouts/application.html.haml
# Or use browser_console from the browser tool:
# Array.from(document.querySelectorAll('#dada-tabbar a')).map(a => ({href: a.href, label: a.querySelector('.dada-tab-label')?.textContent}))
```

**⚠️ Haml Template Pitfall — Unbalanced Brackets:**
The `#{}` interpolation inside Ruby method calls in Haml requires proper quoting. WRONG:
```haml
- SiteUpload::FAVICON_SIZES.each do |size|
  %link{ rel: 'icon', sizes: #{size}x#{size}, href: frontend_asset_path(icons/favicon-#{size}x#{size}.png) }/
```
This causes `Haml::SyntaxError (Unbalanced brackets.)`. CORRECT:
```haml
- SiteUpload::FAVICON_SIZES.each do |size|
  %link{ rel: 'icon', sizes: "#{size}x#{size}", href: frontend_asset_path("icons/favicon-#{size}x#{size}.png") }/
```
Key rule: Inside `%tag{ RubyHash }`, `#{}` interpolation needs the surrounding string to be quoted with `"`. Unquoted `icons/favicon-#{size}` is parsed as undefined Ruby variables.

**📱 Bottom Tab Bar CSS Pitfall — Desktop Hiding:**
The `dada-nav.css` file at `/var/www/dada-nav/dada-nav.css` has this media query that hides the tab bar on desktop:
```css
@media (min-width: 1024px) {
  .dada-tabbar { display: none; }
  body { padding-bottom: 0 !important; }
}
```
**Symptom:** 하단메뉴 shows on iPhone/Android but NOT on Windows/desktop. Fix: remove or comment out this media query. Then bump `?v=N` in the HAML `<link>` tag and `docker restart mastodon-web-1`.

**Active Tab Detection Pitfall:**
When changing tab URLs/labels, the `getCurrentTab()` function in `dada-nav.js` must be updated to handle the new hostname or path. Each subdomain (app.privseai.com, loops.privseai.com, api.privseai.com) needs a dedicated case. Example:
```javascript
if (host === "loops.privseai.com") return "loops";
if (host === "api.privseai.com") {
  if (hash === "#/shopping") return "shopping";
  return "apps";  // default for api domain = DADA tab
}
```
Without this, the wrong tab stays highlighted when navigating between services.

**File Sync Checklist (applies after EVERY nav change):**
1. Edit `dada-nav.js` at `/var/www/dada-nav/dada-nav.js`
2. Copy to Mastodon: `cp /var/www/dada-nav/dada-nav.js /root/mastodon/custom/public/dada-nav.js`
3. Edit HAML at `/root/mastodon/custom/views/layouts/application.html.haml`
4. Bump `?v=N` in both `<link>` (CSS) and `<script>` (JS) tags for cache busting
5. Edit `dada-nav.css` at `/var/www/dada-nav/dada-nav.css` if needed
6. Copy CSS: `cp /var/www/dada-nav/dada-nav.css /root/mastodon/custom/public/dada-nav.css`
7. `docker restart mastodon-web-1`
8. Verify: browser_console to check hrefs/active-tab class

**⚠️ Haml Data Attribute Pitfall — Hyphenated attrs:**
Ruby hash syntax `{ 'data-website-id': 'value' }` causes `Haml::SyntaxError (Unbalanced brackets.)` on older Haml versions. Use HTML-style `()` syntax instead:
```haml
%script(defer src="https://example.com/script.js" data-website-id="uuid-here")
```
Or use raw HTML output:
```haml
!= '<script defer src="https://example.com/script.js" data-website-id="uuid-here"></script>'
```

**Auto-posting (aagag.com → Mastodon):** Script at `/root/scripts/post-aagag-to-mastodon.py` fetches articles and posts to `@dada` via API with media. Runs every 2 min via cron. Tracks posted URLs in `/root/.aagag-posted.json`. See `references/mastodon-selfhosted-setup.md`.

**Cloudflare zone separation:** `privseai.com` has its OWN zone (ID: `becd687e88dcf8b61036c0b07895eec2`) — separate from `ontvkorea.com`. Cache purges must target the correct zone.

**SMTP relay:** Host Postfix at `172.25.0.1:587`, `SMTP_AUTH_METHOD=none`. Postfix needs Docker IP ranges in `mynetworks`. Check SPF includes server IP.

**OIDC / Social Login (Google):**
Set env vars in `.env.production` (Mastodon loads via `env_file` in docker-compose.yml):
```
OIDC_ENABLED=true
OIDC_DISPLAY_NAME=Google
OIDC_ISSUER=https://accounts.google.com
OIDC_DISCOVERY=true
OIDC_SCOPE=openid,email,profile
OIDC_UID_FIELD=sub
OIDC_CLIENT_ID=... (from Google Cloud Console)
OIDC_CLIENT_SECRET=... (from Google Cloud Console)
OIDC_REDIRECT_URI=https://privseai.com/users/auth/openid_connect/callback
OIDC_SECURITY_ASSUME_EMAIL_IS_VERIFIED=true
```
**Pitfall:** `docker compose restart` does NOT reload `.env` changes. Use `docker compose up -d` to recreate containers with new env vars.

### Umami Analytics (Self-Hosted)

**Deployment:** Docker on 110 server, config at `/root/umami/docker-compose.yml`.
Container: `ghcr.io/umami-software/umami:postgresql-latest` + PostgreSQL 15.

**Port:** `3002` on 110 (bound to `0.0.0.0`, not `127.0.0.1` — needs external access for Caddy proxy).

**DNS:** Create A record for `umami.privseai.com` pointing to 225 IP (185.55.243.225). Use **grey cloud (proxied=false)** to avoid SSL handshake issues (525 error) when Caddy does TLS on the origin.

**Caddy (on 225 server):**
```caddy
umami.privseai.com {
  tls admin@privseai.com
  reverse_proxy http://185.55.240.110:3002
}
```
Save at `/etc/caddy/Caddyfile.umami` and import from main Caddyfile. `caddy reload --config /etc/caddy/Caddyfile`.

**Default login:** admin / umami (change immediately after first login).

**Tracking code:** `<script defer src="https://umami.privseai.com/script.js" data-website-id="SITE_UUID"></script>`
Site UUID obtained from Umami API or dashboard after creating a website.

**Inject into Mastodon:** Add to `<head>` in `application.html.haml`. Use Haml HTML-style `()` syntax:
```haml
%script(defer src="https://umami.privseai.com/script.js" data-website-id="generated-uuid-here")
```

**Pitfall — 525 SSL error with Cloudflare proxy:** If `umami.privseai.com` is proxied (orange cloud), Cloudflare terminates TLS and connects to origin (Caddy) on 443. Caddy's Let's Encrypt cert for the subdomain may not be ready, causing 525. Fix: set `proxied=false` (grey cloud) so Cloudflare passes traffic directly. Or add a specific A record for the subdomain with `proxied=false`.

**Pitfall — Port binding:** Umami must be bound to `0.0.0.0` (not `127.0.0.1`) in docker-compose ports section, otherwise the 225 → 110 Caddy proxy gets 502 Bad Gateway.

## Tailscale Configuration

Tailscale connects all three servers + user laptops on a single tailnet (`buldak747@`). Exit node features enable geo-bypass for services like Telegram login.

**⚠️ CRITICAL: Tailscale policy routing breaks Docker bridge networking.** This is the most impactful server-ops finding on this infrastructure. See next section.

| Device | Tailscale IP | Role | Location |
|--------|-------------|------|----------|
| `privseai` (225) | `100.92.78.41` | Main server | Germany (Layer7, Frankfurt) — eth0 IP 185.55.243.225 |
| `p2p` (110) | `100.116.169.93` | Secondary server | France (Layer7, Paris) |
| `brian-macbookpro` | `100.95.132.17` | Exit node provider | Vietnam |
| `vps-6fc99282` (VPS3) | `100.87.68.4` | Monitor server | - |
| `kommau` | `100.83.188.5` | Windows client | - |

### ⚠️ CRITICAL: Tailscale Policy Routing Breaks Docker Bridge Port Forwarding

**Two distinct failure modes:**

**Mode A — Docker bridge connectivity breakage:**

**Root cause:** Tailscale installs a policy routing rule `5270: from all lookup 52` that evaluates BEFORE the main routing table (32766). This table routes ALL unmatched traffic through tailscale0. Docker bridge subnets like `172.30.0.0/16` are NOT in table 52 by default, so traffic destined for containers goes through tailscale0 instead of the Docker bridge.

**Symptom (silent failure):**
```
# Container health check passes internally
docker exec <container> curl -s localhost:<PORT>/health    # ✅ returns OK

# docker-proxy listens on host port
curl -v -m 5 http://127.0.0.1:<PORT>/health                # ❌ TCP connects, HTTP sends, no response

# Ping from host to container fails (routed through tailscale0)
ping 172.30.0.4    # ❌ 100% packet loss
```

**Diagnosis:**
```bash
# 1. Check routing — does it go through tailscale0?
ip route get 172.30.0.4
# → 172.30.0.4 dev tailscale0 table 52 src 100.x.x.x    ← WRONG! Should use bridge

# 2. Confirm tailscale policy rule exists
ip rule list
# → 5270: from all lookup 52

# 3. Check what's in table 52
ip route show table 52
# → likely missing the Docker bridge subnet
```

**Fix — add bridge subnet route to table 52:**
```bash
# Add route for the Docker bridge network through the actual bridge interface
ip route add <SUBNET>/16 dev <BRIDGE_IFACE> table 52

# Example for phantom bridge (172.30.0.0/16 on br-7b4f1a98186a):
ip route add 172.30.0.0/16 dev br-7b4f1a98186a table 52

# Verify: ping should now work
ping -c 1 172.30.0.4    # ✅ success

# Verify: docker-proxy should now work
curl -s -m 5 http://127.0.0.1:3100/health    # ✅ returns response
```

**Persist across reboots:**
```bash
cat > /etc/systemd/system/fix-docker-routes.service << 'EOF'
[Unit]
Description=Fix Docker bridge routes in Tailscale table
After=network.target docker.service
Requires=docker.service

[Service]
Type=oneshot
ExecStart=/bin/sh -c 'ip route add 172.30.0.0/16 dev br-7b4f1a98186a table 52 2>/dev/null; exit 0'
RemainAfterExit=yes

[Install]
WantedBy=multi-user.target
EOF
systemctl daemon-reload
systemctl enable fix-docker-routes.service
```

**Full list of affected bridge networks:** Check all `br-*` interfaces with active containers:
```bash
ip -o link show | grep "state UP" | grep "br-" | cut -d: -f2
# For each active bridge, get its subnet and add equivalent route to table 52
```

**Mode B — DERP routing causes high latency / false location appearance:**

When `tailscale up --accept-routes` or `tailscale set --accept-routes` is used, Tailscale adds `default dev tailscale0` to table 52 (priority 5270 < main table 32766). ALL traffic then routes through the Tailscale WireGuard tunnel instead of the physical interface.

**Symptoms:**
- `ifconfig.me` shows unexpected IP (VNPT instead of Layer7, or the exit node's IP)
- Latency to nearby servers is 200-300ms when it should be <10ms
- `ip route get 8.8.8.8` → `dev tailscale0` instead of `dev eth0`
- Mistakenly diagnosing the wrong server location

**Diagnosis:**
```bash
# Check which routing table is winning
ip route get 8.8.8.8
# → dev tailscale0 = going through Tailscale DERP
# → via 185.55.243.1 dev eth0 = going direct through physical interface

ip rule list
# → 5270: from all lookup 52  (tailscale policy route)
# → 32766: from all lookup main

ip route show table 52 | grep default
# → default dev tailscale0  (this is what causes the problem)
```

**Fix: Reset Tailscale to remove the unwanted default route:**
```bash
tailscale up --reset --ssh --accept-dns
```
This clears all non-default settings (exit node, accept-routes, etc.) and removes the `default dev tailscale0` from table 52. After reset, traffic goes directly through the physical interface.

**Alternative — check the actual server location without Tailscale interference:**
```bash
# Force IPv4 through the physical interface
curl -4 --interface <ETH0_IP> ifconfig.me  # e.g., 185.55.243.225

# Or check eth0's own IP geolocation
curl -s ipinfo.io/<ETH0_IP>
```

**Pitfall — The VNPT IP (113.189.59.155) was misdiagnosed as the physical location:**
On this infrastructure, the 225 server is physically in Frankfurt (Layer7, 185.55.243.225/24), NOT Vietnam. The VNPT IP appeared only because Tailscale's DERP relay (Hong Kong) was routing traffic out through VNPT. After resetting Tailscale routing, the server shows its real Layer7 IP and achieves 5.9ms to Telegram EU.

**Exit node activation failure:** On Tailscale 1.98.4, setting `--exit-node=<IP>` via `tailscale set` or `tailscale up` saves the preference (ExitNodeID in debug prefs) but does NOT activate routing (Self.ExitNode stays False, ExitNodeIP stays empty). This may occur when:
- The exit node (macOS) has not approved the connection
- The macOS firewall blocks forwarded traffic
- Tailscale version mismatch between client and server

If the exit node doesn't activate, the only fix is either (a) ensure the exit node approves on its end, or (b) reset tailscale (`tailscale up --reset --ssh --accept-dns`) to clear the broken exit node setting. Do NOT leave broken exit node settings. They add `default dev tailscale0` routing that degrades performance.

### Exit Node Usage (Telegram Login Bypass)

Telegram blocks logins from Germany IP (`2a00:1911:...`). Use the MacBook Pro in Vietnam as exit node:

```bash
# Step 1: Set exit node (routes ALL traffic via Vietnam)
tailscale set --exit-node=100.95.132.17
sleep 2
curl -s ifconfig.me   # → 113.189.59.155 (Vietnam IP)

# Step 2: Run Telethon login (or other geo-blocked operations)
# ... Telethon send_code_request + sign_in ...

# Step 3: IMMEDIATELY disable exit node after operation
tailscale set --exit-node=""
```

### ⚠️ CRITICAL PITFALL: Exit Node Breaks OVH Private Networking

When the exit node is active, **ALL traffic routes through the exit node's location**, including traffic between OVH servers on the same private network (225 → 110).

**Symptom:** SSH to `185.55.240.110` (110 server) times out while exit node is active. Ping shows 100% packet loss.

**Cause:** The Tailscale exit node routes every packet through the remote device. The OVH private IPs (`185.55.240.x`, `185.55.243.x`) are routed via Vietnam instead of the local OVH backbone.

**Fix:** Immediately disable the exit node:
```bash
tailscale set --exit-node=""
```

**Workflow pattern:** Always pair exit node usage with an immediate disable:
```
set exit node → run geo-sensitive operation → disable exit node
```
Never leave the exit node active when doing multi-server operations.

## Telegram Upload Operations (Telethon)

Upload USADISK-downloaded Korean TV videos to Telegram channels using Telethon (user account, not bot).

### Setup

| Key | Value |
|-----|-------|
| Phone | `+61432027773` |
| API_ID | `34033840` |
| API_HASH | `1d8861118bf118b65599979bfb3f7e11` |
| Session file | `~/.tg_upload_session.session` |
| Script | `/root/scripts/tg_upload.py` |

### Login Flow (Geo-Blocked)

Telegram blocks the Germany-based OVH IP. Must use Tailscale exit node (above):

```python
client = TelegramClient(session_file, API_ID, API_HASH)
await client.connect()
r = await client.send_code_request(PHONE)       # sends code to user's Telegram
await client.sign_in(PHONE, CODE, phone_code_hash=r.phone_code_hash)
```

**Critical:** Each `send_code_request()` sends a NEW code and invalidates previous ones. Always ask for the LATEST code. The phone_code_hash ties a specific code to a specific request.

### 2FA Handling

```python
try:
    await client.sign_in(PHONE, CODE, phone_code_hash=hash)
except SessionPasswordNeededError:
    await client.sign_in(password=TF_PASSWORD)
```

### Upload

```bash
python3 tg_upload.py <video> <chat_id> --phone +61432027773 --caption "title"
```

### Pitfalls

- **Code expires quickly** — new `send_code_request()` invalidates prior codes
- **FloodWait** — too many failed attempts triggers Telegram rate limiting (30m+)
- **Session file ≠ authorized** — file exists but `sign_in()` may have failed; always check `is_user_authorized()`
- **Exit node must be off** after login to restore 110 server SSH access
- **Phone blocked?** If the phone number is hit by SendCodeUnavailableError, switch to **Selenium + Telegram Web** (QR code or session file). See `references/selenium-telegram-web-login.md` for the full Selenium workflow.

## Puter Web OS Behind Caddy Reverse Proxy

Puter is a self-hosted Web OS in a Docker container. Exposing it behind Caddy with the correct external domain requires coordinated configuration at three layers.

### Layer 1 — Caddy (External Entry)

```caddy
puter.kbizhub.com {
    encode gzip zstd

    handle /auto* {
        root * /var/www/privseai/puter-landing
        file_server
    }

    handle {
        reverse_proxy localhost:4100 {
            header_up Host {host}               # pass real domain to Puter
            header_up X-Forwarded-Proto https   # required for trust_proxy
            header_up X-Forwarded-For {remote_host}
        }
    }
}
```

**Critical:** `header_up Host {host}` passes the browser's real domain (`puter.kbizhub.com`) to Puter, NOT `puter.localhost`. Without this, Puter's frontend generates API URLs with the wrong origin.

**`X-Forwarded-Proto: https`** is mandatory when Puter runs behind a TLS-terminating reverse proxy and the config has `trust_proxy: true`. Without it, `req.protocol` returns `http` and the frontend generates API URLs as `http://puter.kbizhub.com:4100/...` instead of `https://puter.kbizhub.com/...`.

### Layer 2 — Puter Config (`/etc/puter/config.json`)

```json
{
    "domain": "puter.kbizhub.com",
    "api_base_url": "https://puter.kbizhub.com",
    "api_origin": "https://puter.kbizhub.com",
    "origin": "https://puter.kbizhub.com",
    "trust_proxy": true,
    "allow_all_host_values": true,
    "allow_no_host_header": true
}
```

| Key | Purpose |
|-----|---------|
| `domain` | Primary domain Puter identifies as. Controls GUI URLs, cookie domain, canonical URLs |
| `api_base_url` | Overrides API endpoint the frontend JS uses |
| `api_origin` / `origin` | Fixes `app_origin` and `gui_origin` in the GUI config HTML (otherwise derived from `req.protocol + req.hostname`) |
| `trust_proxy` | Enables Express to read `X-Forwarded-Proto` header — fixes `req.protocol` to `https` |
| `allow_all_host_values` | Bypasses Puter's hostname validation for reverse-proxied requests |

**Pitfall — `origin` vs `api_origin`:** The `#originFromRequest()` method in PuterHomepageService checks `config.origin` first. If not set, it falls back to `${req.protocol}://${config.domain}`. When Caddy passes `Host: puter.kbizhub.com` AND `X-Forwarded-Proto: https`, Puter correctly computes `https://puter.kbizhub.com`. Without `origin` set, this also works IF `trust_proxy` AND `X-Forwarded-Proto` are both correct.

**Editing the config inside Docker:**
```bash
docker cp puter:/etc/puter/config.json /tmp/puter-cfg.json
# modify /tmp/puter-cfg.json on host
docker cp /tmp/puter-cfg.json puter:/etc/puter/config.json
docker restart puter
```

### Layer 3 — Puter Express Routing Fixes

When Puter receives `Host: puter.kbizhub.com`, Express parses `puter` as a subdomain. Two code paths need patching:

**Fix A — hostRedirects.js (prevents 302 redirect to static hosting domain):**

```javascript
// File: /opt/puter/dist/src/backend/core/http/middleware/hostRedirects.js
const RESERVED_SUBDOMAINS = new Set([
    'puter',          // ← ADD THIS LINE
    'api', 'js', 'dav',
    'about', 'developer', 'docs', 'editor', 'markus', 'pdf', 'apps',
    'puter-app-icons',
    'onlyoffice',
]);
```

Without this, `createUserSubdomainRedirect` redirects `puter.kbizhub.com` → `site.kbizhub.com` because `puter` is treated as a user-created subdomain.

**Fix B — server.js subdomain route gate (prevents 404 on root):**

```javascript
// File: /opt/puter/dist/src/backend/server.js
// Line ~416: Change
if (req.subdomains && req.subdomains.length > 0) {
// To:
if (req.subdomains && req.subdomains.length > 0 && !req.subdomains.includes("puter")) {
```

The original code calls `next('route')` for ANY subdomain, skipping homepage routes. The patched version allows the `puter` subdomain through.

**Implementation:** Modify the compiled `.js` files inside the container (Docker restart preserves these changes since they're in the writable layer).

### Puter App Registration via SQLite

To bulk-register apps in Puter (e.g., from a scraped business directory):

```bash
# 1. Copy DB out
docker cp puter:/opt/puter/volatile/runtime/puter-database.sqlite /tmp/puter-db.sqlite

# 2. Insert apps (use correct user_id!)
sqlite3 /tmp/puter-db.sqlite << 'SQL'
INSERT INTO apps (uid, name, title, index_url, owner_user_id, approved_for_listing)
VALUES ('app-ekt-uuid-goes-here', 'ekt-1', '업소명', 'https://domain.com/apps/1.html', 3, 1);
SQL

# 3. Copy back
docker cp /tmp/puter-db.sqlite puter:/opt/puter/volatile/runtime/puter-database.sqlite
docker restart puter
```

**⚠️ CRITICAL: `owner_user_id` must match the Puter user who will see the apps.** The `user-can-edit` filter in AppDriver returns only apps where `owner_user_id = actor.user.id`.

**Find the correct user:**
```bash
docker exec puter node -e '
const s = require("better-sqlite3")("/opt/puter/volatile/runtime/puter-database.sqlite", {readonly: true});
console.log(s.prepare("SELECT id, username FROM user").all());
'
```

**Common mistake:** Using `user_id=1` (system user) instead of the actual user (e.g., `user_id=3` for "dada"). Apps owned by the system user never appear on the desktop.

### GUI Bundle Not Found

If Puter's HTML loads but the desktop is blank and bundle.min.js returns 404:

```
/opt/puter/dist/                         # wrong — only has config.default.json + extensions/
/opt/puter/src/gui/dist/bundle.min.js    # correct — 3.7MB compiled UI
```

The HTML references `/dist/bundle.min.js` via the `gui_bundle` config (default: `/dist/bundle.min.js`). The static file serving from `gui_assets_root` only covers `./src/gui/src/`, not `./src/gui/dist/`.

**Fixes (any one):**
1. Add a new route in HomepageController: `router.use("/dist", ..., express.static(path.join(gui_assets_root, "dist")))`
2. Copy the file: `docker exec puter cp /opt/puter/src/gui/dist/bundle.min.js /opt/puter/dist/`
3. In Caddy, serve `/dist/*` directly from the gui dist directory

### Pitfalls

- **JSON parse error on login:** The `/auto` page sets `puter_auth_token` cookie. If Puter's domain config doesn't match the actual domain (`puter.kbizhub.com` vs `puter.localhost`), the frontend JS can't reach the API. Check `gui({...})` in the HTML for correct `api_base_url`, `app_origin`, `gui_origin`.
- **`owner_user_id=1` trap:** The `system` user (id=1) is NOT the same as the desktop user. Always find the correct user with `SELECT id, username FROM user`.
- **`trust_proxy: false` (default):** Without this, `req.protocol` stays `http` even with `X-Forwarded-Proto: https`. The frontend generates API URLs with `http://puter.kbizhub.com:4100/...` which times out from the browser (wrong host + port).
- **Docker restart preserves js patches:** Modifications to compiled `.js` files in `/opt/puter/dist/` survive container restart because they're in the container's writable overlay layer. Only `docker rm + docker run` resets them.
- **Huge number of apps (226+):** Puter handles it fine. No special indexing needed. But the desktop may load slowly on first render.
- **No icon = uses default:** Puter apps with `icon: null` get a default icon in the desktop. Setting an icon requires base64 SVG/PNG data in the `icon` column.
- **`approved_for_listing=1`:** Required for the app to appear in the App Center. NOT required for desktop visibility — owner's apps show regardless.

## Support Files

| File | Description |
|------|-------------|
| `references/docker-compose-troubleshooting.md` | Docker Compose failure patterns: port conflicts, networking, permissions, health checks |
| `references/owncast-pixelfed-onlyfans-integration.md` | OwnCast + PixelFed + OnlyFans Clone integration plan: service state, Caddy configs, SSO, webhook chain |
| `references/docker-volume-write.md` | Writing config to Docker named volumes — `docker run --rm -v` technique, pitfall with `docker cp`, permission handling |  
| `references/nextjs-theme-injection.md` | Injecting external CSS/themes into Next.js apps (todaybest → kbizlink case study) |
| `references/mem0-selfhosted-setup.md` | Mem0 self-hosted Docker setup, CLI init, and agent mode account claiming |
| `references/telegram-bot-troubleshooting.md` | Telegram bot PM2 diagnostics: corrupted token restoration from backup, ingress timeout recovery, gateway crash-loop fixes, WebSocket error non-issues |
| `references/postfix-dovecot-mail-server.md` | Self-hosted mail server with Postfix + Dovecot + Cloudflare DNS — virtual domains, IMAP, firewall, pitfalls |
| `references/loops-cross-server-migration.md` | Loops (Pixelfed) MySQL DB dump/restore across servers, S3 endpoint switching, .env migration, Caddy route verification |
| `references/dada-nav-system.md` | DADA Navigation System v10 — dynamic fetch architecture, key files, Caddy routes, SPA hooks, cache busting, HAML sync, React outerHTML pitfall, systemd conflict recovery |
| `references/cross-server-source-migration.md` | Generic rsync-based source code migration: discovery, per-project exclusion patterns, parallel background transfers, verification |
| `references/php-s3fs-realpath-workaround.md` | PHP `realpath()` returns false for files on s3fs FUSE mounts; fix: dirname+basename workaround; multi-storage file manager pattern |
| `references/rustfs-crash-recovery.md` | RustFS/MinIO S3 container crash recovery: permission fix, bucket recreation, credential propagation, inside-container diagnostics, Docker networking blind spot workaround, binding address config |
| `references/wordpress-mu-plugin-permissions.md` | WordPress mu-plugin permission fix — files written as root:root 600 need chown to www-data for WordPress to load them |
| `references/nsenter-docker-proxy-workaround.md` | nsenter-based workaround for broken docker-proxy (TCP connects, no HTTP response) — run host tools inside container's network namespace; canonical S3 boto3 patterns for RustFS/MinIO access |\n| `references/docker-exec-sigv4-s3-workaround.md` | Docker exec + AWS SigV4 signing workaround for broken docker-proxy — compute SigV4 headers on host, execute via `docker exec curl` inside container; no boto3 needed in container |
| `references/selenium-telegram-web-login.md` | Selenium + Telegram Web login workflow for when Telethon phone login is blocked — QR code, phone number, and session file transfer approaches |
| `references/puter-domain-migration.md` | Puter Web OS domain migration from subdomain to apex: Cloudflare DNS API, Caddy redirect + static file bypass, conflict resolution between imported Caddy configs |

## SSH Connectivity Troubleshooting

**Symptom:** ping works, web ports (80/443) respond, but SSH (22/2222) times out.
→ **Meaning:** SSH service is DOWN, not the server. The server is alive and serving web.

**Diagnosis (from any server with network access):**
```bash
# 1. Ping check
ping -c 2 -W 3 <SERVER_IP>          # PASS = server is up

# 2. Quick TCP port scan for common ports
for port in 22 2222 80 443 3000 8080 8443 9090; do
  timeout 2 bash -c "echo > /dev/tcp/<IP>/$port" 2>/dev/null \
    && echo "  Port $port: OPEN" || echo "  Port $port: closed/filtered"
done

# 3. If web ports open but SSH closed → SSH service issue, not network/DDoS
#    Web = 80/443 OPEN, SSH = 22/2222 CLOSED → restart SSH on the target
```

**Recovery (requires out-of-band console access — IPMI, KVM, hosting panel, or another SSH session from a different IP):**

*Without* out-of-band console, your only options are:
- **Provider control panel** — many VPS providers (OVH, Hetzner, Contabo, Layer7) offer web-based KVM/VNC or "emergency SSH" via their customer portal
- **Whois to identify the provider**: `whois <SERVER_IP> | grep -i "org-name\|descr\|netname"` → find the ISP, then search for their control panel URL
- **API restart** — some providers offer REST APIs to restart servers (check if credentials are saved locally)
- **Cron-based watchdog** (prevention): add a cross-server SSH health check that auto-restarts sshd on failure

```bash
# On the target server (if console is available):
systemctl status sshd      # check if service is running
systemctl restart sshd     # restart if hung
journalctl -u sshd -n 20   # check for auth/startup errors
ss -tlnp | grep :22        # verify SSH is listening
```

If SSH is genuinely down and no console access exists, the quickest recovery is often asking the hosting provider's support for a reboot via their admin panel.

**Root causes seen:**
- `sshd` process OOM-killed (high memory load on small VPS)
- `fail2ban` banned the source IP permanently (check `fail2ban-client status sshd`)
- Firewall rule change (verify `iptables -L -n | grep 22`)
- OS update that upgraded openssh-server and didn't restart the daemon
- **UFW blocked the user's own IP** — most common case when Tailscale exit node is in use. The exit node IP (`113.189.59.155` for Vietnam) is accidentally added to `ufw deny` as "SSH Attacker". When exit node routes traffic, the source IP appears as the exit node's IP, getting blocked. **Fix:** `ufw delete deny from <EXIT_NODE_IP>`.

### SSH Recovery via Tailscale Backdoor

When SSH is down on the public IP (timeout on ports 22/2222) but ping and web ports (80/443) work, the server may still be accessible via Tailscale:

```bash
# 1. Verify server is on the same tailnet
tailscale status | grep -i "<servername>"
# → Look for a 100.x.x.x IP

# 2. SSH via Tailscale IP (the tailscale0 interface has its own UFW allow rule)
ssh -p <PORT> -i ~/.ssh/<KEY> root@100.x.x.x "hostname"

# 3. Diagnose from inside
systemctl status sshd          # is SSH running?
ss -tlnp | grep :22            # is SSH listening?
ufw status numbered            # which ports are allowed?
iptables -L f2b-sshd -n        # is the source IP banned?

# 4. Fix UFW (add SSH ports + remove blocked IP)
ufw allow 22/tcp               # SSH port 22 may not be in UFW
ufw delete deny from <BLOCKED_IP>   # remove self-blocked IP

# 5. Verify public SSH restored
ssh -p <PORT> root@<PUBLIC_IP> "hostname"
```

**Prerequisite:** The recovery machine (225) must have SSH keys that work on the target via Tailscale IP. The `~/.ssh/id_225to110` key works for 110 via both Tailscale and public IP.

**Key insight:** UFW usually has a rule `Anywhere on tailscale0 ALLOW IN` that makes the Tailscale interface bypass all other UFW rules. This creates a reliable recovery path even when the public IP is fully firewalled.

**Prevention:** Add a cron-based SSH health check between servers:
```bash
*/5 * * * * ssh -o ConnectTimeout=5 -o StrictHostKeyChecking=no root@110 "echo OK" || echo "110 SSH DOWN"
```

## Pitfalls

**Pitfall — `ambigous site definition` on same domain across imports** — When two imported files define the same site block (`kbizhub.com` in both `Caddyfile.kbizhub` and `Caddyfile.puter`), Caddy errors: `ambigous site definition: kbizhub.com`. Fix: consolidate — keep each site in exactly ONE file:
  ```bash
  # Find conflicts
  grep -n "^kbizhub.com\b" /etc/caddy/Caddyfile.* | grep -v ".bak"
  # Remove from less-appropriate file
  sed -i 's/^kbizhub.com kbizlink.com {/kbizlink.com {/' /etc/caddy/Caddyfile.kbizhub
  # Also remove inline blocks that got duplicated to imports
  sed -i '/^usdt.kbizhub.com {$/,/^}$/d' /etc/caddy/Caddyfile
  caddy reload --config /etc/caddy/Caddyfile
  ```

- ⚠️ **Puter user account mismatch** — After container restart or fresh login, Puter creates a new random user. If the user doesn't see their apps (업소앱), check which account is logged in:
  ```bash
  # Check current user in localStorage
  # Browser console: JSON.parse(localStorage.getItem('user')).username
  
  # Check all users and app owners
  sqlite3 /root/puter/volatile/runtime/puter-database.sqlite "SELECT id, username, email FROM user;"
  sqlite3 /root/puter/volatile/runtime/puter-database.sqlite "SELECT owner_user_id, COUNT(*) FROM apps GROUP BY owner_user_id;"
  ```
  Apps owned by `user_id=3` (dada) only appear when logged in as `dada`. New visitor accounts (`pink_street_4565` style) have zero apps. Fix: log out and sign in as the correct user. Delete unwanted auto-created accounts via the user table or Puter admin panel.
  
- ⚠️ **Puter subdomain routing — three-CNAME pattern** — Puter Express uses `req.subdomains` for route selection (`subdomain: 'api'` routes). Instead of patching JS code, use separate subdomains with different Host headers:
  - `puter.kbizhub.com` → Caddy passes `Host: puter.kbizhub.com` → Express sees no subdomain → serves homepage
  - `api.kbizhub.com` → Caddy passes `Host: api.kbizhub.com` → Express sees subdomain `api` → serves API routes
  - `kbizhub.com` → Can serve static HTML (업소 리스트) instead of Puter
  Puter config: `domain: "puter.kbizhub.com"`, `api_base_url: "https://api.kbizhub.com"`
  ```bash
  # Find conflicts
  grep -n "^kbizhub.com\b" /etc/caddy/Caddyfile.* | grep -v ".bak"
  # Remove from less-appropriate file
  sed -i 's/^kbizhub.com kbizlink.com {/kbizlink.com {/' /etc/caddy/Caddyfile.kbizhub
  # Also remove inline blocks that got duplicated to imports
  sed -i '/^usdt.kbizhub.com {$/,/^}$/d' /etc/caddy/Caddyfile
  caddy reload --config /etc/caddy/Caddyfile
  ```

- ⚠️ **Puter domain migration: old subdomain + new apex** — When moving Puter from `puter.kbizhub.com` to `kbizhub.com`, update Caddy config AND DNS AND the old subdomain simultaneously:
  1. DNS: update A record to point to 225
  2. Caddy: add `kbizhub.com { reverse_proxy localhost:4100 }` + Puter static file bypasses
  3. Caddy: change `puter.kbizhub.com` to `redir https://kbizhub.com{uri} 301`
  4. Check for conflicts: any other Caddy import file may still define `kbizhub.com`
  5. Reload Caddy — it auto-provisions Let's Encrypt cert for the new domain
  6. Verify: `curl -sk --resolve kbizhub.com:443:127.0.0.1 https://kbizhub.com/` → 200

- 🚫 **Container isolation trap** — Containers on a custom Docker bridge network (e.g., `loops-fork_loops-network`, `172.23.0.0/16`) **cannot** reach host services via any IP — not `localhost`, not the Docker gateway (`172.x.0.1`), not `host.docker.internal`. Changing the host service to bind `0.0.0.0` does NOT fix this. Workarounds: (a) run consumer code on the HOST, using `docker exec` for DB operations and direct HTTP/minio client for the rest; (b) `network_mode: host` on the consumer container (loses isolation); (c) run the host service as a container on the same Docker network.

- 🚫 **DO NOT** narrate your planned steps before executing. The user will say "아니" and you lose trust.
- 🚫 **DO NOT** ask questions the server state can answer. Check with a tool call instead.
- 🚫 **DO NOT** touch unrelated projects when user specifies `만작업` (only-work).
- 🚫 **DO NOT** restart services without knowing the current state first (check `ps`/`docker ps`).
- ✅ If ambiguous, do a quick diagnostic (1-2 commands) before executing.
- ✅ If user corrects you (`아니`), stop immediately, re-evaluate, and correct course.
- ✅ Confirm with minimal output — status emoji + one-line result.
- 🚫 **DO NOT claim completion without verification** — saying "✅ 완료!" before actually executing the file writes and container restart will get caught by the user ("다시체크 연결안됌"). Always re-read the patched file or use browser_console to check hrefs/API responses after container restart before declaring success.
- ⚠️ **WordPress mu-plugin permissions** — `write_file` creates files as `root:root 600`. WordPress (`www-data`) silently skips unreadable mu-plugins. After creating/changing any mu-plugin: `chown www-data:www-data -R wp-content/mu-plugins/ && chmod 644 wp-content/mu-plugins/*.php`. Check `wp-content/debug.log` for `Permission denied` errors.
- ⚠️ **Docker Container Port Conflict** — When two containers try to bind the same host port (e.g., `dropshipping_storefront` and `mastodon-web-1` both on 3000), the first to start wins. The second container starts but its port doesn't map to the host (check `docker ps` — no host port in the Ports column). Fix: `docker stop <offending_container>` then remove + recreate the blocked container: `docker rm <blocked_container> && docker compose up -d <service>`.
- ⚠️ **Docker container networking** — New containers after `docker compose up -d` may fail DNS resolution for service hostnames. Symptoms: "Temporary failure in name resolution", status "Restarting". Fix: `docker compose down -v && docker compose up -d`.
- ⚠️ **Docker compose env file changes** — `docker compose restart` does NOT reload `.env` file changes. Use `docker compose up -d` to recreate containers with new env vars.
- ⚠️ **Caddyfile.part vs Caddyfile** — Main config at `/etc/caddy/Caddyfile` imports `Caddyfile.part` for site definitions. Always edit `.part`, reload with `caddy reload --config /etc/caddy/Caddyfile`.
- ⚠️ **/etc/hosts domain → 127.0.1.1 mapping** — Cloud-init or manual config may add entries like `127.0.1.1 privseai.com privseai` to `/etc/hosts`. This causes the server itself (and its local services like Certbot/curl) to resolve the domain to localhost instead of the public IP. Symptoms: Certbot fails to validate challenges, Caddy gets unexpected loopback routing, local curl tests with `-H Host:` behave differently than `--resolve`. Fix: `sed -i '/127.0.1.1 privseai/d' /etc/hosts`. Verify with `host privseai.com` (should show Cloudflare IPs, not 127.0.1.1).
