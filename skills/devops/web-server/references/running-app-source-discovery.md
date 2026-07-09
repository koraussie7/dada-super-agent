# Running App Source Discovery

When a user asks about a specific web app at `domain.tld/path` and you need to find
where its source code lives on disk, use this discovery workflow.

## Step 1 — Check Caddy (or Nginx) Config

Get the route handler from the Caddyfile:

```bash
grep -n "/danang\|handle_path /danang\|reverse_proxy.*:87" /etc/caddy/Caddyfile
```

Look for:
- `handle_path /path/* { root * /some/path; file_server }` → static files
- `handle_path /path/* { reverse_proxy localhost:PORT }` → proxied backend
- `handle /path/* { reverse_proxy localhost:PORT }` → proxied backend (entire path)

## Step 2 — Find the Running Process

If it's a reverse proxy to a backend server:

```bash
# Find which process listens on the proxy target port
lsof -i :PORT

# Or use ss for a more portable version
ss -tlnp | grep PORT
```

Output shows the PID, e.g.:
```
python3  3740864  root  14u  TCP localhost:8771 (LISTEN)
```

## Step 3 — Get the Exact Source Command

```bash
# Read the full command line including script path and args
cat /proc/PID/cmdline
# Output is NUL-separated: /usr/bin/python3\0/var/www/danang/backend/main.py\0

# Human-readable version:
tr '\0' ' ' < /proc/PID/cmdline
# Output: /usr/bin/python3 /var/www/danang/backend/main.py

# Or with xargs:
xargs -0 echo < /proc/PID/cmdline
```

### Restarting a FastAPI Server

```bash
# 1. Kill old process
kill $(pgrep -f "main.py.*PORT") 2>/dev/null
sleep 1

# 2. Verify port is free
lsof -i :PORT | grep LISTEN
# If any output → kill -9 PID

# 3. Start new server (use terminal background=true)
cd /path/to/backend && python3 main.py

# 4. Wait for startup
sleep 2

# 5. Verify with GET (not HEAD — FastAPI returns 405 for HEAD)
curl -s http://127.0.0.1:PORT/api/test | head -5
```

## Step 4 — Verify Backend & Frontend Layout

Backend directory (from cmdline above):
- `/var/www/danang/backend/main.py` — Python FastAPI app
- `/var/www/danang/backend/` — backend code + dependencies

Frontend directory (check Caddyfile for static root, or sibling dirs):
```bash
ls -la /var/www/danang/frontend/
# Typical output: index.html, detail.html, register.html, admin.html, puter-apps/
```

## Step 5 — Check Server Health

```bash
# Quick health check (backend API)
curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:8771/danang/api/info

# Frontend static access through Caddy
curl -sk -o /dev/null -w "%{http_code}" https://privseai.com/danang/
```

## UI Restoration from Obsidian Plans

When the user asks "restore the original UI" and the current files appear modified:

1. **Search Obsidian vault** for project plan files:
   ```bash
   grep -rl "danang\|Da Nang\|project-name" /root/obsidian-vault --include="*.md" 2>/dev/null
   ```

2. **Read the plan** — look for implementation code blocks inside markdown:
   - Task sections often contain full `<!DOCTYPE html>` code blocks
   - The plan file usually lives at a descriptive Korean path like `/root/obsidian-vault/다낭 업소광고판 플랜.md`

3. **Extract and restore** — write the original code blocks directly:
   ```bash
   # Copy the original code from the plan and write to frontend/
   # The plan is authoritative — it was written when the project was first built
   ```

4. **Verify** — both backend API and frontend should respond with HTTP 200

## Typical Server Patterns

| Route | Type | How to Discover |
|-------|------|-----------------|
| `/path/*` → `reverse_proxy localhost:PORT` | Backend app | `lsof -i :PORT` → `cat /proc/PID/cmdline` |
| `/path/*` → `root * /var/www/...` | Static files | Check Caddyfile root path |
| `/path/*` → `reverse_proxy localhost:PORT` + static | Hybrid | Static served by Caddy, API proxied |
