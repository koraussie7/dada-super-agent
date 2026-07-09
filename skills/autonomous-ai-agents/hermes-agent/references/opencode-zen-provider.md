# OpenCode Zen Provider Troubleshooting

## Symptom: 401 on chat completions, 200 on models list

The OpenCode Zen `/v1/models` endpoint returns 200 even with an invalid key, but `/v1/chat/completions` returns 401.

## Root Cause: Wrong Key Format

The config had a **Cerebras API key** (`csk-...`) for the `opencode-go` provider instead of an **OpenCode Zen API key**.

## Key Discovery

The server may already have a valid key in the environment or in dotfiles:

```bash
# Check all env vars
env | grep -i opencode
env | grep -i cerebras

# Check shell configs
grep -r "OPENCODE_API_KEY" /root/.bashrc /etc/environment /root/.profile

# Check opencode CLI provider list (alternative discovery)
opencode providers list
```

## Fix Steps

1. Find the valid key from env (e.g. `OPENCODE_API_KEY`)
2. Update config from `api_key` to `api_key_env`:

```yaml
# ~/.hermes/config.yaml
model:
  provider: opencode-go
  base_url: https://opencode.ai/zen/go/v1
  api_key_env: OPENCODE_API_KEY   # ← key points to env var, not a hardcoded value
  api_mode: chat_completions
```

3. Verify:
```bash
curl -s -w "\nHTTP:%{http_code}\n" https://opencode.ai/zen/go/v1/chat/completions \
  -H "Authorization: Bearer $OPENCODE_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"model":"deepseek-v4-flash","messages":[{"role":"user","content":"hi"}],"max_tokens":5}'
```

## Two-Account Rate-Limit Rotation

When one OpenCode Zen account gets rate-limited from heavy usage, set up automatic fallback:

1. Add a second provider entry in `providers:` section:
```yaml
providers:
  opencode-zen-2:
    api_key_env: OPENCODE_API_KEY_2
    api: https://opencode.ai/zen/go/v1
    default_model: deepseek-v4-flash
```

2. Add to `fallback_providers:` (before generic fallbacks like Cerebras):
```yaml
fallback_providers:
- opencode-zen-2
- cerebras
```

3. Store the second key:
```bash
# In .bashrc
echo 'export OPENCODE_API_KEY_2="sk-..."' >> /root/.bashrc

# In /etc/environment (system-wide)
# Just add the line: OPENCODE_API_KEY_2=sk-...

# In Hermes .env
# Add to ~/.hermes/.env: OPENCODE_API_KEY_2=sk-...
```

4. Restart gateway: `hermes gateway restart`

## DeepSeek V4 Flash is Free on OpenCode Zen

As of May 2026, `deepseek-v4-flash` is listed as **free** (cost: 0) on OpenCode Zen for a limited time. The JSON response includes `"cost": "0"`.

## Env Var Persistence

- `.bashrc` → available for interactive shells
- `/etc/environment` → system-wide, picked up by systemd services
- `~/.hermes/.env` → Hermes-specific (but may be protected from editing by `patch`)

If the `.env` file is protected, use `export` in shell configs or add to `/etc/environment`.
