---
name: business-data-dashboard
description: Build real-time business data dashboards with FastAPI backend + Tailwind CSS frontend + Caddy/PM2 deployment. Financial data, market trackers, exchange comparisons — auto-refresh, dark-themed, responsive.
tags: [fastapi, tailwind, dashboard, realtime, pm2, caddy]
---

# Business Data Dashboard

Build a real-time business data dashboard — FastAPI backend scraping/aggregating external APIs, Tailwind CSS dark-theme frontend, served behind Caddy via PM2.

## Architecture

```
External APIs (CoinGecko, ExchangeRate-API, etc.)
        │
        ▼
  FastAPI Backend (:3002)
    ├─ /api/dashboard → JSON (30s cache)
    ├─ /api/remittance → JSON
    ├─ / → Landing page
    ├─ /usdt → Dashboard HTML
    └─ /health → Health check
        │
        ▼
  PM2 (process management)
        │
        ▼
  Caddy (TLS + reverse proxy)
        │
        ▼
  Cloudflare (DNS + CDN)
```

## Key Patterns

### 1. Backend API with Cache

```python
_cache = {"data": None, "ts": 0, "ttl": 30}

@app.get("/api/dashboard")
async def dashboard():
    now = time.time()
    if now - _cache["ts"] < _cache["ttl"] and _cache["data"]:
        return _cache["data"]
    _cache["data"] = result
    _cache["ts"] = now
    return result
```

### 2. Async HTTP Fetching

```python
async def _get(url: str, timeout=10):
    async with httpx.AsyncClient(timeout=timeout) as c:
        r = await c.get(url, headers={"User-Agent": "Mozilla/5.0"})
        return r.json() if r.status_code == 200 else None
```

### 3. Dark-themed Tailwind CSS

```css
body{background:#0b0f1c;color:#e2e8f0}
.card{background:linear-gradient(165deg,rgba(30,41,59,0.4),rgba(15,23,42,0.85));border:1px solid rgba(255,255,255,0.05);border-radius:16px;padding:1.25rem}
```

### 4. PM2 Lifecycle

```bash
pm2 start main.py --name dashboard --interpreter python3
pm2 save
pm2 restart dashboard --update-env
```

### 5. Caddyfile Entry

```
dashboard.example.com {
    encode zstd gzip
    handle { reverse_proxy 127.0.0.1:3002 }
}
```

## Data Sources

| API | Key Needed | Rate Limit | Use |
|-----|-----------|-----------|-----|
| CoinGecko | No | 10-50 req/min | Crypto prices; supports 100+ vs_currencies incl. MMK |
| ExchangeRate-API | No (free) | 1500 req/mo | FX rates |
| Upbit API | No | ~10 req/s | KRW prices (market: `KRW-USDT`) |
| Bithumb API | No | ~10 req/s | KRW prices (market: `KRW-USDT`) |
| Bybit V5 | No | ~50 req/s | Spot BTC/USDT ticker + real 24h volume |

### Korean Exchange API — Market Code Format

**Critical:** Upbit and Bithumb use `KRW-USDT` as the market code, NOT `USDT-KRW`.

```python
# ✅ Correct
upbit = await _get("https://api.upbit.com/v1/ticker?markets=KRW-USDT")
bithumb = await _get("https://api.bithumb.com/v1/ticker?markets=KRW-USDT")

# ❌ Wrong — returns 404 error
upbit = await _get("https://api.upbit.com/v1/ticker?markets=USDT-KRW")
```

The response is a list `[{"market": "KRW-USDT", "trade_price": 1505, ...}]`. The same format works for both Upbit and Bithumb (they share the same API surface since Bithumb's v1 API mirrors Upbit's).

### Bybit V5 Spot API

```python
bybit = await _get("https://api.bybit.com/v5/market/tickers?category=spot&symbol=BTCUSDT")
if bybit and bybit.get("result",{}).get("list"):
    ticker = bybit["result"]["list"][0]
    price = float(ticker["lastPrice"])
    volume_24h = round(float(ticker["turnover24h"]) / 1e6, 1)  # in millions USD
```

Returns BTC/USDT price + real 24h turnover — useful for the exchange comparison table.

