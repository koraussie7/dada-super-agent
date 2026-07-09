# Vietnamese Stock Market Data (vnstock)

## Overview

`vnstock` is an open-source Python library for Vietnamese stock market data.
Source: VNDIRECT (VCI), FireAnt, SSI
PyPI: `pip install vnstock`

## API Usage

```python
from vnstock import Vnstock

stock = Vnstock().stock(symbol='HPG', source='VCI')
df = stock.quote.history(start='2025-01-01', end='2026-06-10')
# → columns: time, open, high, low, close, volume
```

### Deprecation Notice (v4.0+)

The `Vnstock().stock()` API is deprecated. The new API:

```python
from vnstock.api.quote import Quote
q = Quote(symbol='HPG', source='VCI')
df = q.history(start='2025-01-01', end='2026-06-10')
```

The deprecated API still works (v4.0.4) with deprecation notices. Suppress
notices with `PYTHONWARNINGS=ignore` or use the new API.

## Major Vietnamese Stocks

| Symbol | Company | Sector |
|--------|---------|--------|
| HPG | Hoa Phat Group | Steel |
| VIC | Vingroup | Conglomerate |
| FPT | FPT Corp | IT / Telecom |
| VNM | Vinamilk | Dairy |
| MSN | Masan Group | Consumer |
| VCB | Vietcombank | Banking |
| SSI | SSI Securities | Securities |
| VPB | VPBank | Banking |
| MBB | MB Bank | Banking |
| ACB | Asia Commercial Bank | Banking |
| MWG | Mobile World Group | Retail |
| PNJ | Phu Nhuan Jewelry | Retail/Jewelry |
| GAS | Petrovietnam Gas | Energy |

## Daily Simulation Workflow

Run every morning before market open:

```bash
cd ~/turtle-trader
python3 vn_sim.py
```

This outputs:
- Current price, ATR, 50EMA, 200EMA for each stock
- Trend status (bull/bear based on 50/200 정배열)
- Entry signal (롱진입/숏진입/관망)
- Distance to trigger point
- Position sizing suggestions

## vnstock Limitations

- **Daily data only** — no intraday (1m/5m/15m) from free tier
- **Historical depth** varies by source (VCI ≈ 1 year, FireAnt ≈ 2 years)
- **Deprecation warnings** verbose but non-blocking
- **Rate limits** from free tier; paid Insiders Program for higher limits
- **No real-time streaming** — only historical end-of-day data
