# Hermes Agent & OpenCode Zen Configuration

## OpenCode Zen (Free API Provider)

| Field | Value |
|-------|-------|
| **Base URL** | `https://opencode.ai/zen/go/v1` |
| **Key Prefix** | `sk-` (NOT `csk-` — that's Cerebras) |
| **Free Model** | `deepseek-v4-flash` (cost: 0) |
| **Setup Link** | https://opencode.ai/zen |

### Hermes Config Rule

Use `api_key_env:` (env var reference), never hardcoded `api_key:`:

```yaml
# ✅ Correct
model:
  default: deepseek-v4-flash
  provider: opencode-go
  base_url: https://opencode.ai/zen/go/v1
  api_key_env: OPENCODE_API_KEY
  api_mode: chat_completions

# ❌ Wrong — hardcoded key, no env var fallback
model:
  api_key: csk-xxx...  # This was a Cerebras key, returns 401
```

### Key failover

Prevents rate-limit outages. Defined in `~/.hermes/config.yaml`:

```yaml
# Second provider with backup key
opencode-zen-2:
  api_key_env: OPENCODE_API_KEY_2
  api: https://opencode.ai/zen/go/v1
  default_model: deepseek-v4-flash

# Fallback chain
fallback_providers:
- opencode-zen-2
- cerebras
```

The chain: KEY 1 → KEY 2 → Cerebras.

## Current Keys (DADA-AI)

| Env Var | Value (prefix) | Type |
|---------|---------------|------|
| `OPENCODE_API_KEY` | `sk-LYWTRexX...` | OpenCode Zen (free) — main |
| `OPENCODE_API_KEY_2` | `sk-h6pdD1Ne...` | OpenCode Zen (free) — fallback |
| `CEREBRAS_API_KEY` | `csk-dm666k8p...` | Cerebras (paid) — final fallback |

## OpenClaw Gateway

Runs on privseai (port 18789) with Telegram bot `@Ooopencode_bot`. Shares the same OpenCode Zen key.

```json
{
  "agents": {
    "defaults": {
      "model": { "primary": "opencode-zen/deepseek-v4-flash" }
    }
  },
  "channels": {
    "telegram": {
      "enabled": true,
      "botToken": "8790279738:AAEL..."
    }
  },
  "models": {
    "providers": {
      "opencode-zen": {
        "api": "openai-completions",
        "baseUrl": "https://opencode.ai/zen/go/v1",
        "apiKey": "sk-LYWTR..."
      }
    }
  }
}
```

Restart after config changes:
```bash
kill $(ps aux | grep "openclaw/dist/index.js" | grep -v grep | awk '{print $2}')
sleep 2
node /usr/lib/node_modules/openclaw/dist/index.js &
```

## History

- **2026-05-19**: Workers consumed ~100M tokens, OpenCode Zen API got rate-limited (returned 401)
- **2026-05-20**: Discovered the config was using a Cerebras `csk-` key instead of the OpenCode Zen `sk-` key. Switched to `api_key_env: OPENCODE_API_KEY` and set up key failover.