## Frontend Patterns

### Auto-refresh
```javascript
fetchData(); setInterval(fetchData, 30000);
```

### Currency Format
```javascript
const m = {KRW:'₩'+n(v),VND:'₫'+Math.round(v).toLocaleString(),USD:'$'+v.toFixed(4)};
```

## References

- `references/data-loading-debug.md` — Systematic debug flow when user reports data not loading/updating
- `references/korean-crypto-exchanges.md` — Korean exchange API reference (Upbit, Bithumb, Bybit, CoinGecko, ExchangeRate-API) with market codes, rate limits, and multi-server deployment pattern

## Pitfalls

- **Korean exchange API market code**: Upbit/Bithumb use `KRW-USDT` (NOT `USDT-KRW`). Using the wrong format returns 404 and the exchanges silently drop from the dashboard.
  
- **Dual-server proxy architecture**: DNS may point to a DIFFERENT server than where you deploy. This session's kbizhub.com DNS → 110 server (185.55.240.110) with nginx proxying to port 3006, while development was on 225 server (185.55.243.225) with Caddy proxying to port 3002. Always verify: `dig +short kbizhub.com` + `ss -tlnp | grep 443` to confirm which server handles production traffic.

- **Bybit BTC/USDT ≠ USDT/USD**: Bybit doesn't have a native USDT/USD pair. Use BTC/USDT spot ticker instead and label it accordingly in the exchange table. The `turnover24h` field gives real 24h volume in USDT.

- **CoinGecko MMK support confirmed**: `vs_currencies=mmk` works — returns `{"tether": {"mmk": 2098.8}}`. No special handling needed for MMK.

- **Landing page hardcoded counts must stay in sync** — The landing page (`/`) contains static text like `🌍 15개국` and `🏛️ 6개 거래소`. When adding/removing countries or exchanges from the data model, search for `개국` and `거래소` in the landing page template string and update manually. Missing this means the landing page shows wrong metadata even though the dashboard data is correct.

- **Exchange silently missing from dashboard? Check the proxy chain** — First verify the DNS target: `dig +short <domain>` and confirm where it points. Then check which server has the actual service: `ss -tlnp | grep <PORT>` on the resolved server. If the service is on a different server than the dev environment, the production nginx/Caddy may be proxying to a stale instance. Example: kbizhub.com DNS → 110 server, nginx proxies to `127.0.0.1:3006`, not to the 225 dev server's `:3002`.

- **Currency format functions must stay in sync**: The Python `fmt()` and the JavaScript `c()` function must both handle every currency in the country list. Adding a new country without updating both causes a JS `c is not a function` error (because the new country's format falls through to the no-match case which is fine, but if the map parameter shadows the outer function, it breaks everything).

- **Variable shadowing in `.map()` callbacks**: If you have a global formatting function named `c(val, cur)` and use `.map((c, i) => ...)`, the callback parameter `c` SHADOWS the global function. Any call to `c(...)` inside the callback will fail with `c is not a function — c is an instance of Object`. Fix: rename the map parameter: `.map((item, i) => ...)` or `.map((ctry, i) => ...)`.

- **Template literal newlines via Python**: When embedding JS template literals in Python f-strings, use `\\\\n` (double-escaped) to produce `\\n` in the JS output. JS interprets `\\n` inside backticks as an actual newline. Don't embed literal newlines — they tend to break indentation and produce malformed JS.

- **CDN mode**: Always use `cdn.tailwindcss.com` for prototyping, but switch to a build step (`tailwindcss build`) for production (see `tailwind-css-build` skill).

- **CORS**: Always proxy external API calls through FastAPI backend.
- **Rate limits**: Free APIs are aggressive — always cache (even 15s helps).
- **PM2 restart loops**: Test `python3 main.py` before PM2 start.
- **Em-dash in Python strings**: U+2014 is valid in triple-quoted strings but some linters flag it. Use `-` instead.
- **Caddy reload**: Run `caddy fmt` before `caddy reload` to catch config issues.
- **FastAPI HEAD requests**: Return 405 by default — use GET, not HEAD.
- **Landing page separation**: Keep `/` as nav hub, put data-heavy content on sub-pages.
