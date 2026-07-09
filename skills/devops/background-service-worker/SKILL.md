---
name: background-service-worker
description: "Create a persistent background worker daemon — Python script skeleton, port conventions, systemd service, HTTP API, dashboard integration, remote deployment via paramiko, and worker specializations."
version: 1.2.0
metadata:
  hermes:
    tags: [daemon, automation, build, monitoring, systemd, background-worker]
    related_skills: [project-health-audit, web-admin-service, server-maintenance]
---

# Background Service Worker (Daemon)

## Overview

Create a persistent, multi-threaded background worker that handles project automation tasks continuously. Unlike one-shot audit scripts (`project-health-audit`) or static service setups (`web-admin-service`), this daemon runs forever, monitoring and acting.

**Use when:** the user asks for a "worker" that replaces an agent/gateway role (e.g., OpenClaw), or wants continuous build monitoring + service health + task execution in a single daemon.

## Architecture

```
┌─────────────────────────────────────────────────────┐
│  systemd: omni-worker.service                       │
│  ┌──────────────┐  ┌──────────────┐  ┌───────────┐  │
│  │ rust-watch    │  │ fastapi-mon  │  │ heartbeat  │  │
│  │ (thread)      │  │ (thread)     │  │ (thread)   │  │
│  └──────┬───────┘  └──────┬───────┘  └─────┬─────┘  │
│         │                 │                │         │
│  ┌──────▼───────┐  ┌──────▼───────┐  ┌─────▼─────┐  │
│  │ cargo build  │  │ health check  │  │ write     │  │
│  │ --release    │  │ /health       │  │ status    │  │
│  └──────────────┘  └──────────────┘  │ JSON      │  │
│                                       └───────────┘  │
│  ┌──────────────────┐                                │
│  │ HTTP API Server  │  ← POST /task/{type}           │
│  │ (port 9876)      │  ← GET  /status                │
│  └──────────────────┘                                │
└─────────────────────────────────────────────────────┘
```

## Components

### 1. Worker Script Structure

Python-based multi-threaded daemon. Key components:

| Component | Thread | Purpose |
|-----------|--------|---------|
| Build Manager | `rust-watch` | Detect source changes → auto-build |
| Health Monitor | `fastapi-mon` | Periodic service health checks |
| Heartbeat | `heartbeat` | Status JSON → dashboard, P2P check |
| Task API | `api-server` | HTTP API for on-demand task execution |

### 2. Shared State Object

Use a state class with thread-safe fields:

```python
class WorkerState:
    running = True
    rust_binary_exists = False
    rust_build_status = "unknown"
    fastapi_status = "unknown"
    p2p_status = "inactive"
    tasks_completed = 0
    tasks_failed = 0
    current_task = None
    uptime_start = time.time()
```

### 3. Logging

```python
LOG_DIR = Path("/var/log/omni-worker")
LOG_DIR.mkdir(parents=True, exist_ok=True)
logging.basicConfig(
    handlers=[
        logging.FileHandler(LOG_DIR / "worker.log"),
        logging.StreamHandler(),
    ]
)
```

### 4. Systemd Service

```ini
[Unit]
Description=Worker name — description
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/path/to/scripts
Environment="PATH=/root/.cargo/bin:/usr/local/bin:..."
ExecStart=/usr/bin/python3 /path/to/worker.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

### 5. Dashboard Integration

Write a JSON status file that the dashboard fetches:

```python
STATUS_FILE = "/var/www/privseai/puter-apps/progress-dashboard/worker-name.json"
```

Dashboard HTML fetches this with `fetch('worker-name.json?t=' + Date.now())` every 30s and renders a card with:
- Service status badge (green/red)
- Uptime
- Build status (binary exists? last build?)
- Service health (FastAPI, P2P)
- Task counters (completed/failed/current)

### 6. HTTP API (minimal)

Use Python's `http.server` for a lightweight control API:

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/status` | GET | Return current worker status JSON |
| `/health` | GET | Simple health check |
| `/task/{type}` | POST | Execute a specific task by name |

Run in a daemon thread on localhost only (`127.0.0.1`).

### 🔴 subprocess.run Timeout for LLM CLI Calls

