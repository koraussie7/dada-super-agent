# OpenClaw Gateway Diagnosis Reference

Quick reference for diagnosing OpenClaw gateway health and agent readiness.

## Diagnostic Playbook: "OpenClaw Doesn't Work"

When the user reports OpenClaw isn't working, follow this systematic triage:

```
Step 1: Process alive?          → ps aux | grep openclaw | grep -v grep
Step 2: Health endpoint?        → curl -s http://localhost:18789/health
Step 3: PM2 status?             → pm2 list (check if process is "online")
Step 4: CLI status?             → openclaw status
Step 5: Agent test?             → timeout 30 openclaw agent --local -m "ping"
Step 6: PM2 error logs?         → tail -50 ~/.pm2/logs/openclaw-gateway-error.log
Step 7: Provider API direct?    → curl provider endpoint directly (see Provider Key Testing below)
```

### Symptom → Root Cause → Fix

| Symptom | Root Cause | Diagnosis | Fix |
|---------|-----------|-----------|-----|
| `openclaw agent --local` hangs/times out after 15-60s | Provider API key invalid/expired. Gateway is alive but LLM calls fail. | `curl` the provider API directly (see Provider Key Testing table). | Generate new API key, update `models.json` and `~/.hermes/.env`. |
| Telegram bot keeps disconnecting every ~10min (`channel stop exceeded 5000ms`, `exit code 1`) | Telegram channel plugin crash-loop. PM2 shows restart pattern. | `tail -50 /root/.pm2/logs/openclaw-gateway-error.log` → look for `channel exited: Telegram ingress worker exited with code 1` | Restart the gateway: `pm2 restart openclaw-gateway`. If persistent, check bot token validity and Telegram API access. |
| Gateway shows `online` in PM2 but port 18789 not listening | Gateway crashed immediately after startup (auth/bind config error). PM2 auto-restarts but fails each time. | `tail -5 /root/.pm2/logs/openclaw-gateway-error.log` → look for `Refusing to bind` or `EADDRINUSE` | Fix config error (usually `bind: "lan"` + `auth: "none"`), restart. |
| `openclaw status` works but agent never responds to Telegram messages | Provider API key invalid (gateway is fine, model calls fail silently). | `tail -50 /root/.pm2/logs/openclaw-gateway-error.log` → look for `AuthError` or `Invalid API key` | Same as first row: update provider API key. |
| Flutter web build succeeds but OpenClaw Telegram bot doesn't respond | The two systems are independent. Build success doesn't affect OpenClaw. | Check PM2 error logs for provider auth errors from agent LLM calls. | Fix provider key in `models.json`. |
| Multiple `openclaw.json.clobbered.*` files appear after config edit | Config was overwritten and restored from `last-good` — you edited only `openclaw.json` but not `openclaw.json.last-good`. | `ls ~/.openclaw/openclaw.json.clobbered.* | wc -l` | Always update both `openclaw.json` AND `openclaw.json.last-good` with identical content. |

### Quick PM2 Log Check

PM2 error logs are the single most valuable source for "OpenClaw doesn't work" diagnosis. Check these first:

```bash
# Error log (most important — shows provider auth errors, Telegram crashes)
tail -50 /root/.pm2/logs/openclaw-gateway-error.log

# Standard out log (shows startup, telegram polling, heartbeats)
tail -50 /root/.pm2/logs/openclaw-gateway-out.log

# Filter for common failure patterns
tail -50 /root/.pm2/logs/openclaw-gateway-error.log | grep -iE "error|auth|invalid|api.key|refusing|exit.code"
```

## Quick Status Triad

```bash
# 1. Is the gateway running?
ps aux | grep openclaw | grep -v grep

# 2. Is the health endpoint responding?
curl -s -o /dev/null -w "%{http_code}" http://localhost:18789/health

# 3. Is the agent AI-ready?
openclaw agent --local -m "ping" 2>&1 | head -5
```

## Config File Locations

