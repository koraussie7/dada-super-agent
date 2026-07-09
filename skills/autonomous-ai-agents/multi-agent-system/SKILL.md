---
name: multi-agent-system
description: "Production multi-agent system architecture — Supervisor/routing pattern, 3-layer shared memory (Blackboard/Session/Profile), Agent Registry with on/off toggle + work instructions + token tracking, Base Agent class, cross-agent context sharing, and operational dashboard API."
version: 1.0
metadata:
  hermes:
    tags: [multi-agent, architecture, shared-memory, agent-registry, supervisor, routing, orchestration, token-tracking]
    related_skills: [dada-ai-development, unified-auction-engine, multi-agent-task-manager, chat-memory-system]

---

# Multi-Agent System Architecture

Design and implement production-grade multi-agent systems with shared memory, operational controls, and cross-agent context routing.

## Architecture Overview

```
                     ┌─────────────────────────────┐
                     │    Supervisor Agent           │
                     │  Intent Classification +      │
                     │  Route to Domain Agent        │
                     └──────────┬──────────────────┘
                                │
          ┌─────────────────────┼─────────────────────┐
          ▼                     ▼                     ▼
  ┌───────────────┐   ┌───────────────┐   ┌───────────────┐
  │ Domain Agent A │   │ Domain Agent B │   │ Domain Agent C │
  │ Hotel          │   │ Food           │   │ Wallet         │
  └───────┬───────┘   └───────┬───────┘   └───────┬───────┘
          └────────────────────┼────────────────────┘
                               ▼
                    ┌─────────────────────┐
                    │   Shared Memory      │
                    │  (Blackboard +       │
                    │   Session + Profile) │
                    └─────────────────────┘
```

## Trigger Conditions

Use this skill when:
- Building a multi-agent system where agents need to share context
- Designing a production agent router (Supervisor → Domain Specialists)
- Implementing agent operational controls (on/off, work instructions, monitoring)
- Setting up cross-agent memory so Agent B knows what Agent A did
- Adding token usage tracking and cost monitoring for agent operations

## Core Components

### 1. Shared Memory (3-Layer)

```
┌─────────────────────────────────────────────────────┐
│                  AgentMemory API                      │
├──────────────────┬──────────────────┬────────────────┤
│   Blackboard     │    Session       │    Profile      │
│   (SQLite)       │   (In-Memory)    │   (SQLite)      │
│   Cross-agent    │   Real-time      │   Persistent    │
│   data sharing   │   conversation   │   user prefs    │
│   TTL-based      │   context        │   transaction   │
│   expiration     │   agent state    │   history       │
└──────────────────┴──────────────────┴────────────────┘
```

**Blackboard** — Any agent writes key-value data; any other agent reads it.
```python
# Write
memory.write("hotel:booking:user_123", {"location": "Busan"}, domain="hotel", user_id="user_123")

# Read (any agent)
booking = memory.read("hotel:booking:user_123")

# Get full context for an agent request
ctx = memory.get_context(user_id="user_123", session_id="sess_1")
# Returns: { user_id, session: {...}, profile: {...}, blackboard: [...], recent_actions: [...] }
```

**Session** — In-memory dict per session_id with TTL eviction. Stores current agent state and handoff data.

**Profile** — SQLite-based persistent user profiles with preferences, language, recent activity.

### 2. Agent Registry (Operational Control)

```python
from agents.registry import agent_registry

# Register
agent_registry.seed_default_agents()  # Creates supervisor, hotel, food, wallet, etc.

# Toggle ON/OFF
agent_registry.toggle("hotel", enabled=False)
agent_registry.toggle("hotel")  # Flips current state

# Work Instructions
agent_registry.set_instruction("wallet", "BTC 전송 시 2차 확인 필수")

# Dashboard
dashboard = agent_registry.dashboard()
# Returns: { status, total_agents, online_agents, agents: [...],
#            token_usage: { today: { total_tokens, per_agent: [...] }, all_time: [...] },
#            blackboard: { total_entries, by_domain } }
```

### 3. Base Agent Class

Every domain agent extends `BaseAgent`:

