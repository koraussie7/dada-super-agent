---
name: production-agent-system
description: Build and operate production-grade multi-agent systems — shared memory (Blackboard), agent registry with on/off toggle, base agent pattern, domain specialists, CLI dashboard, notification system, server terminal, and auth-protected web UI.
trigger: User asks to build an agent system, multi-agent architecture, agent dashboard, or agent control panel for a production app.
---

# Production Multi-Agent System

A reusable architecture for building production-grade multi-agent systems within a FastAPI + Caddy + SQLite stack. Designed for **DADA-AI** style super-apps with multiple business domains.

## Architecture

```
3-Layer Memory:
  Blackboard (SQLite)  — cross-agent shared state with TTL
  Session (In-Memory)  — real-time conversation context
  Profile (SQLite)     — persistent user preferences/activity

Agent Pipeline:
  Supervisor → Intent Classification → Domain Agent → Result + Notification
                           ↕
                    Blackboard (shared memory)
```

## Directory Structure

```
server/app/agents/
├── __init__.py          # Package
├── models.py            # Shared data models (AgentDomain, IntentClassification)
├── memory.py            # 3-layer shared memory (Blackboard + Session + Profile)
├── registry.py          # Agent Registry (register, toggle, instructions, token tracking)
├── base.py              # BaseAgent class (LLM, memory, registry, notification)
├── supervisor.py        # Supervisor Agent (intent classification, routing)
├── hotel_agent.py       # Example domain agent
├── food_agent.py        # Example domain agent
├── wallet_agent.py      # Example domain agent
├── notifications.py     # Notification system (agent → popup alerts)

server/app/routers/
├── agent_dashboard.py   # Dashboard API (status, toggle, instructions, create, chat)
├── notification_routes.py  # Notification API (popup, count, mark-read)
├── terminal_routes.py   # Server terminal API (whitelisted commands)

dashboard/
└── index.html           # CLI-style web dashboard (single page, no deps)
```

## Implementation Steps

### 1. Shared Memory System (`memory.py`)
- Blackboard: SQLite `blackboard` table with TTL-based expiry
- Session: In-memory dict with thread-safety
- Profile: SQLite `user_profiles` + `agent_log` for audit trail
- Singleton `AgentMemory` with `get_context()` / `update_context()` / `transfer_context()`

### 2. Agent Registry (`registry.py`)
- SQLite `agents` table with: agent_id, enabled, instructions, last_active, total_handled, errors, healthy
- `toggle(agent_id, enabled)` — ON/OFF with state flip option
- `set_instruction(agent_id, text)` — work instructions stored in both SQLite and Blackboard
- `record_token_usage()` — daily-aggregated token tracking per agent
- `dashboard()` — full JSON with per-agent status, token stats, blackboard entries

### 3. Base Agent (`base.py`)
- `BaseAgent(agent_id, domain)` — parent for all domain agents
- `handle(req)` — lifecycle: check_enabled → load_context → check_instructions → process → record_activity → create_notification → log
- `_llm_call()` / `_llm_call_json()` — Cerebras gpt-oss-120b with auto token tracking
- `save_to_blackboard()` / `read_from_blackboard()` — cross-agent memory shortcuts
- Config via env: `CEREBRAS_API_KEY`, `CEREBRAS_BASE_URL`, `AGENT_LLM_MODEL`

### 4. Domain Agents
- Inherit `BaseAgent`
- Override `_process(req, context, instructions)` → return `AgentResponse`
- Use `_llm_call()` for role-specific prompts
- Save context to Blackboard for cross-agent sharing
- Agent-specific notifications via `notify_*()` methods

### 5. Dashboard API (`agent_dashboard.py`)
| Method | Endpoint | Purpose |
|--------|----------|---------|
| GET | `/agents/dashboard` | Full status + tokens + blackboard |
| GET | `/agents/{id}` | Single agent detail |
| POST | `/agents/{id}/toggle` | ON/OFF (omit enabled to flip) |
| POST | `/agents/{id}/instructions` | Set work instruction |
| GET | `/agents/{id}/instructions` | Instruction history |
| POST | `/agents/create` | Register new sub-agent |
| POST | `/agents/chat` | Supervisor → Domain Agent |

