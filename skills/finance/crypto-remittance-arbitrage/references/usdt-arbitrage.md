---
name: usdt-arbitrage
description: USDT P2P arbitrage across countries and exchanges — premium tracking, cross-exchange price scraping, and profitable route identification. Real-time data from CoinGecko + ExchangeRate-API + exchange-specific APIs.
---

# USDT P2P Arbitrage Analysis

## When to Use

- User asks about USDT 가격 한국/베트남/터키 등 국가별 비교 (country premium comparison)
- User asks about P2P 거래소 시세차익 (cross-exchange arbitrage)
- User asks about 송금앱 vs USDT 비교 (remittance vs USDT cost comparison)
- User wants 아비트라지 기회 분석 (arbitrage opportunity identification)
- User asks about USDT 가격 comparison across Binance/KuCoin/OKX

## Core Data Sources

| Source | Endpoint | Data | Rate Limit |
|--------|----------|------|------------|
| **CoinGecko** (free) | `api.coingecko.com/api/v3/simple/price?ids=tether&vs_currencies=krw,vnd,try,...` | USDT price in 14+ local currencies + 24h change/volume | 10-30 req/min (free tier) |
| **ExchangeRate-API** | `api.exchangerate-api.com/v4/latest/USD` | Mid-market USD → KRW/VND/TRY/JPY + 160 other currencies | 1500 req/mo (free) |
| **Upbit** (public) | `api.upbit.com/v1/ticker?markets=USDT-KRW` | Real USDT/KRW price from Korea's largest exchange | Rate-limited but generous for read |
| **Bithumb** (public) | `api.bithumb.com/v1/ticker?markets=USDT-KRW` | Real USDT/KRW price from Korea's #2 exchange | Similar to Upbit |
| **Binance P2P** | `https://p2p.binance.com/en/trade/all-payments/USDT?fiat=TRY` (browser) | USDT/TRY, USDT/NGN, USDT/VND P2P prices | No API — screen scrape or manual |
| **KuCoin P2P** | `https://www.kucoin.com/otc/buy/USDT-TRY` (browser) | USDT/TRY, USDT/VND P2P prices | No API — screen scrape |
| **Wise** (live rate check) | `wise.com/rates/live?source=KRW&target=USD` | Actual remittance rate (spread check) | Public endpoint |

### Wise Live Rate Verification

```bash
# Check Wise's actual rate (spread vs mid-market)
curl -sL "https://wise.com/rates/live?source=KRW&target=USD" | python3 -c "
import json,sys; d=json.load(sys.stdin)
print(f'1 KRW = {d[\"value\"]} USD')
print(f'1 USD = {1/d[\"value\"]:.2f} KRW')
"
```

## Country Premium Database

This is the curated matrix of USDT premiums built from web research and live API data.

### Premium Definition

```
Premium% = (USDT_local_price / FX_rate) - 1.0

Positive = USDT costs MORE than $1 in that country (premium)
Negative = USDT costs LESS than $1 in that country (discount)
```

### Countries (14 consistently tracked)

| Code | Country | Currency | Exchange Source | Premium | Confidence | Volume |
|------|---------|----------|----------------|---------|------------|--------|
| KR | 대한민국 | KRW | Upbit/Bithumb | **-2.74%** 🔴 | Very High | $38-41M/day |
| VN | 베트남 | VND | Binance/OKX P2P | **+0.45%** 🟢 | High | High |
| TR | 터키 | TRY | Binance/KuCoin P2P | **+1.08%** 🟢 | Very High | $77M/day |
| JP | 일본 | JPY | CoinCheck/Bitbank | **-0.10%** 🔴 | Medium | Moderate |
| CN | 중국 | CNY | Binance P2P (Grey) | **+0.80%** 🟢 | Medium | Low (grey market) |
| TH | 태국 | THB | Binance/Bybit P2P | **+0.77%** 🟢 | High | Moderate |
| PH | 필리핀 | PHP | Bybit/Binance P2P | **+0.89%** 🟢 | Medium | Moderate |
| ID | 인도네시아 | IDR | Binance P2P | **+0.36%** 🟢 | Medium | Low |
| MY | 말레이시아 | MYR | Binance P2P | **0%** ⚪ | Medium | Low |
| SG | 싱가포르 | SGD | Binance/Coinhako | **-0.05%** 🔴 | Medium | Low |
| IN | 인도 | INR | Binance P2P | **+4.83%** 🟢 | Low (volatile) | Low |
| NG | 나이지리아 | NGN | Binance P2P | **+4.54%** 🟢 | Medium | Low |
| AR | 아르헨티나 | ARS | Binance P2P | **+1.06%** 🟢 | Medium | Low |
| BR | 브라질 | BRL | Binance P2P | **+0.81%** 🟢 | Medium | Low |

### IMF Paper Data (WP/26/56, March 2026)

The IMF paper "Stablecoin Inflows and Spillovers to FX Markets" contains a complete Table 1 with USDT parity deviations across 27 fiat currencies. Key data from the paper:

