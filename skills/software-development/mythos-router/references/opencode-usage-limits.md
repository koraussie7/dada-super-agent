# OpenCode API Usage Limits

## Current Key Status (as of June 2026)

**Primary Key:** `sk-LYWTRexX6XOAXa8GZTdiXWgYfzcVO2GpguDl7WXUhgy4c6p4zcqs6YcPxiVTOXaV`  
**Second Key:** `OPENCODE_API_KEY_2` in ~/.bashrc

Both keys share a **Google Go workspace** (`wrk_01KPV4T7ABCKJG7SKTN1PK8C9C`) with a **weekly usage limit**.

## Rate-Limit Error Signature

```json
{
  "type": "error",
  "error": {
    "type": "GoUsageLimitError",
    "message": "Weekly usage limit reached. Resets in 1 day. To continue using this model now, enable usage from your available balance: https://opencode.ai/workspace/wrk_01KPV4T7ABCKJG7SKTN1PK8C9C/go"
  },
  "metadata": {
    "workspace": "wrk_01KPV4T7ABCKJG7SKTN1PK8C9C",
    "limitName": "weekly"
  }
}
```

## Detection

Before debugging mythos-router config, test the key directly:

```bash
curl -s https://opencode.ai/zen/go/v1/chat/completions \
  -H "Authorization: Bearer sk-LYWTR..." \
  -H "Content-Type: application/json" \
  -d '{"model":"deepseek-v4-flash","messages":[{"role":"user","content":"hi"}],"max_tokens":10}'
```

### Response Interpretations

| Response | Meaning |
|----------|---------|
| HTTP 200 with content | Key valid, model responding |
| `GoUsageLimitError` | Weekly quota exhausted — wait 1d or enable paid balance |
| `Incorrect API key` | Key invalid/expired — check for truncation or copy issues |

## Workspace Management

OpenCode workspace: https://opencode.ai/workspace/wrk_01KPV4T7ABCKJG7SKTN1PK8C9C/go

Options when weekly limit is hit:
1. **Wait** — resets automatically in ~1 day
2. **Enable paid balance** — top up at workspace page to continue immediately
3. **Use fallback model** — different models may share different quota pools (untested)

## mythos-router Provider Health

When mythos-router says `[orchestrator] All providers exhausted`, run:

```bash
OPENAI_API_KEY="..." MYTHOS_OPENAI_BASE_URL="..." MYTHOS_OPENAI_MODEL="..." mythos providers
```

Check for:
- `flash` / `pro` / `openai` provider status
- Recent failures — `server_error` with 401 (bad key) vs `rate_limit` with 429 (quota)
