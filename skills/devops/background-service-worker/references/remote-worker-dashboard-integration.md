# Remote Worker Dashboard Integration

## Problem

A worker runs on a remote server with its HTTP API bound to `127.0.0.1`. The main server's dashboard cannot directly fetch its status. SSH is the only path to the worker's API.

## Solution Pipeline

```
Remote Worker (185.55.240.110)
    │
    ▼ (writes status.json periodically)
/var/www/loop-master-worker/status.json
    │
    ▼ (SSH via subprocess or S3)
fetch-loop-worker.py on main server
    │
    ▼ (writes JSON)
loop-master-worker.json
    │
    ▼ (read by browser every 30s)
Dashboard index.html card
```

## Components

### 1. Fetch Script (`/root/.hermes/scripts/fetch-loop-worker.py`)

Uses a **two-tier fallback strategy**:

| Tier | Method | Target | When |
|------|--------|--------|------|
| 1 | `requests.get()` (HTTPS) | Public S3 JSON URL | Primary — fastest, no SSH needed |
| 2 | `subprocess.run(["ssh", ...])` | Reads `status.json` file directly on remote | When S3 is unavailable (e.g. 404) |
| 3 | `generate_fallback_status()` | Synthetic "unreachable" JSON | When both S3 and SSH fail |

**Key details:**
- Reads the status **file** on the remote server via `cat` — does NOT call the HTTP API over SSH
- Uses `subprocess.run(["ssh", "-o", "BatchMode=yes", "root@IP", "cat", "/path/status.json"])`, not paramiko
- The SSH key is picked up automatically from `~/.ssh/` by the system SSH client (not hardcoded in the script)
- Falls back to writing `{"worker": {"status": "unreachable"}}` if all methods fail
- Prints source + summary to stdout for cron logging, errors to stderr

### 2. Cron Scheduling

Use the Hermes `cronjob` tool (not system crontab):

```
action='create'
name='Fetch Remote Worker Dashboard Data'
prompt='Run the script /root/.hermes/scripts/fetch-loop-worker.py ... Only report errors'
schedule='every 5m'
deliver='local'
```

`deliver='local'` means the cron job runs silently — no message is sent to the user. Only errors produce output.

### 3. Dashboard Card HTML

Card structure (inserted before `<!-- Agent Board -->`):

```html
<div class="grid" style="margin-bottom:16px" id="loopWorkerPanel">
  <div class="card full">
    <div class="card-title">🔁 Worker Name · Role <span class="card-sub">서버명 · systemd</span></div>
    <div id="loopWorkerContent">
      Loading...
    </div>
  </div>
</div>
```

### 4. JS Integration Pattern

Two functions per remote worker:

```javascript
// Fetch — reads the JSON file (or empty response)
async function fetchLoopWorker() {
    try {
        const r = await fetch('loop-master-worker.json?t=' + Date.now());
        if (!r.ok) return;
        renderLoopWorker(await r.json());
    } catch(e) {}
}

// Render — builds the card HTML from JSON data
function renderLoopWorker(w) {
    const ww = w.worker || {};
    // ... destructure fields, compute badges, build innerHTML ...
}
```

**Wiring** — call in both `init()` and the 30s refresh interval:

```javascript
function init() {
    // ... existing code ...
    fetchLoopWorker();  // initial fetch
    setInterval(() => {
        // ... existing refresh code ...
        fetchLoopWorker();  // periodic refresh
    }, 30000);
}
```

### 5. Card Order

Cards appear in the dashboard in this order:

1. Server status cards (privseai, p2p)
2. Git + Flutter cards
3. Hermes usage + memory cards
4. Model usage + OpenClaw cards
5. **OmniWorker** card
6. **UIWorker** card
7. **SecWorker** card
8. **LoopMasterWorker** card ← remote worker goes last
9. Agent task board
10. Actions + Next Up

## `.prev` File Pattern for Change Tracking

The dashboard directory keeps a `loop-master-worker.json.prev` snapshot of the previous run. This enables faster-than-session_search prior-state recovery:

```bash
# Before analysis — diff current vs previous
diff /var/www/privseai/puter-apps/progress-dashboard/loop-master-worker.json.prev \
     /var/www/privseai/puter-apps/progress-dashboard/loop-master-worker.json

# After analysis — preserve new state for next run
cp /var/www/privseai/puter-apps/progress-dashboard/loop-master-worker.json \
   /var/www/privseai/puter-apps/progress-dashboard/loop-master-worker.json.prev
```

The `.prev` file is created by the cron agent's analysis step (not by the fetch script itself). Without regular preservation, the file goes stale and subsequent runs lose the ability to diff.

## Pitfalls

- **Port binding** — Worker APIs are always bound to `127.0.0.1` (not `0.0.0.0`). External HTTP fetch from the main server will time out. Always use SSH + localhost curl.
- **JSON freshness** — The fetch script runs every 5 min. The browser reads the file every 30s. There's up to 5 min of staleness.
- **SSH key path** — The fetch script assumes `/root/.ssh/id_ed25519`. If the key is elsewhere or password-based, the script fails silently (falls back to "unreachable").
- **cronjob `deliver='local'`** — This is critical for silent operation. Without it, every fetch run sends a Telegram message to the user.
