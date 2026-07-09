# Token Monitoring Cron Pattern

## When to use

After setting up (or resuming) cron worker jobs that consume LLM tokens, create a monitoring cron job to track usage and detect rate-limit risks.

## How it works

1. Create a cron job that runs `hermes insights --days 1` on schedule
2. The LLM agent analyzes the output and produces a compact summary
3. If tokens exceed a threshold (e.g. 50M/24h), it warns about rate-limit risk
4. Delivered to user via `deliver="origin"`

## Example prompt

```
# 토큰 사용량 모니터링 리포트

Run `hermes insights --days 1` and analyze the token usage.

## Workflow:
1. Run `hermes insights --days 1` to get the last 24h usage
2. Extract: total tokens, sessions, platform breakdown, top models
3. Check if total tokens > 50M (alert threshold)
4. If > 50M, warn about high usage
5. Deliver a clean summary report in the user's language
```

## Schedule recommendation

| Interval | Use case |
|----------|----------|
| `0 1,13 * * *` (twice daily) | Heavy worker load, rate-limit risk |
| `0 7 * * *` (once daily) | Light or infrequent worker usage |
| `every 6h` | During active development |

## Token thresholds

| Daily tokens | Risk level | Action |
|-------------|------------|--------|
| < 10M | 🟢 Low | Normal operation |
| 10M - 50M | 🟡 Medium | Monitor, fine for free/open endpoints |
| 50M - 100M | 🟠 High | Rate-limit risk — reduce worker frequency |
| > 100M | 🔴 Critical | Almost certain API throttling — investigate |

## Platform breakdown

The `--source` filter helps isolate which cron jobs are burning tokens:

```bash
hermes insights --days 1 --source cron
```

## Provider-Specific Token Monitoring

`hermes insights` shows combined usage across all providers. For multi-provider setups (primary + fallback), query the state.db SQLite database directly by `billing_provider`:

```python
import sqlite3
from datetime import datetime, timezone

DB = os.path.expanduser("~/.hermes/state.db")
DAYS = 1
cutoff = datetime.now(timezone.utc).timestamp() - DAYS * 86400

conn = sqlite3.connect(DB)
conn.row_factory = sqlite3.Row
rows = conn.execute(
    "SELECT * FROM sessions WHERE billing_provider = ? AND started_at > ?",
    ("opencode-go", cutoff)  # or "opencode-zen-2"
).fetchall()

total_in = sum(r['input_tokens'] or 0 for r in rows)
total_out = sum(r['output_tokens'] or 0 for r in rows)
```

### Available billing_providers

```sql
SELECT DISTINCT billing_provider FROM sessions;
```

Common values: `opencode-go`, `opencode-zen-2`, `cerebras`, `openrouter`, `gemini`, `custom`.

### Per-provider report template

See `templates/provider-token-report.py` for a complete script that generates separate reports for each provider with model breakdown, platform breakdown, and alert thresholds.

### When to Use Provider-Specific Monitoring

| Scenario | Why |
|----------|-----|
| Primary + fallback provider chain | Track usage on each API key independently |
| Free vs paid model routing | Ensure free model usage doesn't trigger paid-tier alerts |
| Multi-account rotation | Verify accounts are balancing load |
| Cost allocation per provider | Some providers charge, others are free |
