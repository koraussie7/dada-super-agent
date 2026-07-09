# Claude-Mem — Hermes Integration Reference

## Overview

claude-mem (thedotmack/claude-mem, v13.4.0+) is installed as a standalone worker service for Hermes. Unlike Claude Code's native hook system, Hermes requires explicit MCP or API calls to interact with claude-mem.

## Architecture

```
Hermes Agent ──MCP/API──→ claude-mem worker (port 37700)
                              ├── SQLite DB (FTS5)
                              ├── Chroma vector DB
                              └── Web UI (port 37700)
```

## API Endpoints

All endpoints at `http://localhost:37700/api/`:

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/health` | GET | Worker status, version, MCP ready |
| `/observations` | GET | List observations (params: limit, offset) |
| `/observations` | POST | Add observation manually |
| `/sessions` | GET | List sessions |
| `/search` | GET | Full-text search |
| `/timeline` | GET | Chronological context |

## MCP Tools

The bundled MCP server (`scripts/mcp-server.cjs`) exposes 4 tools:

1. **`search`** — Query memory index. Filters by type, date, project. Returns compact index with IDs (~50-100 tokens/result).
2. **`timeline`** — Get chronological context around a specific observation or query.
3. **`get_observations`** — Fetch full observation details by IDs. Always batch multiple IDs for efficiency.
4. **`add_observation`** — Manually add a memory entry (for Hermes hook emulation).

### 3-Layer Workflow (Token-Efficient)

```
Step 1: search(query="...")        → Compact index w/ IDs  (~50t/result)
Step 2: timeline(id=123)          → Chronological context
Step 3: get_observations(ids=[...]) → Full details          (~500t/result)
```

## Hook Emulation for Hermes

Claude Code uses 5 lifecycle hooks to auto-capture memory. Hermes doesn't have these hooks. To emulate:

### Option A: Manual Observation Injection

After significant task completion, call the API directly:

```bash
curl -X POST http://localhost:37700/api/observations \
  -H 'Content-Type: application/json' \
  -d '{"content": "Fixed PostgreSQL connection pool leak in auth service. Root cause: unclosed connections in health check route.", "type": "bugfix", "project": "auth-service"}'
```

### Option B: Session End Summary Hook

Add a final step to complex tasks that POSTs a summary observation:

```python
import requests, json
obs = {
    "content": "Session summary: ...",
    "type": "session",
    "project": "current-project"
}
requests.post("http://localhost:37700/api/observations", json=obs)
```

### Option C: MCP add_observation via Hermes

Register the claude-mem MCP server in Hermes config.yaml, then call the `add_observation` tool directly during sessions.

## Hermes MCP Config

Add to `~/.hermes/config.yaml`:

```yaml
mcp_servers:
  claude-mem:
    type: stdio
    command: node
    args:
      - /root/.claude/plugins/cache/thedotmack/claude-mem/<version>/scripts/mcp-server.cjs
```

Replace `<version>` with the actual version directory (use `ls -dt ~/.claude/plugins/cache/thedotmack/claude-mem/*/ | head -1`).

## Worker Management

```bash
# Systemd
systemctl status claude-mem.service
systemctl restart claude-mem.service
journalctl -u claude-mem.service -n 50

# Direct
cd $(ls -dt ~/.claude/plugins/cache/thedotmack/claude-mem/*/ | head -1)
bun run scripts/worker-service.cjs
```

## File Locations

| Path | Purpose |
|------|---------|
| `~/.claude/plugins/cache/thedotmack/claude-mem/<version>/` | Plugin root |
| `.../scripts/worker-service.cjs` | Worker service (Bun) |
| `.../scripts/mcp-server.cjs` | MCP server (Node.js) |
| `.../scripts/bun-runner.js` | Hook context generator |
| `.../hooks/hooks.json` | Claude Code hook definitions |
| `.../skills/` | Claude Code skills (mem-search etc.) |
| `/etc/systemd/system/claude-mem.service` | Systemd service |
