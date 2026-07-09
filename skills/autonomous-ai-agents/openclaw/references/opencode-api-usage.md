# OpenCode API Usage & Limits

OpenClaw uses the `opencode-go` provider configured in `~/.openclaw/openclaw.json` (`model.primary: "opencode-go/deepseek-v4-flash"`). The actual API key is stored in `~/.openclaw/agents/main/agent/models.json` under the `opencode-go` provider's `apiKey` field.

## Checking Usage

OpenCode provides a usage dashboard where you can view daily token consumption:

**Dashboard URL patterns:**
- `https://opencode.ai/console/usage` (web dashboard)
- `https://api.opencode.ai/v1/usage` (API endpoint, if available)

## Rate Limits

As of May 2026, OpenCode's free tier does not publish hard rate limits. Observed behavior:
- The API responds normally under sustained conversations (tested at ~124M tokens/day)
- No HTTP 429 (rate limit) responses observed
- The API key format is `sk-h6pd...` or `csk-...` depending on the account type

## Daily Token Volumes

Typical daily usage (based on observed data):
- Light usage (occasional queries): ~500K-1M tokens/day
- Heavy usage (Hermes Agent conversation sessions): ~50M-150M tokens/day
- Token composition is predominantly **Cache** tokens (60-90%), with smaller Input and Output portions

## Diagnosis Commands

```bash
# Test API key validity
KEY=$(python3 -c "import json; d=json.load(open('/root/.openclaw/agents/main/agent/models.json')); print([p for p in d.get('providers',{}).values() if 'opencode' in str(p)][0]['apiKey'])")
curl -s --connect-timeout 5 --max-time 15 "https://api.opencode.ai/v1/models" -H "Authorization: Bearer $KEY" | head -3

# Test chat completion (what the agent actually uses)
curl -s --connect-timeout 5 --max-time 30 -X POST "https://api.opencode.ai/v1/chat/completions" \
  -H "Authorization: Bearer $KEY" \
  -H "Content-Type: application/json" \
  -d '{"model":"deepseek-v4-flash","messages":[{"role":"user","content":"hi"}],"max_tokens":10}'

# Check gateway token usage for recent sessions
openclaw status  # Shows token usage per session in the Sessions table
```

## When User Asks About Limits

If the user asks "API limit가 여유있어?" (is there enough API limit?):
1. Test the API key directly via curl (both models and chat endpoints)
2. Check gateway logs for 429/rate-limit errors: `grep -i "429\|rate.limit\|too.many" /tmp/openclaw/openclaw-*.log`
3. If no rate limit errors and the chat endpoint responds, the API is not being throttled
4. Note that TikTok downloads use the separate tikwm.com API, NOT the OpenCode API key
