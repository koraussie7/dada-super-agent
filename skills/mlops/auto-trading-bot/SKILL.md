---
name: auto-trading-bot
category: mlops
description: |
  Build auto-trading bots from strategy descriptions or YouTube video analysis.
  Covers strategy extraction → formula derivation → Python implementation →
  broker connector → MacBook deployment → server-side monitoring.
trigger: |
  When the user shares a trading strategy (video, article, text) and asks
  to implement it as an auto-trading script, or asks for broker integration.
---

# Auto-Trading Bot Creation

## Workflow

### Phase 1: Strategy Extraction

Given a YouTube video or article about a trading system:

1. **Extract the rules** — entry conditions, exit conditions, stop-loss method, position sizing
2. **Identify the mathematical formulas** — look for specific periods (e.g., 20 candles, ATR 14), multipliers (ATR×2), percentage (2% risk)
3. **Identify the indicators** — Highest High, Lowest Low, ATR, SMA/EMA, Bollinger, etc.
4. **Identify the data timeframe** — 1m, 5m, 15m, 1h, 4h, 1d

### Phase 2: Strategy Implementation

Translate the strategy into Python code:

```python
# Entry signal
current_close > highest_high(period=20)  # Long: 20-period high breakout
current_close < lowest_low(period=10)    # Short: 10-period low breakdown

# Stop loss — ATR-based
stop_loss_long = entry_price - (atr * atr_multiplier)  # ATR × 2 by default
stop_loss_short = entry_price + (atr * atr_multiplier)

# Position sizing — Kelly / 2% rule
position_size = (account_balance * risk_percent / 100) / (atr * atr_multiplier)

# Trend filter
is_uptrend = price > ema(period=200)  # 200 EMA trend filter
```

### Key Turtle Trading Formulas (Richard Dennis)

| Component | Formula |
|-----------|---------|
| Entry (Long) | Close > HH(20) AND Price > EMA(200) |
| Entry (Short) | Close < LL(20) AND Price < EMA(200) |
| Exit (Long) | Close < LL(10) |
| Exit (Short) | Close > HH(10) |
| Stop Loss | ATR(20) × 2 from entry |
| Position Size | (Account × 2%) ÷ (ATR × 2) |
| Trend Filter | 200 EMA |
| Trailing | High since entry - (ATR × 2) |

### Phase 3: Broker Connector

Create a connector class that abstracts the exchange/broker:

```python
class BrokerConnector:
    def login(self) -> bool
    def fetch_ohlcv(self, symbol, timeframe, limit) -> list
    def fetch_balance(self) -> float
    def create_order(self, side, amount, price=None)
```

**For public API exchanges** (Binance, Bybit, OKX): Use CCXT or direct REST calls.

**For non-API brokers** (Vietnamese securities companies like MASVN, SSI, VNDirect):
- No public REST API → use mock/simulation or Selenium automation
- HTS (Home Trading System) uses Windows COM/OCX — requires Windows
- Recommend contacting the broker to request API access

### Phase 4: Monitoring Server

Set up an HTTP server for remote monitoring and log relay:

```python
# Minimal HTTP server
GET  /status       → bot status + last tick
GET  /logs         → trading log tail
POST /log          → receive logs from remote (MacBook)
POST /state        → receive state from remote
```

Run as background daemon: `python3 server.py` (use terminal background=true)

### Phase 5: MacBook / Remote Deployment

Provide a `setup_mac.sh` script that:

```bash
# setup_mac.sh
mkdir ~/turtle-trader && cd ~/turtle-trader
curl -O http://SERVER_IP:PORT/turtle_trader.py
curl -O http://SERVER_IP:PORT/masvn_connector.py
pip install -r requirements.txt  # if any
```

Then instruct to set env vars:
```bash
export MASVN_ACCOUNT="123-456789-01"
export MASVN_USERNAME="myid"
export MASVN_PASSWORD="***"
export MASVN_TRADING_PW="1234"
```

## Pitfalls

- **OHLCV data format**: Returns `[timestamp, open, high, low, close, volume]` — always check the index
- **ATR calculation**: Use RMA (Wilder smoothing) not SMA for authentic values
- **Position sizing division by zero**: Guard against ATR=0
- **JS SVG in EMOJI maps**: NEVER inline SVG strings in JavaScript EMOJI objects — the quotes will break JS parsing
- **buffered stdout**: Use `PYTHONUNBUFFERED=1` or `python3 -u` for real-time log output
- **dry_run first**: Always set `dry_run=True` by default; user explicitly switches to `dry_run=False`

## Reference

Turtle Trading originated from Richard Dennis's 1983 experiment. See:
- Original turtle rules: `turtle_trader.py` Python implementation
- MASVN connector stub: `masvn_connector.py`
