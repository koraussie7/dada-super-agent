---
name: crypto-arbitrage-bot
description: "Build multi-exchange crypto arbitrage bots — price collection, arbitrage calculation, trade execution, logging, and notification. Covers Vietnam-Korea USDT cross-border strategy, Korean exchange APIs, P2P exchange APIs, and real-time exchange rates."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [crypto, arbitrage, trading, bot, exchange-api, p2p]
    related_skills: [writing-plans, subagent-driven-development, test-driven-development]
---

# Crypto Arbitrage Bot

## Overview

Build automated arbitrage bots that exploit price differences across cryptocurrency exchanges. Focused on the **Vietnam ↔ Korea USDT arbitrage** pattern but generalizable to any multi-exchange setup.

### Core Architecture

```
┌─────────────┐     ┌──────────────┐     ┌────────────┐     ┌──────────────┐
│ DataCollector│────▶│ArbitrageCalc │────▶│TradeExecutor│────▶│  Notifier    │
│ (prices API) │     │ (profit calc)│     │ (API orders)│     │ (Telegram)   │
└─────────────┘     └──────────────┘     └────────────┘     └──────────────┘
        │                   │                                      │
        ▼                   ▼                                      ▼
┌─────────────┐     ┌──────────────┐     ┌────────────┐
│  DBManager  │◀────│    main.py   │     │  Config    │
│  (SQLite)   │     │  (loop +     │     │  (.env)    │
│             │     │   orchestrate)│     │            │
└─────────────┘     └──────────────┘     └────────────┘
```

### File Structure

```
arbitrage_bot/
├── main.py                 # Main loop: collect → calculate → DB → output
├── config.py               # Environment variable config
├── data_collector.py       # Price data collection (exchanges, P2P, rates)
├── arbitrage_calculator.py # Profit calculation + trade decision
├── db_manager.py           # SQLite logging (trades, price_checks, status)
├── trade_executor.py       # Actual order execution (API keys required)
├── notifier.py             # Telegram alerting
├── requirements.txt
├── Dockerfile
├── .env.example
└── README.md
```

## When to Use

- Building any multi-exchange arbitrage bot
- Monitoring price differences between Korean exchanges and global markets (Kimchi premium)
- Cross-border USDT arbitrage (Vietnam ↔ Korea, or similar)
- Building a crypto price monitoring + alert system

## Key API Endpoints

### Korean Exchanges

| Exchange | Endpoint | Returns |
|----------|----------|---------|
| **Bithumb USDT/KRW** | `GET https://api.bithumb.com/v1/ticker?markets=KRW-USDT` | `[{'trade_price': float}]` |
| **Upbit USDT/KRW** | `GET https://api.upbit.com/v1/ticker?markets=KRW-USDT` | `[{'trade_price': float}]` |

### P2P Exchanges (USDT/VND)

**Bybit P2P API:**
```
POST https://api.bybit.com/v5/p2p/item
Content-Type: application/json

# To BUY USDT (cheapest seller):
{"userId":"","tokenId":"USDT","currencyId":"VND","payment":[],"side":"SELL","size":"10","page":1,"amount":"","authMaker":false,"canTrade":true}

# To SELL USDT (highest buyer):
{"userId":"","tokenId":"USDT","currencyId":"VND","payment":[],"side":"BUY","size":"10","page":1,"amount":"","authMaker":false,"canTrade":true}
```

Sort buy prices ascending (cheapest first), sell prices descending (highest first).

### Exchange Rates

**Free real-time rates (no API key needed):**
```
GET https://open.er-api.com/v6/latest/KRW  → rates['VND']
GET https://open.er-api.com/v6/latest/USD  → rates['KRW']
```

**Fallback:** If API fails, use approximate values.

## Arbitrage Calculation Formula

