# OpenCode Go API Diagnostics

When the Hermes `opencode-go` provider stops working, the API often gives a **misleading** signal: the models list endpoint works fine (HTTP 200) while chat completions fail (HTTP 401). This reference explains how to diagnose the issue.

## Key Diagnostic Observation

**Models endpoint always returns 200** — even with expired or invalid API keys. It is NOT a reliable health check.

```bash
# This will return 200 even if the key is broken
curl -s -o /dev/null -w "HTTP %{http_code}" \
  https://opencode.ai/zen/go/v1/models \
  -H "Authorization: Bearer $OPENCODE_GO_API_KEY"
```

**Chat completions endpoint** returns the real status:

```bash
curl -s -w "\n\nHTTP_CODE:%{http_code}\n" \
  https://opencode.ai/zen/go/v1/chat/completions \
  -H "Authorization: Bearer $OPENCODE_GO_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"model":"deepseek-v4-flash","messages":[{"role":"user","content":"ping"}],"max_tokens":1}'
```

### Expected Responses

| HTTP Code | Body | Meaning |
|-----------|------|---------|
| **200** | JSON with choices | Key is valid and working |
| **401** | `{"type":"error","error":{"type":"AuthError","message":"Invalid API key."}}` | Key expired, out of credits, or revoked |
| **429** | Rate limit body | Too many requests — back off |
| **5xx** | Server error | OpenCode Go backend issue |

## Root Cause Analysis

A 401 on chat completions (while models list returns 200) usually means:

1. **Wrong provider key** — The configured API key may be a **Cerebras API key** (`csk-` prefix) rather than an OpenCode Zen key. Cerebras keys work at `api.cerebras.ai/v1` but return 401 at `opencode.ai/zen/go/v1/chat/completions`. The models list endpoint is lenient and returns 200 even with a wrong-key-type. **Quick check:** test the same key against `https://api.cerebras.ai/v1/chat/completions` — if it works there, the key is a Cerebras key, not an OpenCode Zen key. Resolution: sign in at https://opencode.ai/zen with GitHub/Google and generate a proper Zen API key.
2. **Billing/quota exhausted** — The API key format is recognized but the account has run out of credits. The $10/mo OpenCode Go subscription has per-model request limits (see `references/opencode-go-models.md`).
3. **Key revoked** — Manually invalidated in the OpenCode dashboard.
4. **Subscription expired** — Monthly subscription needs renewal.

In this environment, the primary cause was **worker cron jobs consuming the entire monthly quota** (845 sessions across cron jobs generating ~100M tokens in 2 days). Note that **DeepSeek V4 Flash is FREE on OpenCode Zen** (limited-time offer), so a 401 on that model specifically indicates a key-auth issue, not quota exhaustion — reinforcing cause #1 (wrong provider key) as the most likely diagnosis when deepseek-v4-flash fails.

## Key Type Identification

| Key prefix | Provider | Works at |
|-----------|----------|----------|
| `csk-...` | Cerebras | `api.cerebras.ai/v1` |
| `sk-...` | OpenCode Zen / OpenAI-compatible | `opencode.ai/zen/go/v1` |

If you see a `csk-` key configured for the `opencode-go` provider, it is almost certainly the wrong key type. Replace it with an `sk-` key generated from the OpenCode Zen dashboard.

## Common Pitfall: Hardcoded API Key vs Environment Variable

**Do NOT hardcode the API key** in `config.yaml`. Use `api_key_env:` instead:

```yaml
# ❌ BAD — hardcoded key, hard to rotate, easily wrong
api_key: csk-dm666k8pcynxxtwtp4vjkrrny6dchdwwnnxwwefpx8fve4nm

# ✅ GOOD — references env var, easy to update
api_key_env: OPENCODE_API_KEY
```

Why it matters: The key hardcoded in config might be a Cerebras key (`csk-`) while the actual OpenCode Zen key lives in a different environment variable. Switching to `api_key_env` ensures the correct key is always used and makes key rotation trivial (just update the env var).

## Multi-Key Rotation Pattern

When you have **two OpenCode Zen accounts** (e.g., for rate-limit redundancy), set up a fallback provider chain so the system automatically switches keys when one gets rate-limited:

### Step 1 — Expose both keys

Ensure both keys are available as environment variables:

```bash
# In ~/.bashrc or ~/.hermes/.env
export OPENCODE_API_KEY="sk-xxxx...key1"
export OPENCODE_API_KEY_2="sk-yyyy...key2"
```

### Step 2 — Configure in `~/.hermes/config.yaml`

```yaml
model:
  default: deepseek-v4-flash
  provider: opencode-go
  base_url: https://opencode.ai/zen/go/v1
  api_key_env: OPENCODE_API_KEY
  api_mode: chat_completions

providers:
  opencode-zen-2:
    api_key_env: OPENCODE_API_KEY_2
    api: https://opencode.ai/zen/go/v1
    default_model: deepseek-v4-flash
    models:
      - deepseek-v4-flash
      - deepseek-v4-pro
      - kimi-k2.6
      - minimax-m2.7
    name: OpenCode Zen 2

fallback_providers:
  - opencode-zen-2
  - cerebras
```

This auto-failover chain: main key 401 → try key 2 → try Cerebras.

### Step 3 — Verify

```bash
# Test main key
curl -s -w "\nHTTP:%{http_code}" https://opencode.ai/zen/go/v1/chat/completions \
  -H "Authorization: Bearer $OPENCODE_API_KEY" \
  -d '{"model":"deepseek-v4-flash","messages":[{"role":"user","content":"hi"}],"max_tokens":1}'

# Test fallback key
curl -s -w "\nHTTP:%{http_code}" https://opencode.ai/zen/go/v1/chat/completions \
  -H "Authorization: Bearer $OPENCODE_API_KEY_2" \
  -d '{"model":"deepseek-v4-flash","messages":[{"role":"user","content":"hi"}],"max_tokens":1}'
```

## Resolution Paths

### 1. Quick fallback — switch provider

If another API key is already configured, switch the default provider:

```bash
hermes config set model.provider deepseek
```

Check which providers have keys:

```bash
grep -E "(api_key|_API_KEY)" ~/.hermes/.env | grep -v "^#" | grep -v "=$"
```

### 2. Renew the OpenCode Go subscription

Visit https://opencode.ai, check subscription status, and renew if needed.

### 3. Add a fallback provider

```yaml
# In ~/.hermes/config.yaml
model:
  provider: opencode-go
  fallback_providers:
    - deepseek
    - openrouter
```

### 4. Reduce worker token consumption

Pause or increase intervals of heavy cron jobs:

```bash
hermes cron pause <job_id>
hermes cron remove <job_id>
```

## Preventive Measures

- Set up `hermes insights --days N` as a weekly check — monitor token burn rate across providers
- Archive or pause worker cron jobs that run more than once per hour if they're not mission-critical
- Consider using a different (cheaper) model for worker cron jobs vs interactive sessions
- Add a budget-aware alert by scheduling a cron job that runs `hermes insights --days 7` daily
- For token-hungry workloads, set up **multi-key rotation** (see above) so rate-limit events are transparent to the user