### 6. Notification System (`notifications.py`)
- SQLite `notifications` table: user_id, agent_id, title, body, priority, action_type, action_data, is_read, is_popup
- `notify(user_id, ...)` — create notification
- `get_popup_notifications(user_id)` — unread popup alerts
- Built-in helpers: `notify_hotel_booking()`, `notify_food()`, `notify_wallet()`
- Auto-notify every agent response via BaseAgent.handle()

### 7. Server Terminal (`terminal_routes.py`)
- 68 whitelisted base commands (ls, ps, df, curl, git, python3, pm2, docker, caddy, etc.)
- `POST /terminal/exec` — execute command, return stdout/stderr/exit_code/duration_ms
- Safety: `rm -rf /` blocked, configurable timeout, workdir support

### 8. CLI Web Dashboard (`dashboard/index.html`)
- Single HTML file, no build step, no JS dependencies
- **Execution Chain** — Hermes → OpenClaw → OpenClaude visual pipeline
- **Agent Table** — all agents with LED status, token usage, toggle buttons
- **Summary Panel** — online/offline count, today's tokens, estimated cost, blackboard stats
- **CLI Command Bar** — `toggle <agent>`, `on/off <agent>`, `inst <agent> <text>`, `create <name> [desc]`, `ls`, `status`
- **🖥️ Terminal Modal** — full server shell with history (↑↓ arrows), exit codes, timing
- **+ SUB-AGENT** button — modal with name/description/enabled fields
- Auto-refresh every 5 seconds

### 9. Caddy Configuration
```caddy
# Dashboard with basic auth
handle_path /dashboard/* {
    basic_auth {
        danang $2a$14$...
    }
    root * /var/www/privseai/dashboard
    file_server
}

# Agent API proxy (strip /dashboard prefix)
@dash_api path /dashboard/api/*
handle @dash_api {
    uri strip_prefix /dashboard
    reverse_proxy localhost:8000
}

# Add agent/notification/terminal paths to main DADA-AI API matcher
@dada_api path /ai/* /food/* ... /agents/* /notifications/* /terminal/*
```

## Pitfalls

- **Import path**: Agents module under `app/agents/` requires `from app.agents.xxx` imports, not `from agents.xxx`
- **openai package**: The `openai` Python package must be installed in the venv (`pip install openai`)
- **Caddy path matching**: Add new API paths to the `@dada_api` matcher AND ensure they're not caught by SPA fallback
- **Caddy auth**: Use `basic_auth` (not deprecated `basicauth`). Hash password with `caddy hash-password --plaintext "pass"`
- **Dashboard auth**: Both the HTML file server AND the API proxy need auth coverage — protect the `handle_path` not the proxy
- **Token tracking**: The `token_usage` table uses a UNIQUE constraint on (agent_id, date, model). Daily aggregation happens on INSERT ... ON CONFLICT DO UPDATE
- **Notifications**: BaseAgent auto-creates a notification for every handled request. Domain agents can add specialized ones via `notify_*()`. If this is too noisy, add a confidence threshold check.
- **Security model**: The terminal whitelist approach (`ALLOWED_COMMANDS`) is a simple first gate. For production, add IP whitelisting or token-based auth on `/terminal/*` endpoints.

## Quick Start

```bash
# 1. Install deps
pip install openai httpx

# 2. Set env (server/.env)
CEREBRAS_API_KEY=csk-...
CEREBRAS_BASE_URL=https://api.cerebras.ai/v1
AGENT_LLM_MODEL=gpt-oss-120b

# 3. Register routes in main.py
from app.routers.agent_dashboard import router as agent_dashboard_router
app.include_router(agent_dashboard_router)

# 4. Add Caddy paths
# Add /agents/* /notifications/* /terminal/* to @dada_api path matcher

# 5. Create dashboard HTML at /var/www/privseai/dashboard/index.html

# 6. Restart
pm2 restart dada-ai-server
caddy reload --config /etc/caddy/Caddyfile
```