```python
bithumb_usdt_krw = prices['bithumb_usdt_krw']         # Korean sell price
bybit_buy_vnd = prices['bybit_p2p_usdt_vnd_buy']      # Vietnam buy price
vnd_to_krw = 1.0 / prices['krw_vnd_rate']              # Exchange rate

buy_krw_equiv = bybit_buy_vnd * vnd_to_krw             # Convert to KRW
profit_per_usdt = bithumb_usdt_krw - buy_krw_equiv      # Per USDT profit
profit_percent = (profit_per_usdt / buy_krw_equiv) * 100

# Net profit after fees
gross = profit_per_usdt * trade_qty
transfer_fee = 1.0 * bithumb_usdt_krw  # TRC-20: ~1 USDT
exchange_fee = gross * 0.0004           # Bithumb: 0.04%
net_profit = gross - transfer_fee - exchange_fee
```

### Reverse arbitrage (Korea→Vietnam):
```python
sell_krw = bybit_sell_vnd / krw_vnd_rate
profit = sell_krw - bithumb_usdt_krw
```

## SQLite Schema

```sql
-- Trade execution log
CREATE TABLE trades (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    exchange_buy TEXT, currency_buy TEXT, price_buy REAL, amount_buy REAL,
    exchange_sell TEXT, currency_sell TEXT, price_sell REAL, amount_sell REAL,
    profit_krw REAL, profit_percent REAL, status TEXT, details TEXT
);

-- Price check history
CREATE TABLE price_checks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    bithumb_usdt_krw REAL,
    bybit_buy_vnd REAL, bybit_sell_vnd REAL,
    krw_vnd_rate REAL,
    profit_percent REAL, net_profit_krw REAL,
    should_trade INTEGER, notes TEXT
);

-- Bot status log
CREATE TABLE bot_status (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    status TEXT NOT NULL,
    message TEXT
);
```

## Pitfalls

### API Assumptions in Generated Plans
When writing plans for exchange-related code, the planner often makes simplifying assumptions that fail in production:
- **`USDTUSDT` = always 1.0** — meaningless endpoint, always use BTCUSDT or a real USD pair
- **Hardcoded exchange rates** — must use real-time APIs, not static values
- **Indirect price paths** (BTC→KRW + USDT→USD) — prefer direct USDT/KRW endpoints

### P2P API Caveats
- Bybit P2P `side` parameter is from the **advertiser's perspective**: `SELL` = I want to buy USDT from a seller; `BUY` = I want to sell USDT to a buyer
- Always sort results: buy prices ascending, sell prices descending
- Add retry logic — P2P APIs can be rate-limited

### Korean Exchange Nuances
- **Bithumb v1 API** (`/public/ticker/BTC_KRW`) uses a different format from **Bithumb v1 unified** (`/v1/ticker?markets=KRW-USDT`) — prefer the unified endpoint
- Upbit and Bithumb share the same response format for the unified API
- TRC-20 network recommended for USDT transfers (lowest fee, ~1 USDT, fastest, ~1-3 min)

### Kimchi Premium Monitoring
- Only enter when premium > 3% (otherwise fees eat the profit)
- Check both: Korean USDT premium AND Vietnam USDT premium
- Vietnam P2P USDT often trades at a premium above global price, offsetting the Kimchi premium

## Verification

```bash
# Quick test with current prices
python3 -c "
from arbitrage_calculator import ArbitrageCalculator
calc = ArbitrageCalculator(Config())
prices = {
    'bithumb_usdt_krw': 1518,
    'bybit_p2p_usdt_vnd_buy': 26904,
    'krw_vnd_rate': 17.73
}
r = calc.calculate_arbitrage(prices)
print(f'Profit: {r[\"profit_percent\"]}%, Net: {r[\"net_profit_krw\"]} KRW')
"
```

## Cron Job Self-Setup Pattern

When the interactive SSH terminal is broken but cron jobs still work:
1. Create a one-shot cron job with the full setup script as the prompt
2. The cron job runs in its own terminal context and can execute all commands
3. Schedule it with `"1m"` (one minute from now)
4. Results deliver back to the origin chat

```bash
# Example: cron job that creates a project and initializes git
hermes cron create --name "setup-bot" --prompt "
mkdir -p /root/project
cd /root/project
git init && git add -A && git commit -m 'init'
" --schedule "1m" --repeat 1
```
