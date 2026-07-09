# PM2 Gateway Management (OpenClaw + OpenCode)

This server uses PM2 (not systemd) to manage the OpenClaw gateway, OpenCode server, and OpenCode Telegram bot. PM2 provides auto-restart on crash and reboot persistence via `pm2 startup` + `pm2 save`.

## Managed Services

| Name | Purpose | Port | Manager |
|------|---------|------|---------|
| `opencode-telegram-bot` | OpenCode Telegram bot (@Ooopencode_bot) | — | PM2 |
| `opencode-server` | OpenCode API server | 4096 | PM2 |
| `openclaw-gateway` | OpenClaw multi-channel gateway | 18789 | PM2 |
| `dada-ai-server` | DADA-AI Hermes Server (Python FastAPI backend) | 8000 | PM2 |
| `hermes-agent` | Hermes Agent (AI + API server for Remote Connect) | 8643 | **Not PM2** (runs as direct Python process via Hermes) |

> **Hermes API server (port 8643):** This is the Hermes Agent itself, serving the Remote Connect API. It is NOT managed by PM2 — it runs as a direct Python process spawned by the `hermes` CLI or autostart mechanism. It provides an OpenAI-compatible API at `http://<server>:8643/v1/` with auth via `Authorization: Bearer <api_key>`. The API key is configured in `~/.hermes/config.yaml` under `api_server.key`. Port 8643 must be open in UFW for remote Hermes Desktop clients to connect. For local-only access, restrict with `ufw deny 8643`.

## Status

```bash
pm2 list
```

**Reading the output:**
| Column | What to look for |
|--------|-----------------|
| `status` | Should be `online` |
| `restarts` (↺) | 0-5 over days = healthy. **10+ = port/process conflict.** 70+ = critical — see PM2 vs Systemd Conflict section. |
| `cpu` | Idle gateway: 0-5%. **50-100% at idle = stuck/broken process.** |
| `version` | Should match the actual OpenClaw package version. Mismatch means `pm2 restart` needed. |

### ⚠️ Don't Trust `ps aux` for PM2 Process Args

PM2 passes command-line arguments through its own mechanism, NOT through the kernel's `/proc/PID/cmdline`. This means:

```bash
# ❌ Unreliable — shows only the script path, not the args
ps aux | grep openclaw
# → node /usr/lib/node_modules/openclaw/dist/index.js  (args MISSING)

# ✅ Use pm2 show to see actual args
pm2 show openclaw-gateway | grep -E 'script path|script args'
# → script path: /usr/lib/node_modules/openclaw/dist/index.js
# → script args: gateway --port 18789  (args PRESENT)
```

Always use `pm2 show <name>` to verify the command + args of a PM2-managed process.

## Common Operations

### Restart a Service

```bash
pm2 restart <name>
# e.g. pm2 restart openclaw-gateway
```

### View Logs

```bash
pm2 logs <name> --lines 50 --nostream
# e.g. pm2 logs openclaw-gateway --lines 50 --nostream
```

### Stop / Start

```bash
pm2 stop <name>
pm2 start <name>
```

### Add a New Service (Node.js)

```bash
pm2 start <script> --name <name> -- <args>
# Example for OpenClaw gateway:
pm2 start /usr/lib/node_modules/openclaw/dist/index.js \
  --name openclaw-gateway -- gateway --port 18789
```

### Add a New Service (Python / Non-Node.js)

PM2 is Node.js-native — it cannot run Python binaries like `uvicorn` directly. Attempting `pm2 start /path/to/uvicorn` results in `SyntaxError: Unexpected identifier 'uvicorn'` because PM2 tries to `require()` it as a Node module.

**Fix: Use a shell script wrapper.**

```bash
# 1. Create startup script
cat > /path/to/project/start.sh << 'SCRIPT'
#!/usr/bin/env bash
cd "$(dirname "$0")"
exec ./venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 2
SCRIPT
chmod +x /path/to/project/start.sh

# 2. Start via PM2
pm2 start /path/to/project/start.sh --name my-python-service

# 3. Verify
sleep 5
ss -tlnp | grep <PORT>          # → shows python3/uvicorn listening
curl -s http://localhost:<PORT>/health
```

Key:
- `exec` replaces bash with Python, keeping the process tree clean
- `cd "$(dirname "$0")"` makes relative imports work from project root
- No `--interpreter` flag needed — PM2 treats `.sh` as a regular executable
- PM2 shows the shell script as `script` path; the actual Python process runs under different PIDs

### Save Process List (after any change)

```bash
pm2 save
```

## Auto-Start on Reboot

Already configured via `pm2 startup systemd` and `pm2 save`. To verify:

```bash
pm2 startup
# → "[PM2] Init script already configured"
pm2 status
# → All services should show "online"
```

## Startup Sequence (after server reboot)

PM2 auto-starts all saved processes on boot. The startup sequence matters:

1. **OpenCode server** (`opencode-server`) must be running before the Telegram bot can connect
2. **OpenClaw gateway** (`openclaw-gateway`) is independent — no dependency on the above
3. **OpenCode Telegram bot** (`opencode-telegram-bot`) connects to the OpenCode server at `localhost:4096`

If services fail to start in the right order, manually restart:

```bash
pm2 restart opencode-server opencode-telegram-bot openclaw-gateway
```

