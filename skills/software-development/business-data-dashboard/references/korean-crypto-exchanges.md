# Korean Crypto Exchange API Reference (2026)

## Upbit API

- **Docs**: https://docs.upbit.com/reference
- **Base**: `https://api.upbit.com/v1`

### Ticker (no auth needed)
```
GET /ticker?markets=KRW-USDT
```
Response: `[{"market":"KRW-USDT","trade_price":1505,"acc_trade_price":24097776541.85,...}]`

### Market codes
- `KRW-USDT` — USDT price in KRW (NOT `USDT-KRW`)
- `KRW-BTC` — BTC price in KRW
- `USDT-XRP` — XRP price in USDT

All available markets: `GET /market/all`

## Bithumb API

- **Docs**: https://docs.bithumb.com/reference (v1 mirrors Upbit)
- **Base**: `https://api.bithumb.com/v1`

### Ticker (no auth needed)
```
GET /ticker?markets=KRW-USDT
```
Response: identical format to Upbit.

**Note**: Bithumb v1 API was re-architected to match Upbit's format around 2024-2025. The old nonce+signature auth is deprecated.

## CoinGecko vs_currencies

All supported: https://api.coingecko.com/api/v3/simple/supported_vs_currencies

Confirmed working with tether:
- `mmk` → `{"tether":{"mmk":2098.8}}`
- `krw`, `vnd`, `try`, `jpy`, `cny`, `thb`, `php`, `idr`, `myr`, `sgd`, `inr`, `ngn`, `ars`, `brl` all work

Notably supported: `mmk`, `khr`, `lak`, `mnt` (less common Asian currencies)

## Bybit V5 API

- **Docs**: https://bybit-exchange.github.io/docs/v5/market/tickers
- **Base**: `https://api.bybit.com/v5`

### Spot ticker (no auth needed)
```
GET /market/tickers?category=spot&symbol=BTCUSDT
```
Response: `{"result":{"list":[{"symbol":"BTCUSDT","lastPrice":"62733","turnover24h":"621292910.58","volume24h":"9932.30"}]}}`

- `turnover24h` = 24h trading volume in USDT (not USD)
- `volume24h` = 24h volume in base asset (BTC)
- No USDT/USD pair exists natively on Bybit spot

## ExchangeRate-API

- **Base**: `https://api.exchangerate-api.com/v4/latest/USD`
- Free tier: 1500 req/mo
- Returns rates for ~160 currencies including MMK (2099.79), KHR, LAK, etc.

## Technical Findings

### Rate limits
| API | Limit | Notes |
|-----|-------|-------|
| Upbit | ~10 req/s per IP | Burst-friendly |
| Bithumb | ~10 req/s per IP | Same pool as Upbit |
| CoinGecko | 10-50 req/min | Free tier, no API key needed |
| Bybit | ~50 req/s | Very generous |
| ExchangeRate-API | 1500 req/mo | Harsh — cache aggressively |

### Caching strategy
The Free ExchangeRate-API limit (1500 req/mo ≈ 50/day) is the tightest constraint. Cache its response for at least a minute (TTL=30-60s). CoinGecko is also rate-limited but more forgiving at 10-50 req/min. Korean exchange APIs are the fastest and most reliable.

### Multi-server deployment pattern
```
kbizhub.com DNS → 110 server (185.55.240.110)
  110 nginx (:443) → proxy_pass 127.0.0.1:3006 (Python FastAPI)

Development:
  225 server (:3002) — Python FastAPI (development/staging copy)
```

To update production: SSH to 110 (`ssh root@185.55.240.110`), edit `/var/www/kbizhub-new/main.py`, then restart the Python process (`kill -HUP <pid>` or `pm2 restart` if under PM2).
