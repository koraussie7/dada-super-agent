# Vietnamese Stock Market Data (vnstock)

## Installation
```bash
pip3 install vnstock
```

## API Usage (VCI Source)

### Daily OHLCV
```python
from vnstock import Vnstock
stock = Vnstock().stock(symbol='HPG', source='VCI')
df = stock.quote.history(start='2025-06-01', end='2026-06-10')
```

### Time Format Handling
VCI returns timestamps as `"2026-06-09 00:00:00"` — must strip time portion:
```python
t = str(r["time"]).split(" ")[0]
dt = datetime.strptime(t, "%Y-%m-%d")
```

### Minimum Data Requirements
- 200 EMA needs 200+ daily bars
- ATR(20) needs 20+ bars
- Signal calculation needs 220+ bars total
- Start date should be ~1 year before analysis date

## Supported Stocks (Blue Chips)

| Symbol | Name | Sector |
|--------|------|--------|
| HPG | Hoa Phat Group | Steel |
| VIC | Vingroup | Conglomerate |
| FPT | FPT Corp | IT/Telecom |
| VNM | Vinamilk | Dairy |
| MSN | Masan Group | Consumer |
| VCB | Vietcombank | Banking |
| SSI | SSI Securities | Securities |

## Troubleshooting

### Deprecation Warnings
VCI source prints long Vietnamese deprecation notices to stdout:
```
╭─────────────────────────────────────╮
│  ⚠️ VNSTOCK DEPRECATION NOTICE ... │
╰─────────────────────────────────────╯
```
**Fix**: Filter stdout with grep -v or pipe through regex.

### Error: "unconverted data remains: 00:00:00"
**Cause**: vnstock v4 returns timestamps with time component.
**Fix**: Split on space: `str(r["time"]).split(" ")[0]`

### Error: "Object of type Timestamp is not JSON serializable"
**Cause**: pandas Timestamp object from vnstock DataFrame.
**Fix**: Convert to string first: `str(r["time"])`

## Indicator Calculation Reference

### EMA
```python
def ema(data, period):
    multiplier = 2 / (period + 1)
    ema_val = sum(data[:period]) / period
    for val in data[period:]:
        ema_val = (val - ema_val) * multiplier + ema_val
    return ema_val
```

### ATR (Wilder Smoothing)
```python
def atr(data, period):
    trs = []
    for i in range(-period, 0):
        prev_close = data[i-1]["close"]
        tr = max(data[i]["high"] - data[i]["low"],
                  abs(data[i]["high"] - prev_close),
                  abs(data[i]["low"] - prev_close))
        trs.append(tr)
    alpha = 1 / period
    rma = sum(trs) / period
    for tr in trs[period:]:
        rma = (tr - rma) * alpha + rma
    return rma
```

### Dual Filter Conditions
```python
# Entry: golden cross regime + price above 200EMA + 20-day high breakout
if price > high_20 and price > ema200 and ema50 > ema200:
    enter_long()

# Exit (add to classic Turtle): 200EMA breakdown
if price < ema200:
    exit_long("DUAL_FILTER_EXIT")

# Stop loss: tighter than classic Turtle
stop = entry_price - (ATR * 1.5)  # classic uses 2.0
```
