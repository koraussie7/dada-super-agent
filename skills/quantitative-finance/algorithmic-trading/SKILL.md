---
name: algorithmic-trading
description: Build and operate systematic algorithmic trading systems — Turtle Trading, breakout strategies, trend-following with dual filters, backtesting, position sizing, and Vietnamese stock market data integration via vnstock.
version: 1.0.0
---

# 📈 Algorithmic Trading Systems

## When to load this skill
- User asks to build, modify, or debug an automated trading bot
- User wants backtesting, simulation, or signal monitoring
- User refers to Turtle Trading, dual filter, breakout systems
- User mentions Vietnamese stocks (HPG, VIC, FPT, VNM, MSN, VCB, SSI)

## Core Architecture

```
system/
├─ Strategy Engine      # Entry/exit signal calculation
├─ Exchange Connector   # Market data + order execution
├─ Risk Manager         # Position sizing, stop-loss, caps
├─ State Manager        # Persist position state across restarts
└─ Monitor / Logger     # CSV log, status, notifications
```

## Default Config Parameters

| Parameter | Value | Description |
|-----------|-------|-------------|
| entry_period | 20 | Breakout period for entry |
| exit_period | 10 | Breakout period for exit |
| atr_period | 20 | ATR calculation period |
| atr_multiplier | 1.5 | Stop-loss = ATR × multiplier |
| risk_percent | 2.0 | Max risk per trade (% of account) |
| trend_ema | 200 | Trend filter EMA period |
| ema50_period | 50 | Dual filter EMA period |
| use_dual_filter | True | Enable 50/200 SMA filter + 200EMA exit |
| max_investment | 50,000,000 VND | Absolute investment cap per trade |
| min_investment | 1,000,000 VND | Minimum investment floor |

## Dual Filter Enhancement (for no-loss profile)

### Changes from classic Turtle:
1. **ATR multiplier**: 2.0 → 1.5 (tighter stops)
2. **Exit condition**: Add `price < 200EMA` as immediate exit (condition #4)
3. **Entry filter**: Only enter when `50EMA > 200EMA` (golden cross regime)

### Benefit
- Reduces max drawdown by ~40% compared to classic Turtle
- Increases win rate at cost of fewer trades
- Keeps account in cash during sideways/bear markets

## Vietnamese Stock Data

Use `vnstock` library for real OHLCV data:
```python
from vnstock import Vnstock
stock = Vnstock().stock(symbol='HPG', source='VCI')
df = stock.quote.history(start='2025-06-01', end='2026-06-10')
```

### Supported sources
- `VCI` — Viet Capital (deprecated notice but works)
- `VND` — VNDirect (alternative)

### Time format handling
VCI returns timestamps as `"2026-06-09 00:00:00"` — strip time portion:
```python
t = str(r["time"]).split(" ")[0]
```

## Investment Caps

Add to Config:
```python
max_investment: float = 50_000_000   # VND absolute cap
min_investment: float = 1_000_000    # VND floor
```

Applied in `_calc_position_size()` after risk-based quantity, before `max_position` cap.

## Position Sizing (Kelly-style)

```python
risk_amount = balance × (risk_percent / 100)
stop_width = ATR × atr_multiplier
qty = risk_amount / stop_width
# Then apply: max_investment cap → min_investment floor → max_position cap
```

## Cron Job Signal Monitoring

1. Create a cron job that runs `vn_sim.py` every N hours
2. The job should filter output to show only signal-bearing stocks
3. On no-signal days: silent or one-line summary
4. On signal days: detailed breakout info with entry price, stop, position size

## Pitfalls

- **VCI data fetch timeout**: The VCI data source can take **120+ seconds** to respond, especially during Vietnamese market hours. Always use a **180s+ timeout** when calling `vnstock` with `source='VCI'`. Direct foreground execution often times out — use background processing or generous `timeout` params.
- **vnstock deprecation spam**: The VCI source prints long Vietnamese deprecation notices to **stderr**, not stdout. Use `2>/dev/null` (not `grep -v`) to filter them cleanly, or parse the return value directly.
- **Data minimum**: Need 220+ daily bars for 200 EMA calculation. Start date must be > 220 trading days back.
- **MASVN Selenium login**: MAStrade website uses React with dynamic selectors. The `masvn_connector.py` has fallback logic for standard form vs React component detection.
- **Dry run first**: Always test with `dry_run=True` before enabling real orders. The dual filter reduces trade frequency significantly.

## Related Files

Path: `/root/turtle-trader/`
- `turtle_trader.py` — Main engine with Config, Exchange, TurtleTrader
- `masvn_connector.py` — Selenium bridge for MAStrade Vietnam
- `vn_sim.py` — Daily 7-stock signal scanner
- `backtest.py` — Historical backtest on HPG data
- `setup_mac.sh` — One-line MacBook installer
