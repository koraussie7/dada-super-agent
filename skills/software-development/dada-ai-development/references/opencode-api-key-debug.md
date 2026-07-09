# OpenCode API Key Debug — 2026-05-16

## Symptom

AI chat in the Privseai app doesn't respond. The app sends a chat message but gets no response or an error.

## API Test

The DADA-AI FastAPI server proxies chat requests to `https://opencode.ai/zen/go/v1/chat/completions` using `OPENDCODE_API_KEY` (env var or hardcoded fallback).

### Diagnostic Commands

```bash
# 1. Check models listing (may pass even when chat fails)
curl -s -w "\nHTTP:%{http_code}" https://opencode.ai/zen/go/v1/models \
  -H "Authorization: Bearer $KEY" | tail -3
# → 200, list of models

# 2. Check chat completions (the actual failing endpoint)
curl -s -w "\nHTTP:%{http_code}" https://opencode.ai/zen/go/v1/chat/completions \
  -H "Authorization: Bearer $KEY" \
  -H "Content-Type: application/json" \
  -d '{"model":"deepseek-v4-flash","messages":[{"role":"user","content":"hi"}],"stream":false}'
# → 401 {"type":"error","error":{"type":"AuthError","message":"Invalid API key."}}

# 3. Test through the Privseai proxy
curl -s -w "\nHTTP:%{http_code}" -X POST https://privseai.com/ai/chat \
  -H "Content-Type: application/json" \
  -d '{"model":"deepseek-v4-flash","messages":[{"role":"user","content":"hello"}],"stream":false}'
# → 200 with {"choices":[{"message":{"content":"(API error: 401)"}}]}
```

### Root Cause

The hardcoded fallback key `csk-dm666k8pcynxxtwtp4vjkrrny6dchdwwnnxwwefpx8fve4nm` has **models-list permission only**. It returns 200 on `GET /models` but 401 on `POST /chat/completions`.

This is a key scope mismatch — OpenCode issues different API keys for different access levels. The models-list endpoint is read-only, the chat endpoint needs write/chat permission.

### Production Server Details

| Component | Value |
|-----------|-------|
| Backend | FastAPI at `/root/DADA-AI/server/app/main.py` (port 8000) |
| AI Router | `/root/DADA-AI/server/app/routers/ai_chat.py` |
| API Key Source | `os.getenv("OPENDCODE_API_KEY", "<hardcoded-fallback>")` — reads from **OS environment variables only**, NOT from `.env` files automatically |
| .env file loading | NOT automatic — requires `load_dotenv()` call in `main.py` + `python-dotenv` installed in venv |
| Server start | Standalone uvicorn (NOT PM2): `uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 2` |

### Another Dimension: Model Routing

Even with a valid API key, the user's app may still get errors if the **model doesn't exist** in the upstream provider. The DADA-AI app defaults to `gemini-2.5-flash`, but OpenCode API only has models like `deepseek-v4-flash`, `kimi-k2.6`, etc. — no Gemini models.

**Fix:** The `/ai/chat` router now routes based on model name prefix:
- `gemini-*` → Google Gemini API (uses `AUXILIARY_VISION_API_KEY` env var)
- `deepseek-*` / others → OpenCode API
- `gemma-*` / `local` → local Ollama (`localhost:11434`)

This was added 2026-05-16. See the main DADA-AI development skill for the full routing table.

### ⚠️ Important: `os.getenv()` Does NOT Read `.env` Files

Python's `os.getenv("KEY", "default")` ONLY reads from actual OS environment variables passed to the process. A `.env` file sitting on disk is NOT automatically loaded — you must explicitly call `load_dotenv()` from the `python-dotenv` library. If you only create a `.env` file without `load_dotenv()`, the key will NOT be picked up.

### ⚠️ Important: Environment Variable Name Must Match Exactly

The code reads `os.getenv("OPENDCODE_API_KEY", ...)` — note the **extra 'D'** after "OPEN": `OPENDCODE_API_KEY`. If your system or startup script sets `OPENCODE_API_KEY` (without the 'D'), it will NOT be picked up. The code will silently fall back to the hardcoded default key.

```bash
# ✅ Correct — matches code
export OPENDCODE_API_KEY="sk-your-key"

# ❌ Wrong — missing the 'D', won't be read
export OPENCODE_API_KEY="sk-your-key"

# Check: grep for the exact variable name in your startup scripts/services
grep -r "OPENCODE_API_KEY\|OPENDCODE_API_KEY" /etc/systemd /root/DADA-AI/server/ \
  --include="*.sh" --include="*.service" --include="*.conf" --include="*.env" --include="*"
```

The two environment variables (`OPENCODE_API_KEY` vs `OPENDCODE_API_KEY`) are distinct. Having the wrong one set in the environment is equivalent to having nothing set — `os.getenv("OPENDCODE_API_KEY", "default")` will return the default even though `OPENCODE_API_KEY` is set.

### Fix (Full Procedure)

1. **Get a new OpenCode API key** with chat completions permission

2. **Create `.env` file** at the server root:
   ```bash
   cd /root/DADA-AI/server
   echo 'OPENDCODE_API_KEY="csk-your-new-key"' > .env
   ```

3. **Add `load_dotenv()` to `server/app/main.py`** (if not already there):
   ```python
   import os
   from dotenv import load_dotenv
   load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))
   ```

4. **Install `python-dotenv`** in the venv:
   ```bash
   cd /root/DADA-AI/server
   venv/bin/pip install python-dotenv
   ```
### Server Restart (No PM2 — standalone uvicorn)

```bash
# Force-kill old processes on port 8000
fuser -k 8000/tcp
sleep 2
cd /root/DADA-AI/server && nohup venv/bin/uvicorn app.main:app \
  --host 0.0.0.0 --port 8000 --workers 2 >> server.log 2>&1 &
```

   Verify the server started:
   ```bash
   ss -tlnp | grep 8000
   ```
   
   Check which environment variables the server process actually sees:
   ```bash
   cat /proc/$(ss -tlnp | grep 8000 | grep -oP 'pid=\K\d+')/environ 2>/dev/null \
     | tr '\0' '\n' | grep -i api_key
   ```

6. **Verify**:
   ```bash
   # Health check first
   curl -s https://privseai.com/health
   
   # AI chat test
   curl -s -X POST https://privseai.com/ai/chat \
     -H "Content-Type: application/json" \
     -d '{"model":"deepseek-v4-flash","messages":[{"role":"user","content":"hi"}]}' | python3 -m json.tool
   # Expected: {"id":"...","choices":[{"message":{"content":"..."}}]}
   ```

### Alternative: Route Through Local Hermes API

The Hermes API server (port 8643) runs deepseek-v4-flash and is already configured:
```python
# In ai_chat.py, change to:
HERMES_BASE = "http://localhost:8643/v1"
HERMES_API_KEY = "hermes-desktop-key"
```
This costs nothing and doesn't need an external API key.
