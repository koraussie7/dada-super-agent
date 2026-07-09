---
name: chat-memory-system
description: 채팅 메모리 시스템 — PocketBase + Obsidian 자동 동기화
triggers:
  - user asks about saving/remembering chat history
  - user wants to search past conversations
  - working with PocketBase filters or API
  - building user memory/persistence features
domain: software-development
---

# 채팅 메모리 시스템 (Chat Memory)

DADA-AI 앱과 Hermes Agent의 모든 채팅을 PocketBase에 저장하고 Obsidian에 자동 동기화합니다.

## Architecture

```
Flutter App / Telegram
    ↓
FastAPI /chat/memory/*  (port 8000)
    ↓
PocketBase (port 8090) ←→ SQLite
    ↓  (sync on request)
Obsidian Vault (/root/obsidian-vault/Chat History/)
```

## API Endpoints

All endpoints at `http://localhost:8000/chat/memory/`

### Sessions
```bash
# Create session
curl -X POST http://localhost:8000/chat/memory/sessions \
  -H "Content-Type: application/json" \
  -d '{"title":"Chat title","platform":"telegram","model":"deepseek-v4-flash"}'

# Get session + messages
curl http://localhost:8000/chat/memory/sessions/{id}
```

### Messages
```bash
# Save message
curl -X POST http://localhost:8000/chat/memory/messages \
  -H "Content-Type: application/json" \
  -d '{"session_id":"...","role":"user","content":"message text"}'
```

### Search
```bash
curl -X POST http://localhost:8000/chat/memory/search \
  -H "Content-Type: application/json" \
  -d '{"query":"search term","limit":5}'
```

### Obsidian Sync
```bash
curl -X POST http://localhost:8000/chat/memory/sync-obsidian/{session_id}
```

## PocketBase Collections

### chat_sessions (base)
| Field | Type | Notes |
|-------|------|-------|
| title | text | required |
| userId | text | |
| platform | text | telegram, web, discord... |
| model | text | deepseek-v4-flash, etc. |
| messageCount | number | auto-incremented on each message |

### chat_messages (base)
| Field | Type | Notes |
|-------|------|-------|
| session | text | session_id (manual relation — text field, not typed relation) |
| role | text | user, assistant, system, tool |
| content | text | required |
| metadata | json | optional |

## PocketBase v0.38 — Critical Bugs & Workarounds

PocketBase v0.38 (current server version) has several API quirks:

### Bug 1: `sort` parameter causes 400 errors
**Symptom**: Any filter query with `sort=created` or `sort=-created` returns 400.
**Fix**: Omit `sort` entirely. Results come in default order.

### Bug 2: httpx URL-encodes quotes — PocketBase can't parse them
**Symptom**: httpx `params=` encodes `'` as `%27`. PocketBase v0.38 cannot decode `%27` back to `'` in filter expressions. Direct curl with unencoded quotes works fine.
**Fix**: Construct filter URLs with `urllib.parse.quote(filter_raw, safe="'")`:
```python
import urllib.parse
filter_raw = "session='" + session_id + "'"
filter_enc = urllib.parse.quote(filter_raw, safe="'")
url = f"{PB_URL}/api/collections/chat_messages/records?filter={filter_enc}&perPage=200"
resp = await client.get(url, headers={"Authorization": token})
```

### Bug 3: Superuser auth endpoint (v0.23+)
Pre-v0.23: `POST /api/admins/auth-with-password` (404)
v0.23+: `POST /api/collections/_superusers/auth-with-password`

### Bug 4: Collection creation uses `fields` not `schema`
Using `"schema": [...]` silently creates empty collections (only `id` field).
Use `"fields": [...]` instead.

## Obsidian Sync

Synced to `/root/obsidian-vault/Chat History/YYYY-MM-DD Title.md`:
```markdown
# Chat Title
> **날짜**: 2026-05-24  
> **플랫폼**: telegram  
> **세션**: abc123...

### 👤 10:59 - User
message text

### 🤖 11:00 - Assistant
response text
```

## Pitfalls

1. **PocketBase v0.38 bugs** — always test filter queries via curl before integrating. `sort` and URL-encoded quotes are known issues.
2. **PM2 restart needed** — after FastAPI router changes, `pm2 restart dada-ai-server`.
3. **Token caching** — superuser token cached globally; if PocketBase restarts, cached token becomes invalid.
4. **Message order** — without `sort`, messages may not be chronological. Add a sequence field if order matters.
