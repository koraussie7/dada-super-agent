---
name: auto-trading-system
description: Build and deploy algorithmic trading bots. Strategy extraction from video/content → Python implementation → brokerage integration (MASVN) → cross-device monitoring. Turtle Trading focus.
domain: trading
tags: [turtle-trading, algorithmic-trading, masvn, auto-trader, strategy-implementation]
keywords: [turtle trading, algorithmic trading, auto-trader, masvn, mirae asset, Richard Dennis, ATR, position sizing, strategy implementation]
---

# Auto-Trading System

Build and deploy algorithmic trading bots. Covers strategy extraction from video/content, Python implementation, brokerage integration, and cross-device monitoring.

## Strategy-to-Code Pipeline

1. **Extract rules** from strategy content (YouTube, blog, paper)
   - Entry conditions (what triggers a trade)
   - Exit/Take-profit conditions
   - Stop-loss formula
   - Position sizing (risk management)
   - Trend/correlation filters
   - Timeframe

2. **Mathematical formulas**
   - **ATR** (Average True Range): Wilder smoothing of True Range (max of high-low, high-prevClose, low-prevClose)
   - **EMA/SMA**: Standard exponential/simple moving average
   - **Highest High / Lowest Low**: N-period rolling extremes
   - **Position Size**: `(account × risk%) / (ATR × multiplier)`
   - **Stop Loss**: `entryPrice ± (ATR × multiplier)`

3. **Implementation checklist** (see `references/turtle-trading.md`)
   - OHLCV data fetcher
   - Indicator calculator (ATR, EMA, HH/LL)
   - Signal generator (entry/exit logic)
   - Order execution (market/limit/stop)
   - State persistence (JSON file)
   - Trade logging (CSV)
   - Error handling + reconnect logic

4. **Brokerage connector** (see `references/masvn-connector.md`)
   - For brokerages without public API (like MASVN): reverse-engineer web platform API or use Selenium
   - Always have mock/simulation mode as default
   - Test with mock mode before real money

5. **Cross-device monitoring**
   - Server hosts: download server (HTTP file serving) + log receiver (POST endpoint)
   - Local machine runs the trading script
   - Local script posts trade logs + state to server periodically
   - Agent monitors from server side via status/log endpoints
   - Telegram alerts optional

## Turtle Trading Parameters (Richard Dennis)

| Parameter | Value |
|-----------|-------|
| Entry period (high/low) | 20 candles |
| Exit period | 10 candles |
| ATR period | 20 |
| Stop loss | ATR × 2 |
| Risk per trade | 2% of account |
| Trend filter | 200 EMA |
| Take profit | Trailing: exit when price crosses opposite channel |
| Max investment (VND) | 50,000,000 (configurable, 0=unlimited) |
| Min investment (VND) | 1,000,000 (configurable, 0=unlimited) |

## Investment Amount Caps

Protection against oversized positions when ATR is large. Caps apply AFTER risk-based position sizing.

### Configuration

```python
# In turtle_trader.py Config:
max_investment: float = 50_000_000   # 1회 최대 투자금액 (0=무제한)
min_investment: float = 1_000_000    # 1회 최소 투자금액 (0=무제한)
```

### Sizing Order

```
1. risk_qty = (account × risk%) / (ATR × multiplier)     # Risk-based
2. Clamp to max_investment if exceeded                    # Absolute cap
3. Raise to min_investment if below                       # Absolute floor
4. Clamp by max_position (account %)                      # Portfolio cap
```

### Setting Methods

| Method | Example |
|--------|---------|
| Install prompt | `bash <(curl -s .../setup_mac.sh)` → asks for max investment |
| Env var | `export TURTLE_MAX_INVEST=30000000` |
| Config edit | `Config(max_investment=30_000_000)` |

## Key Principles

1. **Always default to dry_run/mock mode** — never execute real orders without explicit user confirmation
2. **Investment amount caps** — always set a `max_investment` absolute cap (e.g. 50M VND) in addition to risk% sizing. This protects against large ATR values producing oversized positions. Apply caps AFTER risk-based position sizing: `qty = min(risk_qty, max_investment_qty)`.
3. **State persistence** — save position state to JSON so restart doesn't lose open positions
4. **CSV trade log** — every trade action logged with timestamp, price, quantity, reason
5. **Error resilience** — network errors should retry, not crash
6. **User preference: if the user says 'do it like X', replicate X exactly without creative changes**

## Common Pitfalls

- Vietnamese brokerages (MASVN, SSI, VNDirect, HSC) rarely have public REST APIs — use Selenium web automation for real trading (see `references/masvn-connector.md`)
- OHLCV data for Vietnamese stocks may need external provider (Binance works for mock/simulation)
- ATR calculation needs at least `period + 1` candles of data
- Position sizing must account for minimum order quantities (stocks = integer shares)
- **Investment caps** — without `max_investment`, a large ATR can produce absurdly large position sizes that exceed available balance. Always set an absolute VND cap.
- Cross-device setup: firewall must allow the server's port for incoming HTTP
- MACD (Moving Average Convergence Divergence) appears in many strategy videos but is NOT part of Turtle Trading — do not add it unless the user explicitly requests it
- `macd` / `MACD` is commonly mentioned, so guard against accidentally implementing it in turtle strategies. Keep the strategy pure: entry/exit channels, ATR, EMA filter only.