### ⚠️ PM2 vs systemd --user Conflict (Common on Reboot)

OpenClaw may also have a **systemd --user service** (`openclaw-gateway.service`) that auto-starts on boot independently of PM2. When both orchestration layers try to start the same gateway on the same port, a conflict occurs:

**Symptom:** After reboot, `pm2 list` shows `openclaw-gateway` with `restarts: 78+` and uptime keeps resetting. The gateway port (18789) is bound by a PID that PM2 does NOT own.

```bash
# 1. Check if a systemd --user service is running
systemctl --user list-units --type=service --state=running 2>/dev/null | grep openclaw

# 2. Stop and disable it (so only PM2 manages it)
systemctl --user stop openclaw-gateway.service
systemctl --user disable openclaw-gateway.service

# 3. Kill any ghost process still holding the port
kill -9 $(ss -tlnp | grep 18789 | grep -oP 'pid=\K\d+')

# 4. Restart the PM2 version
pm2 restart openclaw-gateway --update-env

# 5. Verify
ss -tlnp | grep 18789   # → should show PM2's node PID
pm2 list                # → restarts should stop incrementing, uptime grows
```

**Diagnosis checklist:**
- `pm2 list` → restarts column (70+ = likely conflict)
- `ss -tlnp | grep 18789` → compare PID to PM2's PID
- `ps -p <PID> -o ppid= | xargs ps -o args= -p` → if PPID is systemd --user (PID ~1017), that's the conflict
- `systemctl --user list-units` → shows the conflicting service

**Prevention:** After initial PM2 setup, always check and disable the systemd --user service:
```bash
systemctl --user disable openclaw-gateway.service 2>/dev/null || true
pm2 save
```

## Process Discovery: Is This PM2 or a Ghost?

When you find a Node.js process on port 18789 (or any known PM2-managed port) and you're not sure if it belongs to PM2, use this chain:

```bash
# 1. Find the PID holding the port
ss -tlnp | grep 18789
# → users:(("node",pid=1481806,fd=26))

# 2. Trace its parent PID
ps -o ppid,pid,args -p 1481806
# → PPID=1546  PID=1481806  node /usr/lib/node_modules/openclaw/dist/index.js

# 3. Find what the parent (PPID) is
ps -o pid,args -p 1546
# → PID=1546  PM2 v6.x: God Daemon (/root/.pm2)
```

If PPID is the PM2 God Daemon (`/root/.pm2`), the process is PM2-managed. If PPID is systemd (PID ~1017), it's systemd-managed. If PPID is 1 (init), it was started independently.

## The `npm start` Trap

Running `npm start` or `npm run start` inside the OpenClaw directory (`/usr/lib/node_modules/openclaw/`) triggers the `start` script defined in `package.json`, which runs `node scripts/run-node.mjs`. This script:

1. Checks if OpenClaw is installed globally
2. If not, runs `npm link` or `npm install -g` to install it globally
3. This global installation often **registers OpenClaw with PM2** automatically via postinstall hooks
4. Then starts the process under PM2 management

**Consequence:** A seemingly innocent `npm start` can add a new PM2 entry or overwrite an existing one, causing process conflicts. Always check `pm2 list` before and after running any npm scripts in the OpenClaw directory.

## Troubleshooting

### Ghost Process After `pm2 delete`

`pm2 delete` removes the process from PM2's list but does NOT kill the running child process if it was detached. Verify:

```bash
# Check for lingering processes
ps aux | grep openclaw | grep -v grep
ss -tlnp | grep 18789

# If ghost PID found:
kill -9 <PID>
```

### Port Conflict on Gateway Restart

When killing and restarting the OpenClaw gateway, the old process may not release port 18789 immediately:

```bash
# 1. Find ALL processes tied to the gateway
ss -tlnp | grep 18789
ps aux | grep "openclaw.*gateway" | grep -v grep

# 2. Kill the port-holder specifically
kill -9 $(ss -tlnp | grep 18789 | grep -oP 'pid=\K\d+')

# 3. Wait for kernel to release (2-3 seconds)
sleep 3

# 4. Confirm port is free
ss -tlnp | grep 18789  # → should return nothing

# 5. Restart
pm2 restart openclaw-gateway --update-env
# OR (if not in PM2):
node /usr/lib/node_modules/openclaw/dist/index.js gateway --port 18789
```

**Ghost PID detection:** The process name in `ss` output shows `MainThread` (OpenClaw's main thread name), not the script name. This is the same process that `ps aux` shows as `/usr/bin/node ... openclaw/dist/index.js gateway`.

**Stuck on "[gateway] starting..."** — If the new gateway hangs at this log line for >30s, the port is likely still held by a ghost process. Kill it and retry.

**No log output during startup** — If `~/.openclaw/completions/openclaw.bash` is missing, the gateway may print a harmless error during startup but still initialize. Check `ss -tlnp | grep 18789` after 15-20s regardless of log output.

### Service Stuck in "online" But Not Listening

PM2 reports the process as "online" (status column) but the port may not be bound yet or the service may be in initializing/retry loop. Check:

```bash
# 1. Is the port actually listening?
ss -tlnp | grep <PORT>

# 2. What does the log say?
pm2 logs <name> --lines 30 --nostream | grep -E "error|warn|ready|starting"

# 3. Health check
curl -s http://localhost:<PORT>/health
```
