# Trading Signal Cron Bots — Pattern Reference

## Architecture
Three cron-based trading signal bots were created in this session:

| Bot | Schedule | Data Source | Key Logic |
|-----|----------|-------------|-----------|
| Turtle Dual Filter (VN stocks) | Every 4h | vnstock (VCI) | 20-day breakout + 50/200 EMA + ATR×1.5 |
| Kimchi Premium | Every 30min | Binance + Upbit + FX | Pre-positioning arbitrage |
| FX Hybrid Matrix | Every 1h | exchangerate-api | 5-strategy weighted scoring |

## Cron Job Template

```bash
# Create via Hermes cronjob tool
cronjob action=create \
  schedule="every 4h" \
  name="Bot Name" \
  prompt="Run /path/to/script.py and analyze results..."
```

## Signal Delivery
- All bots deliver to `origin` (current chat)
- Silent when no signal (flat/cash/no entry)
- Detailed alert only when signal triggers

## Key Design Rules
1. Always use `dry_run=True` for first deployment
2. Prefer simple scripts over complex cron prompts
3. Silent delivery when no signal = no spam
4. Check prev state to avoid duplicate alerts
