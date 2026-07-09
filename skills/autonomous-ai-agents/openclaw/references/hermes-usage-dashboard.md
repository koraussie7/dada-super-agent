# Hermes Usage Dashboard & Agent Command Center

Two dashboards exist at `privseai.com/dashboard/` — the **Agent Command Center** (primary, interactive) and the legacy **Usage Stats** panel (read-only data cards).

## Agent Command Center (`privseai.com/dashboard/`)

The main dashboard at `/var/www/privseai/dashboard/` provides an interactive agent management UI.

### Features
- **Agent Hierarchy Visualization** — Hermes (Commander) → OpenClaw (Action Leader) → OpenClaude (Finisher)
- **Task Execution** — Dropdown to select agent (claw/oc), text input for prompt, "실행" button
- **Live Output** — Result display area with async fetch
- **DADA Production Report** — OpenClaude's 8-item audit embedded as HTML

### Architecture

```
┌────────────┐     ┌─────────────────────┐     ┌──────────────────┐
│ index.html │────▶│ Dashboard API Server │────▶│ claw / oc CLI   │
│ (static)   │     │ port 8765 (Python)   │     │ (one-shot tasks) │
└────────────┘     └─────────────────────┘     └──────────────────┘
       │
       └── Caddy: privseai.com/dashboard/
```

### API Server

A lightweight Python HTTP server at `/var/www/privseai/dashboard/api/server.py` (port 8765):

```python
# POST /api/run  {"agent":"claw"|"oc", "prompt":"..."}
# Returns {"ok":true, "output":"..."} or {"ok":false, "error":"..."}
```

- Runs at `127.0.0.1:8765`
- Proxied by Caddy via `@dash_api path /dashboard/api/* → uri strip_prefix /dashboard → reverse_proxy localhost:8765`
- Timeout: **600s (10 minutes)** per task (was 120s, increased May 2026)
- CORS enabled for all origins
- Single-threaded (`HTTPServer`) — only one request at a time

### Caddy Config

From `/etc/caddy/Caddyfile.part`:

```caddy
@dash_api path /dashboard/api/*
handle @dash_api {
    uri strip_prefix /dashboard
    reverse_proxy localhost:8765 {
        transport http {
            read_timeout 600s
            write_timeout 600s
        }
    }
}
redir /dashboard /dashboard/ 308
handle_path /dashboard/* {
    root * /var/www/privseai/dashboard
    file_server
}
```

**Caddy timeout primer:** The `transport http { read_timeout 600s; write_timeout 600s; }` block tells Caddy to wait up to 600s for the backend to respond. Without this, Caddy's default proxy timeout (30-60s) kills long-running OpenClaude tasks before the Python server returns.

### Managing the API Server

```bash
# Start (background via terminal()):
python3 /var/www/privseai/dashboard/api/server.py

# Kill:
pkill -f "dashboard/api/server.py"

# Verify port is free:
ss -tlnp | grep 8765

# Verify API works:
curl -s -X POST http://127.0.0.1:8765/api/run \
  -H "Content-Type: application/json" \
  -d '{"agent":"oc","prompt":"say hi in korean 2 words"}'
# Expected: {"ok":true,"output":"안녕하세요"}
```

### Pitfalls

- **Port 8765 conflicts** — The old TeamChat API server (`/var/www/privseai/puter-apps/teamchat/api.py`) used port 8765. If the dashboard API won't start, kill the conflicting process:
  ```bash
  kill $(pgrep -f "teamchat/api")
  ```
- **Old PID survives pkill** — The Python server is single-process. `pkill -f "dashboard/api/server.py"` kills it cleanly, but the old TeamChat server on port 8765 may remain. Always verify with `ss -tlnp | grep 8765`.
- **Task timeout 120s → 600s** — Increased from 120s to 600s because OpenClaude analysis tasks (especially DADA codebase audit) regularly exceed 120s. The `subprocess.run(timeout=...)` in `server.py` AND Caddy's `transport http { read_timeout ...; write_timeout ... }` must both be updated.
- **Single-threaded** — The Python `HTTPServer` blocks on each request. A long-running agent task (e.g., OpenClaude auditing the codebase) blocks ALL other dashboard API calls for the duration.
- **First request after cold start slower** — OpenClaw/OpenClaude plugin warmup adds ~5-7s overhead to the first task.
- **Caddy HTTP→HTTPS redirect** — `http://localhost/dashboard/` curls need `-L` flag (follow redirects).

### Common Failure Scenarios

**"Timeout 120s" error in dashboard:**
1. Update `timeout=120` → `timeout=600` in `/var/www/privseai/dashboard/api/server.py`
2. Restart the Python server
3. Add `transport http { read_timeout 600s; write_timeout 600s }` to Caddy's `reverse_proxy` block
4. Reload Caddy: `caddy reload --config /etc/caddy/Caddyfile`

**"not found" API response from dashboard:**
Old TeamChat API server on port 8765 is intercepting the request. Kill it and restart the dashboard API.

**Dashboard returns "connection refused" after restart:**
New Python server hasn't started yet, or port was grabbed by the old TeamChat API on restart.

---

## Usage Stats Dashboard (Legacy)

The older usage dashboard at `/var/www/privseai/puter-apps/progress-dashboard/` displays Hermes agent usage stats (token counts, model breakdowns, platform distribution) alongside server health and OpenClaw gateway status.

**Note:** This is no longer served via Caddy at `/dashboard/`. The Agent Command Center replaces it.
