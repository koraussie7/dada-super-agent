# Hermes Provider Management

Diagnose, test, and configure LLM providers and API keys.

## Provider Configuration Structure
Key config lives in `~/.hermes/config.yaml`:
```yaml
model:
  provider: opencode-go
  api_key_env: OPENCODE_API_KEY      # Never hardcode keys!
providers:
  fallback-provider:
    api_key_env: FALLBACK_KEY
fallback_providers:
  - fallback-provider
```

## Diagnosing Provider Failures
1. `grep -A 5 "provider:" ~/.hermes/config.yaml`
2. `env | grep -iE "opencode|cerebras|openrouter"`
3. Test endpoints directly:
   ```bash
   curl -s https://provider-url/v1/chat/completions \
     -H "Authorization: Bearer $API_KEY" \
     -H "Content-Type: application/json" \
     -d '{"model":"m","messages":[{"role":"user","content":"hi"}],"max_tokens":5}'
   ```

## API Key Format Detection
| Prefix | Provider |
|--------|----------|
| `sk-or-...` | OpenRouter |
| `csk-...` | Cerebras (NOT OpenCode Zen) |
| `sk-...` | OpenAI-compatible |

**Common trap:** A `csk-...` key stored in OpenCode provider config. Models list works (any key), chat completions fail with 401.

## Key Rotation (Multi-Account)
```yaml
providers:
  opencode-zen-2:
    api_key_env: OPENCODE_API_KEY_2
    api: https://opencode.ai/zen/go/v1
fallback_providers:
  - opencode-zen-2
```

## Persistent Config Locations
| Location | Scope |
|----------|-------|
| `~/.hermes/config.yaml` | Hermes Agent |
| `~/.bashrc` | Shell sessions |
| `/etc/environment` | System-wide |
| `~/.hermes/.env` | Gateway daemon |

## Pitfalls
- Never hardcode API keys in config.yaml — always use `api_key_env:`
- Models endpoint may succeed with invalid keys; always test chat completions
- Don't confuse Cerebras (`csk-`) with OpenCode Zen (`sk-`) keys
- Gateway restart required after config changes
