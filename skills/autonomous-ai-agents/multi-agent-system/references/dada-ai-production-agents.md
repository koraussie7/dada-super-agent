# DADA-AI Production Agent System (Phase 1)

## File Structure

```
server/app/agents/
├── __init__.py              # Package marker
├── models.py                # Shared data models
├── memory.py                # 3-layer shared memory (Blackboard + Session + Profile)
├── registry.py              # Agent Registry (on/off + instructions + token tracking)
├── base.py                  # BaseAgent class (auto-notification on handle)
├── supervisor.py            # Supervisor Agent (intent classification + routing)
├── hotel_agent.py           # Hotel domain agent
├── food_agent.py            # Food domain agent
├── wallet_agent.py          # Wallet domain agent
└── notifications.py         # NotificationSystem (popup layer + domain shortcuts)

server/app/routers/
├── agent_dashboard.py       # Dashboard API (7 endpoints incl. /create)
└── notification_routes.py   # Notification API (7 endpoints)
```

## API Endpoints

### Agent Dashboard

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/agents/dashboard` | GET | Full dashboard with token usage, agent status, blackboard |
| `/agents/{id}` | GET | Single agent detail + instruction history |
| `/agents/{id}/toggle` | POST | Toggle on/off (send `{"enabled": true}` or empty for flip) |
| `/agents/{id}/instructions` | POST | Set work instructions |
| `/agents/{id}/instructions` | GET | Instruction change history |
| `/agents/create` | POST | Register new sub-agent |
| `/agents/chat` | POST | Full agent chat (Supervisor → Domain Agent) |

### Notifications (Popup Layer)

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/notifications/{user_id}` | GET | Full notification list |
| `/notifications/{user_id}/popup` | GET | Unread popup-only (for Flutter WebView) |
| `/notifications/{user_id}/count` | GET | Unread badge count |
| `/notifications/{noti_id}/read` | POST | Mark read |
| `/notifications/{user_id}/read-all` | POST | Mark all read |
| `/notifications/{noti_id}` | DELETE | Delete |
| `/notifications/test` | POST | Create test notification |

## Sub-Agent Creation

Register new agents at runtime:

```json
POST /agents/create
{
  "agent_id": "search-bot",
  "description": "Web search specialist",
  "enabled": true
}
```

Constraints: agent_id must match `[a-z0-9_-]+` (lowercase, numbers, hyphens, underscores only).

The registry creates a row in the `agents` table and stores `agent:desc:{name}` in the Blackboard. The agent appears in the dashboard immediately and can be toggled/instructed like any built-in agent.

## CLI Web Dashboard

Served at `https://privseai.com/dashboard/` — single HTML file (`/var/www/privseai/dashboard/index.html`).

### Features

| Feature | How |
|---------|-----|
| **Agent status table** | LED indicator (🟢/🔴), name, description, handled count, token usage |
| **Toggle button** | Per-row ON/OFF button |
| **+ SUB-AGENT button** | Opens CLI modal → name + description + enabled checkbox |
| **Command input** | `$` prompt at bottom: `help`, `toggle X`, `on X`, `off X`, `inst X "text"`, `create X [desc]`, `ls`, `status` |
| **System summary** | Online/Offline counts, today's tokens, estimated cost |
| **Token breakdown** | Per-agent token usage with call count |
| **Auto-refresh** | Every 5 seconds |

### Caddy Integration

```caddy
# In Caddyfile.part — add /agents/* and /notifications/* to the API path matcher:
@dada_api path /ai/* ... /groups/* /agents/* /notifications/*
handle @dada_api {
    reverse_proxy localhost:8000
}

# Serve the dashboard static files:
handle_path /dashboard/* {
    root * /var/www/privseai/dashboard
    file_server
}
```

## Domain Agents Registered

| ID | Enabled | Description |
|----|:-------:|-------------|
| supervisor | ✅ | Intent classification + routing |
| hotel | ✅ | Hotel reverse auction booking |
| food | ✅ | Food delivery & restaurant recommendations |
| wallet | ✅ | Crypto wallet (balance, send, swap) |
| taxi | ❌ | Taxi booking (planned Phase 2) |
| massage | ❌ | Massage/spa booking (planned Phase 2) |
| supplier | ❌ | Supplier dashboard (planned Phase 2) |
| payment | ❌ | Payment & points (planned Phase 2) |
| support | ❌ | Customer support (planned Phase 2) |

