# OpenAI-Compatible Provider Reference

## OpenCode Zen API

| Field | Value |
|-------|-------|
| **Base URL** | `https://opencode.ai/zen/go/v1` |
| **API Format** | OpenAI-compatible (`/v1/chat/completions`) |
| **Key Prefix** | `sk-` (same format as OpenAI) |
| **Homepage** | https://opencode.ai/zen |
| **Cost** | deepseek-v4-flash is **free** (cost: 0) for a limited time |

### Available Models (Free)

| Model ID | Cost | Notes |
|----------|------|-------|
| `deepseek-v4-flash` | **Free** (cost: 0) | Default reasoning model |
| `deepseek-v4-pro` | Paid | Full reasoning |
| `kimi-k2.6` | Paid | Alternative reasoning |
| `minimax-m2.7` | Paid | Alternative |

### Hermes Agent Config

Use `api_key_env:` (not hardcoded `api_key:`) so the key stays in the environment:

```yaml
model:
  default: deepseek-v4-flash
  provider: opencode-go
  base_url: https://opencode.ai/zen/go/v1
  api_key_env: OPENCODE_API_KEY
  api_mode: chat_completions
```

### Key Rotation / Fallback

Set up multiple keys as fallback providers to avoid rate-limit outages:

```yaml
# In providers section:
opencode-zen-2:
  api_key_env: OPENCODE_API_KEY_2
  api: https://opencode.ai/zen/go/v1
  default_model: deepseek-v4-flash
  models:
  - deepseek-v4-flash
  - deepseek-v4-pro
  name: OpenCode Zen 2

# In fallback_providers:
fallback_providers:
- opencode-zen-2
- cerebras
```

Failover chain: KEY 1 → KEY 2 → Cerebras.

### OpenClaw Config

OpenClaw can use the same API key. Add the provider in openclaw.json:

```json
{
  "agents": {
    "defaults": {
      "model": { "primary": "opencode-zen/deepseek-v4-flash" },
      "models": { "opencode-zen/deepseek-v4-flash": {} }
    }
  },
  "channels": {
    "telegram": {
      "enabled": true,
      "botToken": "<telegram-bot-token>"
    }
  },
  "models": {
    "providers": {
      "opencode-zen": {
        "api": "openai-completions",
        "baseUrl": "https://opencode.ai/zen/go/v1",
        "apiKey": "<your-sk-api-key>",
        "models": [
          { "id": "deepseek-v4-flash", "name": "DeepSeek V4 Flash" }
        ]
      }
    }
  }
}
```

### Telegram Setup (OpenClaw)

```bash
openclaw channels add --channel telegram --token "<bot-token>"
```

The bot runs in polling mode (no webhook needed). Restart the gateway after config changes:
```bash
kill $(ps aux | grep "openclaw/dist/index.js" | grep -v grep | awk '{print $2}')
node /usr/lib/node_modules/openclaw/dist/index.js &
```

### Model List Endpoint

```bash
curl -s $BASE_URL/v1/models -H "Authorization: Bearer $API_KEY"
```

### Key Prefix Note

- `sk-` prefix → OpenCode Zen (free deepseek-v4-flash)
- `csk-` prefix → Cerebras (paid, different account)

Before today (2026-05-20) the Hermes config was using a `csk-` key for the `opencode-go` provider, which returned 401 on chat completions. The fix was switching to `api_key_env: OPENCODE_API_KEY` which points to the `sk-` key.

---

## Cerebras API

| Field | Value |
|-------|-------|
| **Base URL** | `https://api.cerebras.ai/v1` |
| **API Format** | OpenAI-compatible (`/v1/chat/completions`) |
| **Key Prefix** | `csk-` |
| **Homepage** | https://api.cerebras.ai |

### Available Models

| Model ID | Type | Notes |
|----------|------|-------|
| `llama3.1-8b` | Instruction | Good for testing, returns content |
| `gpt-oss-120b` | Reasoning | Returns `reasoning` field, not `content` |
| `zai-glm-4.7` | Chat | OpenAI-compatible |
| `qwen-3-235b-a22b-instruct-2507` | Chat | Large instruction model |

### Config Example (.mythos.yml)

```yaml
provider: openai
baseURL: https://api.cerebras.ai/v1
model: llama3.1-8b
apiKey: csk-vntph9k2emycn85wfh4dkwh2hhdf54nr86vhtwjkp82d3rdn
```

### Env Vars (for mythos-agent)

- `MYTHOS_API_KEY` — API key (overrides file config)
- `MYTHOS_BASE_URL` — Base URL override
- `ANTHROPIC_API_KEY` — Fallback if MYTHOS_API_KEY and SPHINX_API_KEY are not set
- Provider must be set to `openai` in config (not `anthropic`)

### Mythos-Agent AIFixer Patch

The `AIFixer` class in `/usr/lib/node_modules/mythos-agent/dist/agent/fixer.js`:

**Problem:** Constructor hardcodes Anthropic SDK without baseURL support, and `catch {}` silently swallows errors.

**Fix applied:**
1. Added `baseURL` passthrough to client constructor opts
2. Added provider detection: `config.provider === "anthropic"` → Anthropic SDK, else OpenAI SDK
3. Added `reasoning` field fallback for reasoning models
4. Replaced bare `catch {}` with `catch (e) { console.error("...", e.message); }`
5. Installed `openai` npm package alongside `@anthropic-ai/sdk`

### Model List Endpoint

```bash
curl -s $BASE_URL/v1/models -H "Authorization: Bearer $API_KEY"
```