```python
from agents.base import BaseAgent
from agents.models import AgentRequest, AgentResponse, AgentDomain

class MyAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            agent_id="my_agent",
            domain=AgentDomain.HOTEL,
            description="Does X"
        )

    async def _process(self, req: AgentRequest, context: dict, instructions: str) -> AgentResponse:
        # LLM call (auto-tracks tokens)
        reply = self._llm_call(system_prompt, user_prompt, temperature=0.3)
        
        # JSON LLM call
        data = self._llm_call_json(system_prompt, user_prompt)
        
        # Save to blackboard
        self.save_to_blackboard("key", value, user_id=req.user_id)
        
        # Read from blackboard (cross-agent)
        other_data = self.read_from_blackboard("other_agent:key")
        
        return AgentResponse(domain=self.domain, reply=reply, ...)
```

**Auto-tracking**: Every `_llm_call()` automatically records:
- Token usage (prompt + completion) → daily aggregation in `token_usage` table
- Activity (success/error) → `total_handled` / `errors` counters
- Action log → `agent_log` table for auditing

### 4. Supervisor Agent (Router)

The Supervisor classifies incoming messages and routes to the right domain agent:

```python
async def _process(self, req, context, instructions):
    classification = self._llm_call_json(
        ROUTING_SYSTEM_PROMPT,
        f"User message: {req.message}"
    )
    # Returns: { "domain": "hotel", "sub_intent": "booking",
    #            "confidence": 0.95, "entities": {...}, "agents": ["hotel"] }
    
    # Store classification in blackboard for downstream agents
    self.save_to_blackboard(f"supervisor:intent:{req.user_id}", ...)
    
    return AgentResponse(
        domain=intent.domain,
        action_required=True,
        action_data={"domain": domain, "agents": ["hotel"]},
    )
```

### 5. Cross-Agent Context Sharing

When Agent A stores data, Agent B can read it:

```
Hotel Agent: saves "hotel:booking:user_123" → { location: "Busan", check_in: "2026-06-01" }
                                                             ↓
Food Agent:  reads "hotel:booking:user_123" → "아, 이用户 부산이구나! 부산 맛집 추천"
Wallet Agent: reads "hotel:booking:user_123" → "여행자금 확인 필요"
```

## Dashboard API Pattern

FastAPI router exposing all agent controls:

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/agents/dashboard` | GET | Full dashboard (status + tokens + memory) |
| `/agents/{id}` | GET | Single agent detail |
| `/agents/{id}/toggle` | POST | On/off with optional `enabled` param |
| `/agents/{id}/instructions` | POST | Set work instructions |
| `/agents/{id}/instructions` | GET | Instruction history |
| `/agents/create` | POST | Register new sub-agent (name, description, enabled) |
| `/agents/chat` | POST | Full Supervisor → Domain Agent chain |

### 6. Agent Notification System (Popup Layer)

Every agent response automatically generates a notification that appears in the mobile app's popup layer.

**Architecture:**

```
Agent handles request → success + confidence ≥ 0.3
                           ↓
BaseAgent.handle() → NotificationSystem.notify()
                           ↓
              notifications.db (SQLite)
                           ↓
              GET /notifications/{user_id}/popup  ← Flutter WebView renders this
```

**NotificationSystem API:**

```python
from app.agents.notifications import get_notifications, notify_user

noti = get_notifications()

# Generic notification
noti.notify(user_id="user_123", title="🤖 Hotel Agent", body="...",
            agent_id="hotel", priority="normal", action_type="agent_reply",
            is_popup=True)

# Domain-specific shortcuts (pre-defined templates)
noti.notify_hotel_booking(user_id, location="Busan", status="requested")
# status options: requested, bid_received, confirmed

noti.notify_food(user_id, restaurant="Gamjagol", status="order_placed")
# status options: order_placed, preparing, delivering, delivered

noti.notify_wallet(user_id, action="send", chain="BTC", amount="0.1")
# action options: send, receive, swap, balance_low
```

**Auto-notification** — The `BaseAgent.handle()` method automatically calls `noti.notify()` for every successful request (confidence ≥ 0.3, no error). Individual agents can add domain-specific notifications via the shortcuts above.

### 7. Sub-Agent Creation

Register new agents at runtime via API or dashboard:

```bash
# API
curl -X POST /agents/create \
  -H "Content-Type: application/json" \
  -d '{"agent_id": "search-bot", "description": "Web search specialist", "enabled": true}'
