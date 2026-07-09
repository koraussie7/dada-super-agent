---
name: turtle-trading
description: "Turtle Trading strategy — Richard Dennis's legendary trend-following system. Entry/exit rules, ATR-based stop loss, position sizing formulas, and MASVN (Mirae Asset Vietnam) Selenium auto-trading integration."
---

# 🐢 Turtle Trading Strategy

Based on Richard Dennis's Turtle Trading system. Source: YouTube video "차트고 나발이고 터틀 트레이딩만 죽어라 하세요" (https://www.youtube.com/watch?v=B5gENmYJrDs)

## Core Philosophy

> "Trading is a skill, not a talent."
> "Most trades will fail, but the failures must be manageable."
> "When a trend breaks, hold the position until the end."

**Low win rate + high reward = profits.** 9 small losses + 1 big win still yields net profit.

## Trading Rules

### Entry Signals

| Signal | Condition | Trend Filter |
|--------|-----------|-------------|
| **Long (BUY)** | Price closes above **20-period highest high** | Price > 200 EMA |
| **Short (SELL)** | Price closes below **20-period lowest low** | Price < 200 EMA |

### Exit Signals

| Signal | Condition |
|--------|-----------|
| **Long exit** | Price closes below **10-period lowest low** |
| **Short exit** | Price closes above **10-period highest high** |

### Stop Loss (ATR-based)

```
ATR = Average True Range (period: 20)
Stop Loss = Entry Price ± (ATR × 2)

Long stop  = Entry Price - (ATR × 2)
Short stop = Entry Price + (ATR × 2)
```

### Position Sizing (2% Risk)

```
Risk Amount = Account Balance × 2%
Stop Width  = ATR × 2
Position Size = Risk Amount ÷ Stop Width

Max Position = (Balance × Max Position %) ÷ Entry Price
Final Size = min(Position Size, Max Position)
```

### Trailing Stop

As price moves favorably, adjust stop loss:
- **Long**: Trailing stop = Highest price since entry - (ATR × 2)
- **Short**: Trailing stop = Lowest price since entry + (ATR × 2)

## Complete Indicator Setup (TradingView)

1. **Highest High / Lowest Low (HHLL)** — entry/exit levels
   - Entry period: 20 (for highest high / lowest low)
   - Exit period: 10/11 (for lowest low / highest high)
   
2. **ATR** — stop loss width
   - Period: 20
   - Stop = ATR × 2

3. **EMA 200** — trend filter
   - Only long when price above 200 EMA
   - Only short when price below 200 EMA

## Selenium Auto-Trading (MASVN)

Auto-trading connector for Mirae Asset Vietnam (https://masvn.com/en/e-trading) using Selenium web automation:

- **Platform**: MAStrade (https://mastrade.masvn.com) — React SPA
- **Engine**: Chrome WebDriver + Python Selenium
- **Order types**: LO (limit) and MARKET supported
- **Session**: Cookies-based, auto-login on first tick

### Workflow

```
TurtleTrader._tick() ──► Signal detected? ──► MASVNExchange.create_order()
                              │
                              ├─ mock_mode=True  → print log only
                              └─ mock_mode=False → Selenium → MAStrade web → order placed
```

### Files (on server 185.55.243.225:8888)
- `turtle_trader.py` — Trading engine with Config (exchange, symbol, dry_run)
- `masvn_connector.py` — Full MASVN Selenium bridge with login/order/balance
- `server.py` — HTTP file server + log receiver for MacBook monitoring
- `setup_mac.sh` — One-line MacBook installer: `bash <(curl -s http://185.55.243.225:8888/setup_mac.sh)`

### Local copy on server
```
/root/turtle-trader/
├── turtle_trader.py          # 메인 엔진
├── masvn_connector.py        # MASVN Selenium 자동화
├── server.py                 # 파일 서버 + 로그 수신 (port 8888)
├── setup_mac.sh             # 맥북 설치 스크립트
├── turtle_state.json         # 포지션 상태 (자동)
└── turtle_log.csv            # 거래 로그 (자동)
```

### Server monitoring
```bash
# 상태 확인
curl http://185.55.243.225:8888/status

# 맥북 로그 확인
curl http://185.55.243.225:8888/logs
```

### Environment Variables
```
MASVN_ID=<login id>
MASVN_PW=<login password>
MASVN_ACCOUNT=<account number>
MASVN_TRADING_PW=<4-digit trading password>
```

## Pitfalls

1. **MAStrade has NO public REST API** — Selenium web automation is the only option for auto-trading
2. **React SPA renders empty without JS** — Use `driver.implicitly_wait()` and WebDriverWait for dynamic elements
3. **MAStrade login flow is React-based** — Element selectors may change on deploy; inspect live DOM to confirm
4. **Vietnamese stock market (HOSE/HNX)** — Turtle strategy was designed for futures, adapt position sizing for smaller Vietnamese lot sizes (100 shares/lot)
5. **Selenium requires Chrome** — Must install `pip install selenium webdriver-manager` on MacBook
6. **dry_run=True before real trading** — Always test in simulation first
7. **TradingView "Highest High Lowest Low" indicator** — Use Pine Script community version; disable the moving average line in style settings
