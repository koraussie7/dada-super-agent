# Hermes Provider Fallback Configuration

Configure fallback chains for reliability when primary provider fails.

## Architecture
```
Primary → Fallback 1 (different key) → Fallback 2 (different provider)
```

## Step-by-Step Setup

### 1. Store Keys in Environment Variables
```bash
export OPENCODE_API_KEY="sk-primary-key"
export OPENCODE_API_KEY_2="sk-secondary-key"
```

### 2. Configure Primary + Fallbacks
```yaml
model:
  default: deepseek-v4-flash
  provider: opencode-go
  api_key_env: OPENCODE_API_KEY

providers:
  opencode-zen-2:
    api_key_env: OPENCODE_API_KEY_2
    api: https://opencode.ai/zen/go/v1
  google:
    api_key_env: GOOGLE_API_KEY
    api: https://generativelanguage.googleapis.com/v1beta/openai

fallback_providers:
  - opencode-zen-2
  - google
```

### 3. Test Provider Connectivity
```bash
# Models list (works with wrong key on some providers)
curl -s https://opencode.ai/zen/go/v1/models -H "Authorization: Bearer $KEY"

# Chat completions (real auth check)
curl -s -w "\nHTTP:%{http_code}\n" https://opencode.ai/zen/go/v1/chat/completions \
  -H "Authorization: Bearer $KEY" -H "Content-Type: application/json" \
  -d '{"model":"deepseek-v4-flash","messages":[{"role":"user","content":"hi"}],"max_tokens":5}'
```

## Google Gemini (Free Tier Fallback)
- Free tier: 60 req/min for Gemini 2.0 Flash
- Key from https://aistudio.google.com/
- Does NOT support OpenAI Responses API (only Chat Completions)
- Add as fallback for zero-cost redundancy

## Pitfalls
- 401 ≠ always invalid key — some providers return 401 for rate limiting
- Fallback only fires on provider errors, not model-level errors
- Gateway restart needed after config changes
- Duplicate env vars in /etc/environment — last value wins