When the API endpoint runs CLI tools that make LLM API calls (`oc`, `claw`, `openclaude`, `openclaw`, `codex`), the subprocess timeout must be set generously:

```python
# ❌ WRONG — 120s is too short for complex LLM analysis tasks
result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
# → subprocess.TimeoutExpired after 120s

# ✅ CORRECT — 600s (10 minutes) for complex analysis
result = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
```

**Rule of thumb:** LLM CLI calls can take 2-10 minutes for complex tasks. Set minimum 600s timeout.

**Also update Caddy reverse proxy timeout** if the API is behind Caddy (see `caddy-web-server` skill for reverse proxy timeout configuration). The Caddy timeout must be ≥ the subprocess timeout, otherwise Caddy returns 502 before the subprocess finishes.

## Implementation Steps

### Step 1: Create the Worker Script

```bash
# Place scripts in ~/.hermes/scripts/
touch ~/.hermes/scripts/worker-name.py
chmod +x ~/.hermes/scripts/worker-name.py
```

Structure:
```python
#!/usr/bin/env python3
import json, os, time, threading, logging, signal, subprocess
from pathlib import Path
from http.server import HTTPServer, BaseHTTPRequestHandler

# Config constants at top
# WorkerState class
# Helper functions (run_cmd, ts, duration_str)
# Monitor threads (one function per thread)
# Heartbeat: check all services → write status JSON → log
# HTTP API handler
# Signal handler (SIGINT/SIGTERM → graceful shutdown)
# main(): initial checks → start threads → keep alive
```

### Step 2: Register as systemd Service

```bash
cat > /etc/systemd/system/worker-name.service << 'EOF'
[Unit]
Description=...
After=network.target

[Service]
Type=simple
User=root
Environment="PATH=/root/.cargo/bin:/usr/local/sbin:..."
WorkingDirectory=/root/.hermes/scripts
ExecStart=/usr/bin/python3 /root/.hermes/scripts/worker-name.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable worker-name
systemctl start worker-name
systemctl status worker-name --no-pager
```

### Step 3: Add Dashboard Panel

In the dashboard's `render()` function, add a card:
```html
<div class="grid" style="margin-bottom:16px" id="workerPanel">
  <div class="card full">
    <div class="card-title">🤖 Worker Name</div>
    <div id="workerContent">Loading...</div>
  </div>
</div>
```

Add JavaScript:
```javascript
async function fetchWorkerStatus() {
  const r = await fetch('worker-name.json?t=' + Date.now());
  const w = await r.json();
  renderWorker(w);
}
setInterval(fetchWorkerStatus, 30000);
```

### Step 4: Log Management

```bash
# Watch live
tail -f /var/log/worker-name/worker.log

# Check service
systemctl status worker-name --no-pager

# Restart
systemctl restart worker-name
```

## Task Types to Support

| Task | Description |
|------|-------------|
| `rust-build` | Run `cargo build --release` in the Rust project |
| `rust-check` | Check if Rust binary exists and source health |
| `fastapi-restart` | Restart the FastAPI server |
| `p2p-start` | Start P2P if Rust binary exists |
| `health-check` | Run all health checks and return results |
| `flutter-build` | Build Flutter web and deploy |

Each task function should:
1. Set `state.current_task = task_type`
2. Run the operation
3. Update `tasks_completed` or `tasks_failed`
4. Return a result dict with `status`, `output`, `error`

## Pitfalls

- ⚠️ **PATH issues in systemd** — systemd services run with minimal PATH. Always set `Environment="PATH=..."` in the service file. Common missing PATHs: `/root/.cargo/bin` (cargo), `/opt/flutter/bin` (flutter).
- ⚠️ **Don't use `&` in foreground terminal** — use `terminal(background=true)` for background processes, or better, install as a systemd service.
- ⚠️ **Signal handling** — register `SIGINT` and `SIGTERM` handlers to set `state.running = False` and write final status before exit.
- ⚠️ **Threading safety** — all state mutations happen from one thread at a time due to CPython's GIL, but use a simple shared state object (not queues) for clarity.
- ⚠️ **Don't let no_agent=True cron scripts replace the daemon** — cron jobs are ephemeral. Use systemd for long-running daemons, cron for periodic one-shots.
- ⚠️ **Status file write conflicts** — use atomic write (write to temp, rename) if multiple processes write the same file.