| Currency | Daily Volume ($M) | Annual Volatility | Mean Parity Deviation | Max Deviation |
|----------|:----------------:|:----------------:|:--------------------:|:-------------:|
| USD | $333.13M | 0.76% | **+0.05%** | +0.80% |
| KRW | $123.73M | 11.50% | **+2.51%** | +10.53% |
| EUR | $123.27M | 10.81% | **+0.31%** | +2.21% |
| TRY | $77.07M | 6.28% | **+1.08%** | +20.98% |
| BRL | $16.02M | 13.80% | **+0.81%** | +3.80% |
| THB | $14.16M | 11.02% | **+0.77%** | +8.50% |
| ARS | $2.59M | 23.10% | **+1.06%** | +14.80% |
| NGN | $0.04M | 13.68% | **+4.54%** | +24.39% |
| INR | $0.63M | 14.09% | **+4.83%** | +13.19% |

**Reference file:** `references/imf-2026-usdt-parity-data.md` contains the full extracted Table 1 data.

### Myanmar Special Case

Myanmar has a **4-tier exchange rate system**:
1. **Official** (CBM): K2,100/$ — artificially overvalued kyat
2. **Bank/Remittance**: K2,900/$ — used for official remittance channels
3. **Street/Black Market**: K3,800~4,100/$ — real market rate
4. **USDT P2P** (Binance): K3,990~4,050/$ — tracks black market closely

Binance officially supports MMK P2P trading. Myanmar's capital controls by the military government create high demand for USDT as a dollar substitute. However, **converting MMK back to USD or other major currencies is extremely difficult** — you need border trade (THB via Mae Sot), gold, or USDT circular buyback.

**Arbitrage vs Korea:**
- Korea USDT discount: -2.74% ($0.9726)
- Myanmar P2P: ~$1.00 (black market rate)
- Gross profit: 2.74% + potential extra premium
- **But:** MMK→USD conversion is the bottleneck; only works if you have MMK spending needs in Myanmar

## Cross-Exchange Arbitrage

### Binance P2P → KuCoin P2P (TRY example)

From live scraping (June 2026):

**Binance P2P USDT/TRY:** ₺48.17 → ₺49.00 (lowest to highest seller)
**KuCoin P2P USDT/TRY:** ₺50.00 → ₺51.20 (lowest to highest seller)
**Spread:** **+3.8%** (buy on Binance at ₺48.17, sell on KuCoin at ₺50.00)

```python
# Cross-exchange TRY arbitrage calculation
profit = (kucoin_lowest - binance_lowest) / binance_lowest * 100  # ~3.8%
```

### Korea Discount → Global Sell

**Korea (Upbit/Bithumb):** 1 USDT = ₩1,509 → $0.9726 (2.74% discount)
**Sell on Binance.com:** $0.9995 → **2.5% net profit**

```python
# Investment: $1,000
# Buy on Upbit: $1,000 / $0.9726 = 1,028.2 USDT
# TRC20 fee: $0.80
# Sell on Binance: 1,028.2 USDT × $0.9995 = $1,027.6
# Net profit: $26.80 (2.68%)
```

## Remittance App vs USDT Comparison

### WireBarley vs Wise vs Sentbe vs Banks (KRW 100만 기준)

For detailed remittance app comparison by route, see `references/korean-remittance-app-comparison.md`.

**Key insight:** For amounts under ₩100만 (~$645):
- **WireBarley** wins (0% fee with coupon, 0.35% FX margin = ~₩3,500 total)
- **USDT arbitrage** costs ~2.7% = ~₩17,500 — NOT competitive for small amounts
- **Bank (KEB Hana)** costs ~₩33,000 = 3.3% — USDT is cheaper than bank

**Breakeven points by route:**
- USDT (Korea→any) better than bank when sending >₩120만
- USDT best vs SWIFT international wire (>₩500만)
- For amounts under ₩100만, use WireBarley or Wise directly

## Building a Real-Time Dashboard

### FastAPI + Tailwind + PM2 Pattern

```python
# Core API pattern — fetch all data with 30s caching
_cache = {"data": None, "ts": 0, "ttl": 30}

@app.get("/api/dashboard")
async def dashboard():
    now = time.time()
    if now - _cache["ts"] < _cache["ttl"] and _cache["data"]:
        return _cache["data"]
    
    # 1. CoinGecko: prices in all tracked currencies
    cg = await _get(f"{COINGECKO_BASE}/simple/price?ids=tether&vs_currencies=krw,vnd,try,...")
    
    # 2. ExchangeRate-API: mid-market FX rates  
    fx = await _get(f"{EXRATE_API}/USD")
    
    # 3. Upbit/Bithumb: actual Korean exchange prices
    upbit_data = await _get("https://api.upbit.com/v1/ticker?markets=USDT-KRW")
    
    # 4. Calculate premium = (USDT_local / FX_rate) - 1
    # 5. Calculate arbitrage opportunities
    # 6. Cache and return
```

### Deployment Steps