```

The registry creates a row in `agents` table and populates the Blackboard with `agent:desc:{name}`. The new agent appears in the dashboard immediately. Sub-agent names must match `[a-z0-9_-]+` (lowercase, numbers, hyphens, underscores).

### 8. CLI-Style Web Dashboard

A single-file HTML dashboard (`index.html`) at `privseai.com/dashboard/` provides terminal-style agent control:

```
+ SUB-AGENT button → Opens CLI modal for name/description/enabled
Agent table        → LED status, token usage, TOGGLE button per row
$ command input    → help, toggle/on/off <agent>, inst <agent> <text>, create <name> [desc], ls, status
Live auto-refresh  → Every 5 seconds
Right panel        → System summary, token breakdown, blackboard info
```

**Caddy integration**: Add `/agents/*` and `/notifications/*` to the DADA-AI API proxy path matcher in `Caddyfile.part`:

```
@dada_api path /ai/* ... /groups/* /agents/* /notifications/*
```

The dashboard is served by a `file_server` directive pointing to the build directory (e.g. `/var/www/privseai/dashboard/`).

**Database:** `notifications.db` → `notifications` table with columns:
`id, user_id, agent_id, title, body, priority, action_type, action_data, is_read, is_popup, created_at`

**Unread count** is cached in-memory and invalidated on any write, so repeated `GET /count` calls are fast.

### Notification API Endpoints

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/notifications/{user_id}` | GET | Full notification list (with pagination) |
| `/notifications/{user_id}/popup` | GET | **Unread popup-layer notifications only** (for Flutter WebView) |
| `/notifications/{user_id}/count` | GET | Unread count (for badge) |
| `/notifications/{noti_id}/read` | POST | Mark single notification read |
| `/notifications/{user_id}/read-all` | POST | Mark all read |
| `/notifications/{noti_id}` | DELETE | Delete a notification |
| `/notifications/test` | POST | Create test notification for debugging |

### File Structure (server/app/)

```
agents/notifications.py        # NotificationSystem class + domain shortcuts
routers/notification_routes.py  # FastAPI router (7 endpoints)
```

## Pitfalls

1. **Import paths in subpackages**: If agents module lives at `app/agents/`, all internal imports must be `from app.agents.xxx` not `from agents.xxx`. The `app.` prefix is required when the module is nested under the FastAPI `app` package.
2. **Missing `openai` package**: The `BaseAgent` uses `openai.OpenAI` for Cerebras calls. This is NOT in the default `fastapi` requirements — must be installed explicitly (`pip install openai`).
3. **Cerebras API rate limits**: `gpt-oss-120b` can return 429 (rate limit) under concurrent load. The BaseAgent does NOT implement retry — add `tenacity` or exponential backoff for production.
4. **API key propagation**: Cerebras key must be in the server's `.env` file (not just root `~/.bashrc`). pm2 processes don't inherit shell env vars — use `.env` files with `load_dotenv()` or `pm2 ecosystem.config.js`.
5. **Token tracking initialization**: The `token_usage` table uses an `UNIQUE(agent_id, date, model)` constraint. If multiple processes write concurrently, use `ON CONFLICT DO UPDATE` (already implemented in the registry).
6. **Multiple LLM calls per request**: Each agent makes 2+ LLM calls (main + JSON extraction). A complex flow (Supervisor → Agent) can need 3+ calls → 30+ seconds. Set HTTP timeouts accordingly. Consider consolidating into a single call with structured output.
7. **Session isolation**: Use separate `session_id` values for distinct user conversations to prevent context leaking between users. The in-memory Session store has a 1-hour TTL by default.
8. **Blackboard cleanup**: Expired entries are cleaned up lazily (every 4 writes, 25% chance). For high-traffic systems, add a periodic cronjob to run `cleanup_expired()`.
9. **Agent file structure**: Keep each domain agent in its own file (e.g. `hotel_agent.py`, `food_agent.py`). Import and register them in the dashboard router's `DOMAIN_AGENTS` dict.
10. **pm2 restart for new routers**: Adding a new router or agent module requires a full `pm2 restart <app-name>` — hot reload won't pick up new `app.include_router()` calls.

## Absorbed Skills

The following related skills have been consolidated into this umbrella. Their content is preserved as references in `references/`:

| Former Skill | Topic |
|---|---|
| multi-agent-zenml-pipeline | ML pipeline orchestration with ZenML |
| multi-server-worker-farm | SSH-based distributed worker orchestration |
| production-agent-system | Production deployment and monitoring |
| agent-web-dashboard | Web-based control dashboards |
