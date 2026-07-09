# Chat Memory System — PocketBase + Obsidian Sync

> Created 2026-05-24 from session with Danang. Architecture for persisting Hermes chat history.

## Purpose

Users need Hermes to remember past conversations across sessions. Dual storage provides:
- **PocketBase**: Structured query (search by user, date, content)
- **Obsidian vault**: Human-readable markdown, searchable, synced to user's laptop

## Architecture

```
User (Telegram DM)
    ↓
Hermes Agent
    ↓
PocketBase (127.0.0.1:8090)
  - chat_messages collection
  - chat_sessions collection
    ↓
Sync service (cron, every 5 min)
    ↓
Obsidian vault: /root/obsidian-vault/Chat History/{user_id}/YYYY-MM-DD.md
```

## PocketBase Setup

**Superuser:** `admin@privseai.com` / `dadaai2024`
**Binary:** `/opt/pocketbase/pocketbase`
**Data:** `/opt/pocketbase/pb_data/`
**Running:** PM2 managed or manual serve on port 8090

### Collections

```json
// chat_messages
{
  "user_id": "telegram_655998421",
  "session_id": "20260514_105900_abc123",
  "role": "user|assistant",
  "content": "message text",
  "timestamp": "2026-05-14T10:59:00Z",
  "collectionId": "...",
  "collectionName": "chat_messages"
}

// chat_sessions
{
  "session_id": "20260514_105900_abc123",
  "user_id": "telegram_655998421",
  "title": "Void IDE setup discussion",
  "created_at": "2026-05-14T10:59:00Z",
  "message_count": 42,
  "collectionId": "...",
  "collectionName": "chat_sessions"
}
```

### Create Collections (via PocketBase SDK or REST API)

```bash
# Auth first
TOKEN=$(curl -s http://127.0.0.1:8090/api/admins/auth-with-password \
  -H "Content-Type: application/json" \
  -d '{"identity":"admin@privseai.com","password":"dadaai2024"}' | jq -r '.token')

# Create chat_sessions collection
curl -s -X POST http://127.0.0.1:8090/api/collections \
  -H "Authorization: $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "chat_sessions",
    "type": "base",
    "schema": [
      {"name": "session_id", "type": "text", "required": true},
      {"name": "user_id", "type": "text", "required": true},
      {"name": "title", "type": "text"},
      {"name": "created_at", "type": "autodate", "onCreate": true},
      {"name": "message_count", "type": "number"}
    ]
  }'
```

## FastAPI Endpoints (DADA-AI server, port 8000)

Suggested endpoints to add to `server/app/routers/`:

- `POST /chat/memory/save` — Save a single message or batch
- `GET /chat/memory/search?q=keyword&user_id=...` — Full-text search
- `GET /chat/memory/history?user_id=...&limit=20` — Recent sessions
- `POST /chat/memory/sync` — Trigger Obsidian export

## Sync Script Location

`~/.hermes/scripts/chat-memory-sync.py`

Poll PocketBase for new messages since last sync, write formatted markdown to:
`/root/obsidian-vault/Chat History/{user_id}/{date}.md`

## Hermes Integration

Future enhancement: add pre-turn hook that queries PocketBase for past context relevant to the current message, injects as system prompt context.