| File | Purpose |
|------|---------|
| `~/.openclaw/openclaw.json` | Main gateway config (port, auth, agents, plugins, top-level providers) |
| `~/.openclaw/agents/main/agent/models.json` | Per-agent model definitions with provider configs (API keys, base URLs, model lists) |
| `~/.openclaw/agents/main/agent/auth-profiles.json` | Minimal credential file (API keys only — fallback if models.json doesn't have them) |
| `/tmp/openclaw/openclaw-YYYY-MM-DD.log` | Runtime logs (lane errors, provider calls, model fallback decisions) |
| `~/.openclaw/plugin-runtime-deps/` | Cached plugin dependencies (clearing this forces a 1-3 min reinstall on next start) |

## Config File Examples

### openclaw.json (gateway + agent defaults)

```json
{
  "gateway": {
    "port": 18789,
    "bind": "lan",
    "auth": { "mode": "token", "token": "<secret>" }
  },
  "agents": {
    "defaults": { "model": { "primary": "my-provider/gpt-4o" } }
  },
  "plugins": {
    "entries": {
      "openai": { "enabled": true },
      "openrouter": { "enabled": true }
    }
  },
  "providers": {
    "openai": { "apiKey": "sk-..." }
  }
}
```

### models.json (per-agent provider config)

```json
{
  "providers": {
    "my-provider": {
      "apiKey": "...",
      "baseUrl": "https://api.example.com/v1",
      "api": "openai-completions",
      "models": [
        {
          "id": "model-id",
          "name": "Display Name",
          "api": "openai-completions",
          "input": ["text"],
          "cost": { "input": 0, "output": 0 },
          "contextWindow": 16000,
          "maxTokens": 4096
        }
      ]
    }
  }
}
```

The API key can be set in either `models.json` (per-provider) or `openclaw.json` (top-level providers block). `models.json` takes precedence.

## Common Log Patterns

```json
// Agent task failed — API key issue
lane task error: lane=session:agent:main:main
  error="Error: No API key found for provider \"openai\""

// Model fallback — shows exact provider, model, HTTP status
model_fallback_decision:
  candidateProvider="openai", reason="auth", status=401

// Responses API incompatibility (Gemini etc.)
unexpected status 401:
  url: https://api.openai.com/v1/responses
  → Provider only supports /v1/chat/completions, not /v1/responses

// Gateway startup sequence
"http server listening (N plugins: acpx, bonjour, browser, ...)"
"startup model warmup timed out after 5000ms"  ← expected if no LLM configured
"gateway ready"

// Provider connection errors
rawErrorPreview="401 Incorrect API key provided"
rawErrorPreview="unexpected status 401 Unauthorized: Missing bearer"
rawErrorPreview="error code: 1010"  ← Cerebras access denied
rawErrorPreview="429 You exceeded your current quota"  ← Gemini rate limit
```

## Agent Auth Profile Format

For `auth-profiles.json` (legacy/minimal approach):

```json
{
  "openai": {
    "apiKey": "sk-...",
    "baseURL": "https://api.openai.com/v1"
  }
}
```

## One-Liner Diagnosis

```bash
# Shows: port, PID, health status, and agent readiness
echo "Port: $(ss -tlnp | grep 18789 | awk '{print $4}')"
echo "PID: $(pgrep -f 'openclaw.*dist/index.js')"
echo "Health: $(curl -s -o /dev/null -w '%{http_code}' http://localhost:18789/health)"
echo "Agent: $(openclaw agent --local -m ping --json 2>/dev/null | python3 -c 'import sys,json; d=json.load(sys.stdin); print(d.get(\"ok\", \"⚠️ no json\"))' 2>/dev/null || echo '⚠️ not configured')"
```

## Provider Key Testing

Before configuring OpenClaw, test a key against the provider's API directly:

| Provider | Test Endpoint | Header |
|----------|-------------|--------|
| OpenAI | `GET https://api.openai.com/v1/models` | `Bearer sk-...` |
| OpenRouter | `GET https://openrouter.ai/api/v1/models` | `Bearer sk-...` |
| Gemini | `GET https://generativelanguage.googleapis.com/v1beta/models?key=KEY` | query param |
| Cerebras (direct) | `POST https://api.cerebras.ai/v1/chat/completions` | `Bearer csk-...` |
| OpenCode gateway | `POST https://opencode.ai/zen/go/v1/chat/completions` | `Bearer csk-...` |

**Cerebras note:** `csk-` keys often return `403 error code 1010` from `api.cerebras.ai` but may work through `opencode.ai/zen/go/v1` instead.
