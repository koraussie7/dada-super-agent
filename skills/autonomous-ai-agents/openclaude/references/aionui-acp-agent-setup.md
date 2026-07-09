# AionUi ACP Agent Setup Reference

## Architecture

AionUi (port 25809, reverse-proxied via Caddy at `privseai.com/aionui/`) discovers and manages coding agents via **ACP (Agent Client Protocol)**.

```
AionUi Web UI (React SPA)
  ↕ HTTP/WS API (port 25809)
AionCore (Rust backend, SQLite DB at ~/.aionui-web/aionui-backend.db)
  ↕ Spawns subprocess (stdio ACP protocol)
Agent CLI (hermes, opencode, openclaw)
```

## Agent Discovery

Agents are registered in the `agent_metadata` table of `aionui-backend.db`. Built-in agents are auto-discovered at startup by scanning the user's PATH for known binary names.

| Column | Purpose | Example |
|--------|---------|---------|
| `id` | UUID | `55f3ed1c` |
| `name` | Display name | `Hermes` |
| `backend` | Protocol backend | `hermes` |
| `command` | Binary to spawn | `hermes` |
| `args` | CLI arguments (JSON array) | `["acp"]` |
| `icon` | Icon URL path | `/api/assets/logos/brand/hermes.svg` |
| `agent_type` | Always `acp` for ACP agents | `acp` |
| `agent_source` | `builtin` or `custom` | `builtin` |
| `enabled` | 0/1 | `1` |

## Available Agent Icons (AionCore v2.1.1)

| Agent | Icon URL | Status |
|-------|----------|--------|
| Hermes | `/api/assets/logos/brand/hermes.svg` | ✅ 200 |
| OpenCode | `/api/assets/logos/tools/coding/opencode-light.svg` | ✅ 200 |
| OpenClaw | `/api/assets/logos/tools/openclaw.svg` | ✅ 200 |
| Gemini CLI | `/api/assets/logos/ai-major/gemini.svg` | ✅ 200 |
| Aion CLI | `/api/assets/logos/brand/aion.svg` | ✅ 200 |

Update icon path in DB: `UPDATE agent_metadata SET icon='<path>' WHERE name='<name>';`

## Verifying Agents via API

```bash
# Login
TOKEN=$(curl -s http://127.0.0.1:25809/login -X POST \
  -H "Content-Type: application/json" \
  -d '{"username":"USER","password":"PASS"}' | python3 -c "import json,sys; print(json.load(sys.stdin)['token'])")

# List available agents
curl -s http://127.0.0.1:25809/api/agents -H "Authorization: Bearer $TOKEN" \
  | python3 -c "import json,sys; [print(f'{\"✅\" if a.get(\"available\") else \"❌\"} {a[\"name\"]}') for a in json.load(sys.stdin).get('data',[])]"

# Create conversation with ACP agent
RESULT=$(curl -s http://127.0.0.1:25809/api/conversations -X POST \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"type":"acp","agent_id":"<AGENT_UUID>","title":"test","extra":{"agent_id":"<AGENT_UUID>"}}')
CONV_ID=$(echo "$RESULT" | python3 -c "import json,sys; d=json.load(sys.stdin); print(d.get('data',{}).get('id',''))")

# Send message
curl -s "http://127.0.0.1:25809/api/conversations/$CONV_ID/messages" -X POST \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"role":"user","content":"Hello!"}'

# Read response
curl -s "http://127.0.0.1:25809/api/conversations/$CONV_ID/messages" \
  -H "Authorization: Bearer $TOKEN" | python3 -c "
import json,sys
msgs = json.load(sys.stdin).get('data',{}).get('items',[])
for m in msgs:
    role = '🤖 AI' if m.get('position')=='left' else '👤 User'
    print(f\"{role}: {m.get('content',{}).get('content','')[:100]}\")
"
```

## Agent Configuration for AionUi

### Hermes
- Command: `hermes acp` ✅ Built-in support
- Uses Hermes config.yaml for provider setup
- No extra env vars needed — Hermes loads its own config

### OpenCode
- Command: `opencode acp` ✅ Built-in support
- Needs `OPENCODE_API_KEY` env var
- Provider config from OpenCode's own auth.json

### OpenClaw
- Agent type: `openclaw-gateway` (not `acp`)
- Runs as a persistent gateway on port 18789
- Health: `curl http://127.0.0.1:18789/health` → `{"ok":true,"status":"live"}`
- Does NOT need an active subprocess — gateway is always running

### OpenClaude
- No ACP support in OpenClaude CLI (fork of Claude Code)
- Alternative: use the Telegram bridge (`@dadaopenclaude_bot`) instead

## Password Reset

```bash
# Resets admin password, prints new one
/opt/aionui-web/aionui-web resetpass --data-dir /root/.aionui-web
```

Then sync the hash to other users if they share credentials:
```bash
ADMIN_HASH=$(sqlite3 /root/.aionui-web/aionui-backend.db \
  "SELECT password_hash FROM users WHERE username='admin';")
sqlite3 /root/.aionui-web/aionui-backend.db \
  "UPDATE users SET password_hash='$ADMIN_HASH', updated_at=$(date +%s%3N) WHERE username='dadaai';"
```
