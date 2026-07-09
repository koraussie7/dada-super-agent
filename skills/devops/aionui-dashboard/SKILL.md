---
name: aionui-dashboard
title: AionUi Dashboard Management
description: Configure AI agents (ACP) in the AionUi web dashboard — register, verify, reset passwords, and test agent communication.
domain: devops
keywords: [aionui, acp, agent-setup, web-dashboard, agent-communication-protocol]
---

# AionUi Dashboard Management

Configure and maintain the AionUi web dashboard at `privseai.com/aionui`. AionUi hosts ACP (Agent Client Protocol) agents for browser-based AI interactions.

## Quick Reference

### Password Reset
```bash
aionui-web resetpass --data-dir /root/.aionui-web
```
Outputs `username: admin` and `new password: <random>`.

### Sync Password to Another User
Admin and `dadaai` share the same bcrypt hash. After reset, sync:
```bash
ADMIN_HASH=$(sqlite3 /root/.aionui-web/aionui-backend.db "SELECT password_hash FROM users WHERE username='admin';")
sqlite3 /root/.aionui-web/aionui-backend.db "UPDATE users SET password_hash='$ADMIN_HASH', updated_at=$(date +%s%3N) WHERE username='dadaai';"
```

### Check Agent Availability
```bash
curl -s http://127.0.0.1:25809/api/agents | python3 -c "
import json,sys
for a in json.load(sys.stdin).get('data', []):
    s = chr(9989) if a.get('available') else chr(10060)
    print(f\"{s} {a['name']:20s} type={a.get('agent_type','?'):18s} enabled={a.get('enabled')}\")
"
```
5 agents are typically available: Aion CLI, Gemini CLI, Hermes, OpenCode, OpenClaw.

### Test Agent via API
```bash
TOKEN=$(curl -s http://127.0.0.1:25809/login -X POST \
  -H "Content-Type: application/json" \
  -d '{"username":"dadaai","password":"<password>"}' | \
  python3 -c "import json,sys; print(json.load(sys.stdin)['token'])")

# Create conversation (type depends on agent_type)
RESULT=$(curl -s http://127.0.0.1:25809/api/conversations -X POST \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"type":"acp","agent_id":"<agent-id>","title":"Test","extra":{"agent_id":"<agent-id>"}}')
CONV_ID=$(echo "$RESULT" | python3 -c "import json,sys; print(json.load(sys.stdin).get('data',{}).get('id',''))")

# Send message
curl -s "http://127.0.0.1:25809/api/conversations/$CONV_ID/messages" -X POST \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"role":"user","content":"Hello!"}' && echo

# Read response (after a few seconds)
sleep 5
curl -s "http://127.0.0.1:25809/api/conversations/$CONV_ID/messages" \
  -H "Authorization: Bearer $TOKEN"
```

### Restart AionUi
```bash
pm2 restart aionui-web
```

## Agent Types in AionUi

| type | Protocol | Examples |
|:-----|:---------|:---------|
| `acp` | stdio subprocess (spawn + ACP) | Hermes (`hermes acp`), OpenCode (`opencode acp`) |
| `openclaw-gateway` | Gateway WebSocket | OpenClaw (runs on :18789) |
| `aionrs` | Built-in (Rust backend) | Aion CLI (always available) |
| `gemini` | stdio subprocess | Gemini CLI (`gemini --experimental-acp`) |

## Agent Metadata (SQLite)

DB: `/root/.aionui-web/aionui-backend.db`
Table: `agent_metadata`

```sql
SELECT id, name, command, args, agent_type, enabled, icon
FROM agent_metadata WHERE agent_source='builtin' ORDER BY name;
```

Key columns:
- `command` — binary to spawn (must be on same PATH as aioncore process)
- `args` — JSON array (e.g. `["acp"]` for Hermes)
- `agent_type` — determines spawn/connection protocol
- `icon` — SVG path relative to aioncore (e.g. `/api/assets/logos/brand/hermes.svg`)

## OpenClaude Bridge Permission Fix

OpenClaude 0.13.x blocks `--dangerously-skip-permissions` when run as root.

**Incomplete fix**: Remove `--allow-dangerously-skip-permissions` (fails — provider/auth errors persist).

**Correct fix**: Run OpenClaude as a dedicated non-root user with explicit env vars.

1. Create user: `useradd -m -s /bin/bash openclaude`
2. Copy config: `cp /root/.openclaude.json /home/openclaude/ && chown openclaude:openclaude /home/openclaude/.openclaude.json`
3. Execute via `runuser` with env:
   ```
   CLAUDE_CODE_USE_OPENAI=1
   OPENAI_API_KEY="sk-..."
   OPENAI_BASE_URL="https://opencode.ai/zen/go/v1"
   ```
4. Update bridge at `/root/openclaude-bridge/bridge.py` to use `runuser -u openclaude` instead of direct execution
5. Set `cwd` to `/home/openclaude` and symlink project dirs as needed: `ln -sf /root/project /home/openclaude/project`

**Key env vars** (without these, OpenClaude fails with "OPENAI_API_KEY is required"):
- `CLAUDE_CODE_USE_OPENAI=1` — enables OpenAI-compatible provider mode (required for custom providers)
- `OPENAI_API_KEY` — the provider API key (from `.openclaude.json` models.providers.opencode.apiKey)
- `OPENAI_BASE_URL` — the provider endpoint (from `.openclaude.json` models.providers.opencode.baseUrl)

## Pitfalls

- **Broken agent icons in UI**: SVG path in DB may not exist in aioncore. Verify with `curl -o /dev/null -w "%{http_code}" http://127.0.0.1:25809<icon_path>`
- **Agent shows unavailable**: Binary not on PATH visible to aioncore. Use `which <command>` then `pm2 restart aionui-web`
- **OpenClaude has no ACP support**: Use via Telegram bridge (`@dadaopenclaude_bot`) — cannot add as native AionUi agent
- **Don't save passwords to memory**: Password resets produce temporary credentials; tell user to save them
- **Conversation type must match agent_type**: `acp` agents need `type=acp` in conversation creation. Wrong type = bad request
- **API field `extra` required**: ACP conversation creation must include `extra: {"agent_id": "<id>"}`
