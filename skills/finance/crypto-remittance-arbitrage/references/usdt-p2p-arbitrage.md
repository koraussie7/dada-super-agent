---
name: usdt-p2p-arbitrage
description: USDT P2P arbitrage analysis — cross-country premium calculations, exchange comparison, profit simulation, and Myanmar special-corridor analysis
---

# USDT P2P Arbitrage Analysis

## When to Use

User asks about:
- "USDT 차익" / "아비트리지" / "프리미엄" (arbitrage / premium)
- "한국→베트남 수익률" or any country-to-country USDT profit calc
- "P2P 거래소 비교" — comparing Binance/Bybit/OKX P2P rates
- "미얀마 송금" / "MMK 해외송금" — Myanmar remittance corridor
- "테더로 환전" / "USDT 사서 파는" — USDT round-trip profit
- "네이버환율 와이즈환율" — exchange rate comparison

## Workflow

### 1. Real-time P2P Price Fetching

Use Binance P2P API to get current prices:

```bash
# BUY (현지통화 → USDT) — 최고 매수가 확인
curl -s "https://p2p.binance.com/bapi/c2c/v2/friendly/c2c/adv/search" \
  -H "Content-Type: application/json" \
  -d '{"fiat":"VND","page":1,"rows":3,"tradeType":"BUY","asset":"USDT"}'

# SELL (USDT → 현지통화) — 최고 매도가 확인
curl -s "https://p2p.binance.com/bapi/c2c/v2/friendly/c2c/adv/search" \
  -H "Content-Type: application/json" \
  -d '{"fiat":"VND","page":1,"rows":3,"tradeType":"SELL","asset":"USDT"}'
```

**Parameters:**
- `fiat`: VND, PHP, INR, THB, MMK (check if supported)
- `tradeType`: "BUY" (현지통화→USDT), "SELL" (USDT→현지통화)
- `asset`: "USDT" (only works for USDT)

**Wise mid-market rate API:**
```bash
curl -s "https://wise.com/rates/live?source=USD&target=KRW"
```

**Upbit/Bithumb real-time:**
```bash
curl -s "https://api.upbit.com/v1/ticker?markets=KRW-USDT"   # NOT USDT-KRW!
curl -s "https://api.bithumb.com/v1/ticker?markets=KRW-USDT"  # NOT USDT-KRW!
```
- ⚠️ **KRW-USDT** is correct format (not USDT-KRW). Upbit/Bithumb use `BASE-QUOTE` order.

### 2. Premium Calculation

Premium = `(price_local / fx_rate) - 1` (as percentage)

Use kbizhub dashboard API for all-country premiums:
```bash
curl -s "http://localhost:3002/api/dashboard?t=$(date +%s)"
```

Or CoinGecko for direct rates:
```bash
curl -s "https://api.coingecko.com/api/v3/simple/price?ids=tether&vs_currencies=usd,krw,vnd,mmk,thb,php,inr"
```

### 3. Arbitrage Path Calculation

For a path like A→B→C→D (e.g. KRW→USDT→MMK→THB→KRW):

1. **Buy USDT in Korea**: `USDT = KRW / upbit_price`
2. **Sell USDT in Myanmar**: `MMK = USDT × mmk_rate`
3. **Convert MMK→THB**: `THB = MMK / mmk_per_thb`
4. **Send to Korea**: `KRW_final = THB × thb_krw × (1 - wise_fee)`

**Key rate sources:**
- Korea USDT price: Upbit or Bithumb API (`KRW-USDT`)
- Vietnam USDT price: Binance P2P SELL rate (`26,363 VND/USDT`)
- Wise fee: 0.5% of transfer amount
- TRC-20 transfer fee: ~$0.30 (fixed, kills small transactions)
- ExchangeRate-API FX rates: `https://api.exchangerate-api.com/v4/latest/USD`

### 4. P2P Exchange Comparison

| Exchange | Maker | Taker | VND | THB | PHP | MMK | KRW |
|:---|---|---|---|---|---|---|---|
| Binance P2P | 0% | 0.35% | ✅ high liq | ✅ | ✅ | ❌ no ads | ❌ blocked |
| Bybit P2P | 0% | 0.10% | ✅ | ✅ | ✅ | ❌ | ❌ |
| OKX P2P | 0% | 0.20% | ✅ med | ✅ | ✅ | ⚠️ low | ❌ |
| KuCoin P2P | 0% | 0.30% | ❌ | ✅ | ❌ | ❌ | ❌ |

**Key findings:**
- **MMK (Myanmar Kyat)** is NOT available on any major P2P exchange (Binance/Bybit/OKX all show 0 active MMK ads)
- **KRW** is not available on any global P2P (Korean govt regulations). Must use Upbit/Bithumb exchange
- **Bybit P2P** has lowest taker fee (0.10%) but lower liquidity
- **Binance P2P** has best liquidity across most currencies

### 5. Myanmar (MMK) Special Corridor

Since MMK has no global P2P presence, use these channels instead:

- **Spring Development Bank (SDB)** — NUG 산하 암호화폐 네오뱅크
  - MMK ↔ USDT at ~4,250 MMK/USDT (블랙마켓 환율)
  - App Store: 4.8 rating
  - MEXC exchange listed
  
- **미얀마 블랙마켓 USD** — 현금 기준 4,000~4,500 MMK/USD
  - 공식환율(2,100)의 약 2배
  
- **MMK→THB 실환율**: 785 THB ≈ 100,000 MMK
  - 공식 cross: 1 THB = 64.06 MMK (비현실적)
  - 블랙마켓 cross: 1 THB = 127.39 MMK (현실적)

### 6. Profit Calculation Template

For a `₩X` investment through a path:

```python
# Template for single-currency arbitrage
krw_start = 10_000_000
usdt_bought = krw_start / upbit_price  # Step 1
usdt_transferred = usdt_bought - trc20_fee  # Step 2 (TRC-20: ~$0.30-1.00)
local_received = usdt_transferred * p2p_sell_rate  # Step 3
krw_final = local_received * local_to_krw * (1 - wise_fee)  # Step 4
profit_pct = (krw_final / krw_start - 1) * 100
```

### 7. Common Pitfalls

- **VND→USD→KRW double-conversion**: Adding a VND→USD step adds 1.5% bank spread, killing the arbitrage. Always convert VND→KRW directly via Wise if possible.
- **TRC-20 fixed fee**: $0.30-1.00 per transfer. For amounts under ₩100,000, this fee eats all profit.
- **P2P 스프레드 중첩**: Each buy/sell hop adds 0.3-1.5% spread. Minimize hops.
- **Binance P2P KRW**: Not available. Must use Upbit/Bithumb exchange trading.
- **MMK 유동성 부족**: None of the major P2P exchanges support MMK. Must use SDB or local channels.
- **환율 출처 불일치**: Naver 매매기준율(1,534.50) ≠ ExchangeRate-API(1,551.57) ≠ Wise mid-rate(1,533.75). Always specify which rate used.

### 8. Best Known Paths (₩10M 기준)

| 경로 | 수익률 | 실행난이도 |
|:---|---:|:---:|
| 한국→인도 (Upbit→Binance P2P INR) | **+6.5%** | ⭐⭐⭐ | 
| 한국→미얀마→태국→한국 (USDT→SDB→THB) | **+4.7%** | ⭐⭐⭐⭐ |
| 한국→필리핀 (Upbit→Binance P2P PHP) | **+2.6%** | ⭐ |
| 한국→베트남 (Upbit→Binance P2P VND) | **+2.2%** | ⭐ |