## Simple HTTP Data API Server (lightweight, no threads)

When you need a lightweight Python HTTP API server that serves JSON data behind Caddy (not a multi-threaded worker daemon), use this simplified pattern.

### Architecture

```
Caddy (fx.prices.com)
  ├── handle /api/* { reverse_proxy 127.0.0.1:8899 }   # Python API
  └── handle { file_server }                             # Static SPA/HTML
                         │
                    systemd: mmk-api.service
                         │
                    Python http.server (127.0.0.1:8899)
                         │
                    Fetch → external API (free forex, CBM rates)
                    Cache → /tmp/cache.json (600s TTL)
                    Serve → /api/rates JSON endpoint
```

### When to Use

| Scenario | Use |
|----------|-----|
| Simple JSON data endpoint behind Caddy | ✅ This pattern |
| Multi-threaded daemon with background loops | ❌ Use the full Worker pattern above |
| Complex task execution API | ❌ Use the full Worker pattern |

### Caddy Config for API + Static Files on Same Domain

```caddy
domain.com {
    # API routes FIRST — must come before catch-all
    handle /api/* {
        reverse_proxy 127.0.0.1:8899
    }

    # Static files SECOND
    root * /var/www/domain
    encode gzip zstd
    handle {
        try_files {path} /index.html
        file_server
    }
}
```

**Key points:**
- `handle /api/*` must come BEFORE the catch-all `handle { file_server }` or API requests get served as static files
- Only bind to `127.0.0.1` (not `0.0.0.0`) so the API isn't directly exposed
- Use systemd with `Restart=always` for reliability
- Cache external API responses (e.g., 600s TTL) to avoid rate limits
- The API server can be a simple `http.server` from stdlib — no Flask/FastAPI needed for simple JSON endpoints

### Port Convention for API Servers

When creating multiple API servers on the same machine alongside worker daemons:

| Range | Purpose |
|-------|---------|
| 8899-8890 | Simple HTTP API servers (data endpoints) |
| 9876-9879 | Worker daemons (multi-threaded, task execution) |

## Worker Specializations

The base pattern can be specialized for different monitoring domains. Each variant uses the same systemd + threaded loop + HTTP API + dashboard JSON architecture, but monitors different things.

### OmniWorker (all-purpose)
- **Focus**: Rust build, FastAPI health, P2P status, task execution
- **API port**: 9876
- **Threads**: rust-watch, fastapi-mon, heartbeat, api-server
- **Status file**: `omni-worker.json`
- **Script**: `scripts/omni_worker.py`

### UIWorker (Flutter UI/design)
- **Focus**: Flutter file inventory, design audit (hardcoded colors, deprecated widgets), build status
- **API port**: 9877
- **Threads**: ui-audit (5min cycle), heartbeat, api-server
- **Status file**: `ui-worker.json`
- **Script**: `scripts/ui_worker.py`
- **API endpoints**: `/status`, `/audit` (trigger on-demand audit), `/screens` (list all screens)
- **Dashboard panel shows**: UI health score %, dart file count, screen count, total lines, JS/WASM sizes, theme colors, design warnings

### Memory Backup (cron, not daemon)
- Not a persistent daemon — runs as a `no_agent=True` cron job (`every 30m`)
- Reads `MEMORY.md` / `USER.md`, writes to `memory-backup.json` and updates `data.json`
- See also `hermes-agent` skill for memory management

### Dashboard Integration for Remote Workers

When a worker runs on a **different server** (e.g., LoopMasterWorker on 185.55.240.110), the main dashboard can't directly fetch its status via HTTP (the API is bound to `127.0.0.1`). The solution: a periodic paramiko-based fetch script that reads the worker's status over SSH and writes a local JSON file.

**Architecture:**

```
┌─────────────────┐         SSH          ┌──────────────────┐
│  Main Server    │  ────────────────→   │  110 Server       │
│  (185.55.243.225)│  paramiko           │  (185.55.240.110) │
│                  │                     │                    │
│  fetch-loop-     │  reads via curl     │  loop-master-     │
│  worker.py       │  ←──────────────────│  worker.py         │
│  (via cronjob)   │  127.0.0.1:9879     │  (:9879 API)       │
│       │                               └────────────────────┘
│       ▼
│  loop-master-worker.json
│       ▼
│  index.html ← reads every 30s
└───────────────────┘
```

