# Config Inspection — June 2026 Session

## Host Hermes API Configuration (as of June 16, 2026)

### Main Model
| Field | Value |
|-------|-------|
| Provider | `opencode-go` |
| Model | `deepseek-v4-flash-free` |
| Base URL | `https://opencode.ai/zen/v1` |
| API Key Env | `OPENCODE_API_KEY` |
| API Mode | `chat_completions` |

### Credential Pool Strategy
```yaml
credential_pool_strategies:
  gemini: fill_first
  opencode-go: fill_first
  openrouter: fill_first
```

### Fallback Chain (in order)
1. `opencode-zen-2` — deepseek-v4-flash-free / gemini-3-flash / gpt-5-nano
2. `opencode-zen-3` — gpt-5-nano / deepseek-v4-flash-free / gemini-3-flash
3. `cerebras` — llama3.1-8b / gpt-oss-120b / qwen-3-235b / zai-glm-4.7

### Fallback Model (ultimate fallback)
- Provider: `google`
- Model: `gemini-2.5-flash`

### Additional Providers
| Provider | URL | Default Model |
|----------|-----|---------------|
| LocalAI | http://127.0.0.1:8081 | gemma-4-e4b-it |
| Ollama (launch) | http://127.0.0.1:11434 | qwen2.5:1.5b |
| xAI (Grok) | (commented out — paid) | grok-4.20-reasoning |

### Custom Providers (with API keys in config)
| Name | Base URL | Model | Key Status |
|------|----------|-------|------------|
| Local (127.0.0.1:8081) | http://127.0.0.1:8081/v1 | minicpm-v-2.6 | No key (local) |
| Api.cerebras.ai | https://api.cerebras.ai/v1 | llama3.1-8b | **Inline key** — should be moved to .env |

### Auxiliary Vision Provider
- Model: `gemini-2.5-flash`
- Base URL: Google Gemini OpenAI-compatible endpoint
- API Key: **Inline in config.yaml** — AIzaSy... pattern

### Gateway Process
- PID: 102128
- Path: `/root/.hermes/hermes-agent/venv/bin/python -m hermes_cli.main gateway run`
- State: running (started June 15)
- Platforms: telegram (connected), api_server (connected)

### Gateway State File
```json
{"pid":102128,"kind":"hermes-gateway","gateway_state":"running","platforms":{"telegram":{"state":"connected"},"api_server":{"state":"connected"}}}
```

### Security Issues Found
1. **Cerebras API key** exposed in `custom_providers` section of config.yaml
2. **Google Vision API key** exposed in `auxiliary.vision.api_key` field
3. Both keys should be moved to `~/.hermes/.env` and referenced via env var

### Session vs Host Config Mismatch
- **Host config.yaml default**: provider=`opencode-go`, model=`deepseek-v4-flash-free`
- **This session**: provider=`opencode-zen`, model=`big-pickle`
- The mismatch means the session is using a different provider/model than the gateway's configured default