Custom sub-agents can be registered at runtime via `/agents/create` (up to the limit of distinct agent_id names).

## Token Usage Tracking

Every LLM call is automatically logged with:
- `agent_id` — which agent made the call
- `prompt_tokens` — input tokens
- `completion_tokens` — output tokens
- `model` — model name used
- Aggregated daily (24h UTC)

Storage: `agent_registry.db` → `token_usage` table

Cost estimate: ~$0.005 per 1K tokens with Cerebras `gpt-oss-120b`

## Environment Variables

```bash
CEREBRAS_API_KEY=csk-...           # Required for BaseAgent LLM calls
CEREBRAS_BASE_URL=https://api.cerebras.ai/v1
AGENT_LLM_MODEL=gpt-oss-120b       # Model for all agent calls
AGENT_MEMORY_DB=/root/DADA-AI/agent_memory.db
AGENT_REGISTRY_DB=/root/DADA-AI/agent_registry.db
AGENT_SESSION_TTL=3600             # In-memory session TTL (seconds)
NOTIFICATION_DB=/root/DADA-AI/notifications.db
```

## Chat Request Format

```json
POST /agents/chat
{
  "user_id": "test_user_1",
  "message": "부산에 다음주 호텔 찾아줘",
  "session_id": "optional_session",
  "language": "ko",
  "skip_supervisor": false,
  "direct_domain": null
}
```

## Cross-Agent Memory Example

```
Request 1: Hotel Agent stores "hotel:booking:user_123" = { location: "Busan", ... }
                                      ↓
Request 2: Food Agent reads blackboard → detects user is in Busan
                                      ↓
Food Agent reply mentions: "부산에 호텔 예약하셨군요! 근처 맛집을 추천드릴게요"
                                      ↓
Auto-notification: "🤖 Food Agent" appears in user's popup layer
```

## Test Commands

```bash
# Health check
curl http://localhost:8000/health

# Dashboard (status + tokens + blackboard)
curl http://localhost:8000/agents/dashboard | python3 -m json.tool

# Create a sub-agent
curl -X POST http://localhost:8000/agents/create \
  -H "Content-Type: application/json" \
  -d '{"agent_id":"search-bot","description":"Web search","enabled":true}'

# Toggle agent off
curl -X POST http://localhost:8000/agents/hotel/toggle -H "Content-Type: application/json" -d '{}'

# Set work instruction
curl -X POST http://localhost:8000/agents/wallet/instructions \
  -H "Content-Type: application/json" \
  -d '{"instruction": "BTC 전송 시 2차 확인 필수", "issued_by": "admin"}'

# Full agent chat (auto-creates notification)
curl -s --max-time 60 -X POST http://localhost:8000/agents/chat \
  -H "Content-Type: application/json" \
  -d '{"user_id":"test","message":"부산 맛집 추천해줘","language":"ko"}'

# Check auto-generated notifications
curl http://localhost:8000/notifications/test/popup

# Create manual test notification
curl -X POST http://localhost:8000/notifications/test \
  -H "Content-Type: application/json" \
  -d '{"user_id":"test","agent_id":"hotel","title":"🏨 새 입찰","body":"도착했습니다!","priority":"high"}'

# Mark all read
curl -X POST http://localhost:8000/notifications/test/read-all

# Dashboard HTML
open https://privseai.com/dashboard/
```

## Known Limitations

1. **No retry logic**: Rate limits (429) can fail requests under concurrent load
2. **Single Cerebras model**: All agents use the same `gpt-oss-120b` model
3. **No WebSocket streaming**: Chat endpoint is request/response only
4. **No cache**: Every request makes fresh LLM calls
5. **Session TTL is fixed**: Currently 1 hour, configurable via env var
6. **Notification unread cache**: In-memory only — server restart resets counts
7. **Dashboard static HTML**: No auth — accessible to anyone who can reach the URL