```bash
# Files at /var/www/kbizhub-new/main.py
cd /var/www/kbizhub-new
python3 main.py  # test first

# PM2 for persistence
pm2 start main.py --name kbizhub-dashboard --interpreter python3
pm2 save

# Caddy reverse proxy (in Caddyfile)
kbizhub.com {
    handle /agent-api/* { reverse_proxy 127.0.0.1:8010 }
    handle /uploads/* { root * /var/www/kbizhub-new/static/uploads; file_server }
    handle { reverse_proxy 127.0.0.1:3002 }
}
```

## Country Discovery Flow

When asked for a new country's USDT premium:

```bash
# 1. Check CoinGecko (USDT in local currency)
curl -sL "https://api.coingecko.com/api/v3/simple/price?ids=tether&vs_currencies=thb,php,idr,..." | python3 -m json.tool

# 2. Get FX rate from ExchangeRate-API
curl -sL "https://api.exchangerate-api.com/v4/latest/USD" | python3 -c "import json,sys; r=json.load(sys.stdin)['rates']; print(f'USD/THB={r[\"THB\"]}')"

# 3. Calculate premium
python3 -c "
usdt_local = <COINGECKO_PRICE>
fx_rate = <EXCHANGE_RATE>
premium = (usdt_local / fx_rate - 1) * 100
print(f'Premium: {premium:+.2f}%')
print(f'USDT = USD {usdt_local/fx_rate:.4f}')
"

# 4. Verify with P2P price (Binance/KuCoin browser scrape if available)
```

## Pitfalls

### ⚠️ CoinGecko global average ≠ local P2P price
CoinGecko prices are volume-weighted across all global exchanges. For small markets (NGN, ARS, MMK), the CoinGecko price reflects Binance global, NOT the local P2P black market rate. Always cross-reference with actual P2P data.

### ⚠️ Premium ≠ profit — conversion costs dominate
A 4.83% premium in India looks great, but converting INR back to USD costs 1-2% more. The "realizable" arbitrage is premium_difference - roundtrip_conversion_cost - transfer_fees - risk_premium.

### ⚠️ Korea discount is real (verified Upbit API)
USDT/KRW on Korean exchanges trades at a consistent **2.74% discount** to the mid-market USD/KRW rate. This is NOT a Kimchi Premium (BTC/ETH have premium, USDT has discount). The discount exists because:
- Korean exchanges have tight capital controls ($50K/year limit per person for foreign remittance)
- Less demand for USDT as a gateway (direct KRW pairs exist for most coins)
- Arbitrage is capital-constrained

### ⚠️ P2P browser scraping is fragile
Binance P2P and KuCoin P2P pages are login-gated for some currencies and have no public API. Screen scraping via browser tools is the only option — and it breaks:
- When the page requires login (NGN on Binance — must be logged into an account)
- When Cloudflare challenge blocks the session
- Price data is a snapshot, not a time series

### ⚠️ IMF Table 1 uses 2025Q2 data
The IMF paper's Table 1 uses trading data from 2025Q2. Volume and volatility figures may have changed. Premium means and medians use post-2021 observations. For ARS, NGN, and UAH, the paper uses parallel (black market) exchange rates, not official rates.

### ⚠️ Myanmar 4-rate system is a trap
When the user asks about "미얀마 USDT 프리미엄", you MUST clarify which rate is the reference:
- Official K2,100 → USDT premium = +90% (misleading!)
- Black market K4,000 → USDT premium = ≈0%
- Binance P2P K3,990 → USDT premium = near 0%

Always use the black market or P2P rate, NEVER the official rate for real-world analysis.

## Verification

```bash
# 1. Check country premium from CoinGecko + FX rate
python3 -c "
import httpx, json, asyncio
async def v():
    cg = await (await httpx.AsyncClient().get('https://api.coingecko.com/api/v3/simple/price?ids=tether&vs_currencies=krw,vnd,usd')).json()
    fx = await (await httpx.AsyncClient().get('https://api.exchangerate-api.com/v4/latest/USD')).json()
    rates = fx['rates']
    t = cg['tether']
    for cur, label in [('krw','KRW'),('vnd','VND')]:
        p = (t[cur] / rates[label] - 1) * 100
        print(f'{label}: USDT={t[cur]} FX={rates[label]} Premium={p:+.2f}%')
asyncio.run(v())
"

# 2. Check Upbit USDT/KRW actual price
curl -sL "https://api.upbit.com/v1/ticker?markets=USDT-KRW" | python3 -c "
import json,sys; d=json.load(sys.stdin)[0]
print(f'Upbit USDT/KRW: ₩{d[\"trade_price\"]:,} 24h_vol: {d[\"acc_trade_volume_24h\"]:,.1f} USDT')
"

# 3. Verify arbitrage route profitability
python3 -c "
buy = 0.9726   # Korea discount
sell = 1.0045   # Vietnam P2P premium
fee = 0.80       # TRC20 transfer
# Per $1,000:
profit = (1000 / buy) * sell - 1000 - fee
print(f'Net profit: \${profit:.2f} ({profit/1000*100:.2f}%)')
"
```
