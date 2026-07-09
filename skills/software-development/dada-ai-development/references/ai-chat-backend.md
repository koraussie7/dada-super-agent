# AI Chat Backend (FastAPI Router)

File: `/root/DADA-AI/server/app/routers/ai_chat.py`
Managed by: PM2 process `dada-ai-server` (id 3)

## Provider Routing

| Model Prefix | Provider | Backend Endpoint |
|---|---|---|
| `gemini-*` | Google Gemini | `google.generativeai` SDK (via env key) |
| `gemma-*` or `local` | Ollama (local) | `http://localhost:11434/v1/chat/completions` |
| Everything else | OpenCode API | `https://opencode.ai/zen/go/v1` |

## OpenCode API

**Base URL:** `https://opencode.ai/zen/go/v1` (NOT `api.opencode.ai/v1`)

**API Key:** Configurable via `OPENDCODE_API_KEY` env var, with hardcoded fallback in `ai_chat.py`.

**Key format:** Both `sk-` and `csk-` prefix formats are accepted.

**Diagnosing key validity:**
- `/v1/models` returns 200 (public endpoint or key valid for listing) even when key is expired
- `/v1/chat/completions` returns 401 "Invalid API key" when key is revoked
- Always test BOTH endpoints directly against `opencode.ai/zen/go/v1` to diagnose

```bash
# Test models (may 200 even with bad key)
curl -s https://opencode.ai/zen/go/v1/models -H "Authorization: Bearer $KEY"

# Test chat (real validity check)
curl -s -X POST https://opencode.ai/zen/go/v1/chat/completions \
  -H "Content-Type: application/json" -H "Authorization: Bearer $KEY" \
  -d '{"model":"deepseek-v4-flash","messages":[{"role":"user","content":"hi"}]}'
```

## Caddy Routing

The Caddy config (`/etc/caddy/Caddyfile`) proxies `/ai/*` to `localhost:8000`.

**Critical:** Use `handle /ai/*` NOT `handle_path /ai/*`.
- `handle_path /ai/*` strips the `/ai` prefix → backend receives `/chat` → 404
- `handle /ai/*` preserves the full path → backend receives `/ai/chat` → 200

## End-to-End API Chain

```
Privseai Flutter Web App
  -> POST https://privseai.com/ai/chat   (URL hardcoded in compiled main.dart.js)
  -> Caddy handle /ai/* { reverse_proxy localhost:8000 }
  -> FastAPI ai_chat.py (prefix="/ai", endpoint="/chat")
  -> httpx.AsyncClient -> POST https://opencode.ai/zen/go/v1/chat/completions
  -> Response bubbles back up
```

## Available Models (as of May 2026)

OpenCode provider:
- `deepseek-v4-flash`, `deepseek-v4-pro`
- `kimi-k2.5`, `kimi-k2.6`
- `minimax-m2.5`, `minimax-m2.7`
- `glm-5`, `glm-5.1`
- `qwen3.5-plus`, `qwen3.6-plus`
- `mimo-v2-pro`, `mimo-v2-omni`, `mimo-v2.5-pro`, `mimo-v2.5`
- `hy3-preview`

Gemini provider:
- `gemini-2.5-flash`

Local (Ollama):
- `gemma-4-e4b-it`

## Common Issues

| Symptom | Cause | Fix |
|---|---|---|
| Chat returns "(API error: 401)" | OpenCode API key expired | Replace key in ai_chat.py or set OPENDCODE_API_KEY env var |
| Chat returns "(API error: 404)" | Caddy `handle_path` strips prefix | Change to `handle /ai/*` |
| Models load but chat fails | Key valid for listing only, not inference | Test against /chat/completions directly |
| "Connection error" in response | External API unreachable or DNS failure | Test with curl directly from server |
