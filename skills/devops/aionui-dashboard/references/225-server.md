# AionUi Agent Reference — DADA-AI 225 Server

## Agent IDs and Configurations

| Name | DB ID | Agent Type | Command | Args | Icon Path |
|:-----|:------|:-----------|:--------|:-----|:----------|
| Aion CLI | `632f31d2` | `aionrs` | internal | — | `/api/assets/logos/brand/aion.svg` |
| Gemini CLI | `cc126dd5` | `acp` | `gemini` | `["--experimental-acp"]` | `/api/assets/logos/ai-major/gemini.svg` |
| **Hermes** | `55f3ed1c` | `acp` | `hermes` | `["acp"]` | `/api/assets/logos/brand/hermes.svg` |
| **OpenCode** | `53861a53` | `acp` | `opencode` | `["acp"]` | `/api/assets/logos/tools/coding/opencode-light.svg` |
| **OpenClaw** | `f9f61666` | `openclaw-gateway` | `openclaw` | `[]` | `/api/assets/logos/tools/openclaw.svg` |
| OpenClaude | — | (no ACP) | — | — | — |

## User Accounts (SQLite — users table)

- `admin` (system_default_user) — can reset via `aionui-web resetpass`
- `dadaai` — primary user, shares bcrypt hash with admin
- `koraussie@gmail.com` — has separate hash

## Service Ports

| Service | Port | PID (PM2) |
|:--------|:-----|:----------|
| AionUi Web | 25809 | 11 |
| OpenClaw Gateway | 18789 | 7 |
| OpenClaude Bridge | — | 6 |
| OpenCode Server | — | 3 |

## Database

Path: `/root/.aionui-web/aionui-backend.db`

Useful queries:
```sql
-- All agents
SELECT name, agent_type, command, args, enabled, icon FROM agent_metadata WHERE agent_source='builtin';

-- Check password hashes
SELECT username, substr(password_hash,1,30) FROM users;

-- All conversations
SELECT id, name, type, status FROM conversations ORDER BY created_at DESC LIMIT 20;
```

## OpenClaude Bridge

- Script: `/root/openclaude-bridge/bridge.py`
- Config: `/root/openclaude-bridge/ecosystem.config.cjs`
- Binary: `/usr/bin/openclaude`
- Bot: `@dadaopenclaude_bot`
- Provider: opencode-go (deepseek-v4-flash) via `.openclaude.json`
