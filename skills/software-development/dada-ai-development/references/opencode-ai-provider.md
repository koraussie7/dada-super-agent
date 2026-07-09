# OpenCode.ai AI Provider — Configuration & Debugging

## Endpoint

- **Correct:** `https://opencode.ai/zen/go/v1`
- **NOT:** `api.opencode.ai` (returns "Hello, world!" — not an API)
- **Protocol:** OpenAI-compatible REST API

## Authentication Behavior

**Critical debugging insight — models != chat:**

| Endpoint | Bad Key Response | Good Key Response |
|----------|-----------------|-------------------|
| `GET /v1/models` | 200 (public-ish) | 200 with model list |
| `POST /v1/chat/completions` | 401 "Invalid API key" | 200 with response |

**Symptom of expired key:** The Flutter app's model selector works (loads model list), but chat shows "(API error: 401)". Test BOTH endpoints.

## Verification Commands

```bash
# Models (may work even with bad key)
curl -s https://opencode.ai/zen/go/v1/models \
  -H "Authorization: Bearer $KEY"

# Chat (REAL test of key validity)
curl -s -X POST https://opencode.ai/zen/go/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $KEY" \
  -d '{"model":"deepseek-v4-flash","messages":[{"role":"user","content":"hi"}],"max_tokens":20}'
```

## Available Models (as of May 2026)

| Model | Notes |
|-------|-------|
| `deepseek-v4-flash` | Default, fast |
| `deepseek-v4-pro` | Slower, higher quality |
| `minimax-m2.7` | — |
| `minimax-m2.5` | — |
| `kimi-k2.6` | — |
| `kimi-k2.5` | — |
| `glm-5.1` | — |
| `glm-5` | — |
| `qwen3.6-plus` | — |
| `qwen3.5-plus` | — |
| `mimo-v2-pro` | — |
| `mimo-v2-omni` | — |
| `mimo-v2.5-pro` | — |
| `mimo-v2.5` | — |
| `hy3-preview` | — |
| `gemini-2.5-flash` | Routed to Google Gemini backend, not OpenCode |
| `gemma-4-e4b-it` | Routed to local Ollama, not OpenCode |

## Configuration Location

**File:** `/root/DADA-AI/server/app/routers/ai_chat.py`

**Key variables (line ~10):**
```python
OPENDCODE_API_KEY = os.getenv("OPENDCODE_API_KEY", "<fallback>")
OPENDCODE_BASE = "https://opencode.ai/zen/go/v1"
```

The `OPENDCODE_API_KEY` env var takes precedence over the hardcoded fallback.

## Update Workflow

1. Get new key from provider
2. Edit the fallback in `ai_chat.py` (or set `OPENDCODE_API_KEY` env var)
3. Restart: `pm2 restart dada-ai-server`
4. Verify: `curl -s -X POST http://localhost:8000/ai/chat ...`

## Multi-Provider Routing in `ai_chat.py`

| Model Prefix | Backend | API Base |
|-------------|---------|----------|
| `gemini-*` | Google Gemini | `google.generativeai` SDK |
| `gemma-*` / `local` | Ollama | `localhost:11434` |
| Everything else | OpenCode.ai | `opencode.ai/zen/go/v1` |

## Multi-Domain Proxy Nuance

The Flutter app's compiled JS may hardcode different domains for different features. AI calls often go to `muhantube.com` while other APIs go to `privseai.com`. When proxying through Caddy:

- **`handle_path /ai/*`** — strips `/ai` prefix. Backend receives `/chat` instead of `/ai/chat` → **404**
- **`handle /ai/*`** — preserves full path. Backend receives `/ai/chat` → **200**

To find all hardcoded API URLs in the compiled app:
```bash
grep -oP 'https?://[^"'"'"',;)]+' /var/www/privseai/build/web/main.dart.js \
  | sort -u | grep -v "google\|flutter\|gstatic\|picsum\|unsplash\|pub.dev\|jawg\|cartocdn"
```

When adding a new domain to Caddy (e.g., `muhantube.com`), replicate ALL the `handle`/`handle_path` blocks that proxy to `localhost:8000`. Missing routes cause silent 404s on specific features.