**Step 1 — Create the fetch script** (`/root/.hermes/scripts/fetch-loop-worker.py`):

The script should use a **multi-tier fallback architecture** to survive extended outages of the target server:

1. **Public URL** (S3/CDN) — fastest, cheapest, no auth needed. Fails fast (404 = target not publishing yet).
2. **SSH subprocess** — reads the worker's local status file directly (not the HTTP API). More reliable than HTTP-API curl through SSH because it skips the API server layer.
3. **Graceful hard fallback** — writes synthetic `{"worker": {"status": "unreachable"}}` JSON so the dashboard always has data to render.

This triage survives extended outages (proven: the script updated the dashboard with `unreachable` for 44+ days and recovered autonomously when the SSH target came back, with zero code changes).

**Two approaches for the SSH tier:**
- **Paramiko** (portable — works without `ssh` binary on the host): `ssh.connect(host, username='root', key_filename='/root/.ssh/id_ed25519')`
- **Subprocess SSH** (simpler, uses system's SSH config): `subprocess.run(['ssh', 'root@host', 'cat', status_path])` — preferred when the host has `ssh` and `~/.ssh/config` is configured

Here's the **paramiko** variant of the whole script:

```python
#!/usr/bin/env python3
"""Fetch remote worker status from 110 server via SSH."""
import json, sys
from pathlib import Path
DASHBOARD_DIR = Path("/var/www/privseai/puter-apps/progress-dashboard")
try:
    import paramiko
    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    ssh.connect('185.55.240.110', username='root',
                key_filename='/root/.ssh/id_ed25519', timeout=10)
    stdin, stdout, stderr = ssh.exec_command(
        'curl -s http://127.0.0.1:9879/status')
    data = stdout.read().decode()
    ssh.close()
    if data and data.strip():
        (DASHBOARD_DIR / "loop-master-worker.json").write_text(data)
        print(f"OK: {len(data)} bytes written")
    else:
        raise Exception("Empty response")
except Exception as e:
    print(f"ERR: {e}")
    if not (DASHBOARD_DIR / "loop-master-worker.json").exists():
        (DASHBOARD_DIR / "loop-master-worker.json").write_text(
            json.dumps({"worker": {"status": "unreachable"}}))
    sys.exit(1)
```

And the **SSH subprocess + S3** variant used in production:

```python
#!/usr/bin/env python3
"""Fetch remote worker status — S3 first, SSH fallback, graceful degradation."""
import json, sys, subprocess, requests
from pathlib import Path

DASHBOARD_DIR = Path("/var/www/privseai/puter-apps/progress-dashboard")
PUBLIC_S3_URL = "https://danang-hermes-data.s3.amazonaws.com/loop-master-worker.json"
SSH_HOST = "root@185.55.240.110"
SSH_STATUS_FILE = "/var/www/loop-master-worker/status.json"

data = None
# Tier 1: S3 (fast, no auth)
try:
    resp = requests.get(PUBLIC_S3_URL, timeout=10)
    resp.raise_for_status()
    data = resp.json()
    print("OK [S3]: fetched status")
except Exception as e:
    print(f"WARN: S3 failed ({e}), trying SSH...", file=sys.stderr)

# Tier 2: SSH fallback (reads status file, not HTTP API)
if data is None:
    try:
        result = subprocess.run(
            ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=5", SSH_HOST,
             "cat", SSH_STATUS_FILE],
            capture_output=True, text=True, timeout=15)
        if result.returncode == 0 and result.stdout.strip():
            data = json.loads(result.stdout.strip())
            print(f"OK [SSH]: loop-master-worker | {data.get('worker',{}).get('status','N/A')} | uptime={data.get('worker',{}).get('uptime','N/A')}")
        else:
            raise Exception(f"SSH exit {result.returncode}: {result.stderr.strip()}")
    except Exception as e2:
        print(f"WARN: SSH failed ({e2})", file=sys.stderr)

# Tier 3: Hard fallback — dashboard always has data
if data is None:
    data = {"worker": {"name": "loop-master-worker", "status": "unreachable"},
            "health": {"score": 0, "issues": ["All fetch methods failed (S3 + SSH)"]},
            "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    print("ERR: All fetch methods failed — wrote unreachable status.", file=sys.stderr)

(DASHBOARD_DIR / "loop-master-worker.json").write_text(json.dumps(data, indent=2))
```

**Pitfall — tiered fetch during extended outages:** The script's exit code communicates outcome:
- `exit 0` → data fetched successfully (from any tier)
- `exit 1` → all tiers failed, dashboard got `unreachable` status
When the cron agent sees exit 1, it should report the failure but expect the script to continue functioning. After an extended outage, the first `exit 0` run is a **recovery event** worth flagging to the user.

**Step 2 — Schedule via Hermes cronjob** (no system cron required). Use the `cronjob` tool with `action='create'`, `deliver='local'` (silent update), `schedule='every 5m'`, and the prompt: `Run the script /root/.hermes/scripts/fetch-loop-worker.py to update the worker dashboard JSON file. Only report if there's an error.`

**Step 3 — Add dashboard card HTML** (insert before `<!-- Agent Board -->`):

```html
<div class="grid" style="margin-bottom:16px" id="workerPanel">
  <div class="card full">
    <div class="card-title">🔁 Worker Name <span class="card-sub">서버 · systemd</span></div>
    <div id="workerContent">
      <div class="stat-row"><span>Status</span><span class="badge bg-gray">Loading...</span></div>
    </div>
  </div>
</div>
```

**Step 4 — Add JS functions** in the dashboard `<script>`:

```javascript
async function fetchRemoteWorker() {
    try {
        const r = await fetch('worker-name.json?t=' + Date.now());
        if (!r.ok) return;
        const w = await r.json();
        renderRemoteWorker(w);
    } catch(e) {}
}
function renderRemoteWorker(w) {
    const ww = w.worker || {};
    const health = w.health || {};
    const tasks = w.tasks || {};
    const score = health.score || 0;
    const badge = score >= 80 ? 'bg-green' : score >= 50 ? 'bg-yellow' : 'bg-red';
    document.getElementById('workerContent').innerHTML = `
        <div class="stat-row"><span>Status</span><span class="badge bg-green">${ww.status}</span></div>
        <div class="stat-row"><span>Uptime</span><span>${ww.uptime}</span></div>
        <div class="stat-row"><span>Health</span><span class="badge ${badge}">${score}%</span></div>
        <div class="stat-row"><span>Tasks</span><span>${tasks.completed}✅/${tasks.failed}❌</span></div>
        <button class="btn btn-primary" onclick="fetchRemoteWorker()">🔄 Refresh</button>`;
}
```

**Step 5 — Wire it up** in `init()` and the `setInterval(..., 30000)` block: add `fetchRemoteWorker();` after the existing fetch calls.

### LoopMasterWorker (loops/tiktok file operations) 🔁
- **Focus**: TikTok/K-pop video download management, loops file monitoring, import/cleanup, metadata generation
- **Deployment**: Can run on a **remote server** (deployed via paramiko SFTP — see Remote Deployment section below)
- **API port**: 9879
- **API endpoints**: `/status`, `/health`, `/scan`, `/task/download`, `/task/download-tiktok`, `/task/metadata`, `/task/import`, `/task/cleanup`, `/task/scan`
- **Threads**: file-mon (10min cycle), dl-check (5min cycle — auto-downloads when <50 files), cleanup (1h cycle), heartbeat, api-server
- **Status file**: `/var/www/loop-master-worker/status.json`
- **Script**: `/root/loop-master-worker.py`
- **Dashboard HTML**: `/var/www/loop-master-worker/index.html` (auto-refresh via `/status` fetch)
- **Cross-server dashboard**: see `references/remote-worker-dashboard-integration.md`
- **Health analysis baselines**: see `references/loop-worker-health-analysis.md` (observed metrics, known anomalies, alert thresholds, delta-tracking history)
- **Pitfalls (worker-specific)**: see the Pitfalls section in `references/loop-master-worker-specialization.md` (journald trap, download stall trap, misleading default status)
- **Laravel/loops project monitored**: `/root/loops/` (Kowinsblue 3PL app), `/root/loops/tiktok/`, `/root/loops/storage/app/public/tiktok/`
- **Known scripts managed**: `download_kpop.py`, `download_kpop_tiktok.py`, `gen_metadata.py`, `import_videos.php`
- **Auto-download trigger**: when storage dir has <50 `.mp4` files, automatically runs `download_kpop_tiktok.py` then `gen_metadata.py`

### SecWorker (security + code review) 🔒
- **Focus**: Server security scanning (open ports, file permissions, failed logins), automated Flutter/Dart code review (hardcoded secrets, deprecated widgets, empty catches, debug prints), and auto-fix (remove print(), add .env to .gitignore)
- **API port**: 9878
- **API endpoints**: `/status`, `/health`, `/scan`, `/review`, `/task/scan`, `/task/review`, `/task/fix`
- **Threads**: sec-scan (10min cycle), code-review (15min cycle), heartbeat, api-server
- **Status file**: `sec-worker.json`
- **Script**: `scripts/sec_worker.py`
- **Reference**: `references/sec-worker-specialization.md` — full details (scoring, known ports, pitfalls)
- **Dashboard panel shows**: server security score %, open ports count, file perm issues, failed logins/24h, code review score %, files scanned, critical/warning counts, auto-fixes applied, design warnings box

## PM2 + Python Entry Point Pitfall

When running a Python script via PM2 that defines functions but has no call at module level, the script loads, defines everything, and **exits immediately** — PM2 sees `status: errored` with 0 uptime and empty logs.

**❌ Wrong — script only defines a function:**
```python
# telegram_bot.py
async def run_bot():
    app = Application.builder().token(BOT_TOKEN).build()
    await app.run_polling()

# No module-level entry point → PM2 starts and exits in <1s
```

**✅ Correct — add `if __name__ == "__main__"`:**
```python
async def run_bot():
    # ...

if __name__ == "__main__":
    asyncio.run(run_bot())
```

**Diagnosis checklist when a PM2 process starts then immediately errors:**
1. `pm2 show <name>` — check `status: errored`, `uptime: 0`, `restarts: 0` (or many if PM2 retried)
2. `cat <error-log>` — often empty because process exited cleanly (no Python exception)
3. `cat <out-log>` — also empty if no print() ran
4. Run the script directly in terminal: `timeout 5 python /path/to/script.py` — if it exits with code 0 within seconds, the entry point is missing
5. Verify import chain: `python -c "from app.module import main; print('OK')"` from the project dir

### `server.py` File Shadows `server/` Package Directory

When a project has BOTH `server.py` (a top-level file) AND `server/` (a directory with submodules), `from server.app.module import X` fails with:

```
ModuleNotFoundError: No module named 'server.app'; 'server' is not a package
```

**Root cause:** Python's import system finds `server.py` (a regular module) before the `server/` directory (a package), so `server.app` doesn't exist.

**Fix — use absolute path or restructure:**
- **Option A**: Remove/rename the conflicting `server.py` file (e.g. → `server_main.py`)
- **Option B**: Run the script directly by path (PM2: `script: "server/app/module.py"` instead of importing via module path)
- **Option C**: Add the subdirectory directly to `sys.path` and import without the top-level namespace:
  ```python
  sys.path.insert(0, os.path.join(PROJECT_DIR, 'server'))
  from app.telegram_bot import run_bot  # not server.app.telegram_bot
  ```

**Verify:** `python -c "import importlib.util; s=importlib.util.find_spec('server'); print(s.origin)"` — if it points to a `.py` file instead of a directory, you have a shadowing problem.

## Pitfalls (specific to this session)

- ⚠️ **`mkdir -p /var/log/<name>/` before systemd start** — If the log directory doesn't exist, systemd fails with exit code 209/STDOUT: `Failed to set up standard output: No such file or directory`. Always create the log dir first: `mkdir -p /var/log/<worker-name>/`, then `systemctl start`. Add `mkdir -p /var/log/<name>` to the service's `ExecStartPre` or create it in the Python script's startup.
- ⚠️ **Ubuntu `systemctl enable` message for snap services** — On Ubuntu 24.04+, `systemctl enable` may say `Synchronizing state of <name>.service with SysV service script with /lib/systemd/systemd-sysv-install, then executing update-rc.d <name> defaults`. This is normal — the service was enabled correctly.
- ⚠️ **Custom PATH for systemd** — If the worker runs `cargo`, `flutter`, or other non-standard commands, add them to the service's `Environment`:
  ```
  Environment="PATH=/root/.cargo/bin:/opt/flutter/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
  ```

## Example: UIWorker Dashboard Panel

Add to `index.html`:

```html
<div class="grid" style="margin-bottom:16px" id="uiWorkerPanel">
  <div class="card full">
    <div class="card-title">🎨 UIWorker · 디자인 워커</div>
    <div id="uiWorkerContent">Loading...</div>
  </div>
</div>
```

JavaScript:

```javascript
async function fetchUIWorker() {
  const r = await fetch('ui-worker.json?t=' + Date.now());
  if (!r.ok) return;
  const w = await r.json();
  const score = w.design_audit?.health_score || 0;
  document.getElementById('uiWorkerContent').innerHTML = `
    Score: ${score}%
    Files: ${w.flutter?.dart_files}
    Screens: ${w.flutter?.screens}
    Issues: ${(w.design_audit?.issues || []).length}
  `;
}
setInterval(fetchUIWorker, 30000);
```

## Remote Deployment (via Paramiko)

When you need to deploy a worker to a **remote server** but the local environment has no `ssh`/`scp` client, use Python's `paramiko` library for SSH and SFTP.

### Prerequisites Setup

```bash
# Python 3.10+ required
python3 -m ensurepip --upgrade           # Install pip if missing
python3 -m pip install paramiko           # Install paramiko (uses cryptography, bcrypt)
```

### SSH Connection

```python
import paramiko

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
ssh.connect('REMOTE_IP', username='root', key_filename='/root/.ssh/id_ed25519', timeout=10)

# Execute commands
stdin, stdout, stderr = ssh.exec_command('hostname && uptime')
print(stdout.read().decode())
```

### File Transfer (SFTP)

```python
sftp = ssh.open_sftp()

# Upload a file
with sftp.open('/root/loop-master-worker.py', 'w') as f:
    f.write(script_content)

# Or upload binary
with sftp.open('/root/script.py', 'w') as f:
    f.write(python_script_string)

sftp.close()
```

### Systemd Service Setup on Remote

```python
# Write systemd service file
service_content = f"""\
[Unit]
Description=MyWorker — Description
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/root
ExecStart=/usr/bin/python3 /root/my-worker.py
Restart=always
RestartSec=10
StandardOutput=append:/var/log/my-worker/service.log
StandardError=append:/var/log/my-worker/service.log

[Install]
WantedBy=multi-user.target
"""

sftp = ssh.open_sftp()
with sftp.open('/etc/systemd/system/my-worker.service', 'w') as f:
    f.write(service_content)
sftp.close()

# Enable and start
ssh.exec_command('systemctl daemon-reload')
ssh.exec_command('systemctl enable my-worker')
ssh.exec_command('systemctl start my-worker')

# Verify
stdin, stdout, stderr = ssh.exec_command('systemctl status my-worker --no-pager | head -20')
print(stdout.read().decode())
```

### Create Log and Status Directories

Always create these before starting the service:

```python
ssh.exec_command('mkdir -p /var/log/my-worker /var/www/my-worker')
```

### Test the API (via curl over SSH)

```python
stdin, stdout, stderr = ssh.exec_command('curl -s http://127.0.0.1:9879/health')
print(stdout.read().decode())
```

### Full Deployment Script Template

```python
import paramiko, time

SCRIPT_CONTENT = """#!/usr/bin/env python3
... (your worker script here)
"""

SYSTEMD_CONTENT = """[Unit]
...
"""

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
ssh.connect('IP', username='root', key_filename='/root/.ssh/id_ed25519', timeout=10)

# 1. Transfer script
sftp = ssh.open_sftp()
with sftp.open('/root/my-worker.py', 'w') as f:
    f.write(SCRIPT_CONTENT)
sftp.close()
ssh.exec_command('chmod +x /root/my-worker.py')

# 2. Create directories
ssh.exec_command('mkdir -p /var/log/my-worker /var/www/my-worker')

# 3. Create systemd service
sftp = ssh.open_sftp()
with sftp.open('/etc/systemd/system/my-worker.service', 'w') as f:
    f.write(SYSTEMD_CONTENT)
sftp.close()

# 4. Enable and start
ssh.exec_command('systemctl daemon-reload')
ssh.exec_command('systemctl enable my-worker')
ssh.exec_command('systemctl start my-worker')

# 5. Verify
time.sleep(2)
stdin, stdout, stderr = ssh.exec_command('systemctl status my-worker --no-pager | head -20')
print(stdout.read().decode())

# 6. Test API
stdin, stdout, stderr = ssh.exec_command('curl -s http://127.0.0.1:9879/health')
print(stdout.read().decode())

ssh.close()
```

### Pitfalls

- ⚠️ **No `ssh` binary in container** — don't try `apt-get install openssh-client` in a locked-down container; use Python's `socket` + paramiko instead.
- ⚠️ **pip not installed** — Run `python3 -m ensurepip --upgrade` to bootstrap pip into the venv.
- ⚠️ **`subprocess.run(['ssh', ...])` won't work** if `/usr/bin/ssh` doesn't exist. Use paramiko for both SSH and SFTP.
- ⚠️ **`/dev/tcp` false negatives in minimal containers** — Bash's `/dev/tcp` may work for basic port checks, but doesn't reliably detect open ports in stripped-down environments. Use Python's `socket.connect_ex()` instead.
- ⚠️ **Known hosts verification** — Use `set_missing_host_key_policy(paramiko.AutoAddPolicy())` to auto-accept first connection. For production, use `paramiko.RejectPolicy()` and pre-seed known_hosts.
- ⚠️ **Script has no shebang** — Always `chmod +x` after SFTP upload and ensure the systemd service uses `/usr/bin/python3` explicitly in `ExecStart`.

## Port Convention

When creating workers on the same server or across managed servers, use incrementing ports:

| Port | Worker | Domain |
|------|--------|--------|
| 9876 | OmniWorker | Rust/P2P/FastAPI management |
| 9877 | UIWorker | Flutter UI design audit |
| 9878 | SecWorker | Security scanning + code review |
| 9879 | LoopMasterWorker | File operations / media processing |

For a new server, start from 9876 and increment.

## Worker Script Skeleton

Every worker follows this structure:

```python
#!/usr/bin/env python3
# ── Config ──
WORKER_NAME = "my-worker"
WORKER_VERSION = "0.1.0"
HEARTBEAT_INTERVAL = 60
LOOP_INTERVAL = 300
STATUS_FILE = "/var/www/dashboard/worker-name.json"
LOG_DIR = Path("/var/log/worker-name")
API_PORT = 9879

# ── State ──
class WorkerState:
    def __init__(self):
        self.running = True
        self.uptime_start = time.time()
        self.current_task = None
        self.tasks_completed = 0
        self.tasks_failed = 0

state = WorkerState()

# ── HTTP API (stdlib, no Flask needed) ──
# GET /health → {"status":"ok","worker":"name"}
# GET /status → full worker status JSON
# POST /task/... → trigger a task

# ── Main ──
if __name__ == "__main__":
    signal.signal(signal.SIGINT, handle_signal)
    signal.signal(signal.SIGTERM, handle_signal)
    threads = [threading.Thread(target=..., daemon=True) for ...]
    for t in threads: t.start()
    while state.running: time.sleep(1)
```

See `templates/worker-skeleton.py` for the complete starter template.

## Related

- `project-health-audit` — One-shot project health checks (complementary; use before setting up a worker)
- `web-admin-service` — Setting up static web-accessible admin tools
- `server-maintenance` — Server-level housekeeping
- `web-server` — Caddy/FastAPI management
- `flutter-deployment` — Flutter web build and deploy (UIWorker monitors build status)
- `references/code-analysis-cron-to-api.md` — Running `flutter analyze` and code-inspection checks via cron jobs, with structured reports posted to a local HTTP API (TeamChat or similar) instead of dashboard JSON files.
