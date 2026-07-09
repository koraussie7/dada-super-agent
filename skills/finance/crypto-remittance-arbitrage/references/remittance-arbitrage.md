---
name: remittance-arbitrage
description: Multi-currency remittance cost analysis and crypto/USDT arbitrage calculations — premium arbitrage, Wise vs bank rate comparison, multi-step currency chain profit/loss.
---

# Remittance & Arbitrage Calculator

Calculate profit from cross-border USDT/crypto arbitrage and compare remittance costs. Used for Korea→Vietnam, Korea→Myanmar→Thailand→Korea, and similar multi-currency chains.

---

## Triggers

Load this skill when the user asks to:
- Calculate profit from buying USDT in one country and selling in another
- Compare Wise vs Naver/은행 exchange rates
- "수익율 계산" for any multi-currency path
- "송금 비교" or "환율 비교"
- Evaluate P2P arbitrage opportunities
- "차익거래" calculations

---

## Methodology: Premium Arbitrage Formula

When comparing USDT prices across countries using premium data:

```
Simple arbitrage profit = (1 + premium_B/100) / (1 + premium_A/100) - 1

Where:
  premium_A = USDT premium in country A (e.g., Korea -3.26%)
  premium_B = USDT premium in country B (e.g., Vietnam +0.45%)
```

### Example
Korea (-3.26%): Buy USDT at $0.9674  
Vietnam (+0.45%): Sell USDT at $1.0045  
Profit: (1.0045 / 0.9674 - 1) = **+3.83%** (before fees)

---

## Step-by-Step: Multi-Currency Chain

For N-step currency chains (e.g., KRW→USDT→MMK→THB→KRW):

1. **Step 1: Buy USDT** — Divide starting currency by USDT local price
2. **Step 2: Sell USDT** — Multiply USDT by receiving country's USDT price (or user-specified rate)
3. **Step 3-N: Intermediate conversions** — Convert through intermediate currencies using FX rates
4. **Final step: Convert back to KRW** — Use THB/KRW, VND/KRW, etc.

### Spread & Fee Accounting

Apply these to each currency conversion leg:

| Leg | Typical Spread | Notes |
|:---|---:|:---|
| **P2P USDT buy/sell** | 0.5-1.0% | Per transaction (buy + sell = 1.0-2.0% round trip) |
| **USDT transfer** | $1-2 | TRC-20: ~$1, ERC-20: ~$5-15, BEP-20: ~$0.10 |
| **Wise remittance** | 0.5% | Fixed percentage + variable fee, mid-market rate |
| **Bank SWIFT (일반)** | 1.5-3.0% | 매매기준율 + spread |
| **Bank SWIFT (우대)** | 0.3-0.5% | Preferred customer rate |
| **은행 고정수수료** | ₩3,000-15,000 | Additional fixed fee per transaction |

### ⚠️ Pitfall: USDT Round-Trip Kills Profit

The P2P round-trip (USDT→VND→USDT→KRW) incurs spreads on BOTH the sell AND buy-back legs. This often wipes out the arbitrage profit entirely.

```python
# WRONG: Round-trip through USDT
USDT→VND (sell, 0.5% spread) → VND→USDT (buy, 0.5% spread) → USDT→KRW (sell, 0.5% spread)
Total: ~1.5-3.0% in spreads — KILLS the profit

# RIGHT: One-way conversion
USDT→VND (sell) → VND→KRW (Wise direct, 0.5% fee)
Total: ~1.0-1.5% fees — preserves profit
```

**Rule:** Avoid buying back USDT after selling it. Convert the local currency directly to KRW via Wise or a remittance app.

---

## Exchange Rate Comparison: Naver vs Wise

| Source | What It Shows | Use For |
|:---|---:|:---|
| **Wise API** | Mid-market rate (real-time) | True global interbank rate |
| **Naver 매매기준율** | Korean bank reference rate | 은행 송금/환전 계산 |
| **ExchangeRate-API** | Mid-market rate (daily) | General fallback |

### Wise API Endpoint
```
GET https://wise.com/rates/live?source=USD&target=KRW
→ {"source":"USD","target":"KRW","value":1533.95,"time":timestamp}
```

### Formula: Effective Remittance Cost
```
Wise effective rate = mid_rate × (1 - 0.005)  # 0.5% fee
Bank effective rate = naver_rate × (1 - 0.015)  # 1.5% spread (일반)
Bank preferred rate = naver_rate × (1 - 0.003)  # 0.3% spread (우대)
```

---

## Data Sources

| API | Endpoint | Use |
|:---|---:|:---|
| **Upbit** | `https://api.upbit.com/v1/ticker?markets=KRW-USDT` | Korean USDT price |
| **Bithumb** | `https://api.bithumb.com/v1/ticker?markets=KRW-USDT` | Korean USDT price (verify) |
| **CoinGecko** | `https://api.coingecko.com/api/v3/simple/price?ids=tether&vs_currencies=...` | Global USDT price per currency |
| **Bybit** | `https://api.bybit.com/v5/market/tickers?category=spot&symbol=BTCUSDT` | BTC/USDT on Bybit + 24h volume |
| **ExchangeRate-API** | `https://api.exchangerate-api.com/v4/latest/USD` | FX rates (MMK, THB, KRW, etc.) |
| **Wise** | `https://wise.com/rates/live?source=X&target=Y` | Mid-market rates (real-time) |

---

## 🐛 Known API Quirks

### Upbit/Bithumb Market Format
```
// ❌ WRONG - returns 404
https://api.upbit.com/v1/ticker?markets=USDT-KRW

// ✅ CORRECT - base currency first
https://api.upbit.com/v1/ticker?markets=KRW-USDT

// Same for Bithumb
https://api.bithumb.com/v1/ticker?markets=KRW-USDT
```

### CoinGecko MMK Support
CoinGecko DOES support `mmk` as a vs_currency:
```
https://api.coingecko.com/api/v3/simple/price?ids=tether&vs_currencies=mmk,usd
→ {"tether": {"mmk": 2098.8, "usd": 0.999521}}
```

---

## Reference: Myanmar Dual Exchange Rate

Myanmar has a dual exchange rate system:

| Rate | Value | Source |
|:---|---:|:---|
| **Official rate** | ~2,100 MMK/USD | Central Bank of Myanmar (under military junta) |
| **Black market** | ~4,000-4,500 MMK/USD | 실제 시장 (economic sanctions + currency controls) |
| **P2P USDT rate** | ~4,000-4,250 MMK/USDT | SDB(Spring Development Bank) / NUG channels |

The 4,000-4,500 range is the REAL market rate due to sanctions and the economic crisis post-coup. The official 2,100 rate is artificially maintained and not accessible for actual currency conversion.

---

## Summary Calculation Template

```python
# Template for any multi-step arbitrage
krw_start = 10_000_000    # Starting amount in KRW

# Step 1: KRW → USDT (in Korea)
usdt = krw_start / krw_usdt_rate  # e.g., 1,501

# Step 2: USDT → Local Currency (in target country)
local = usdt * local_usdt_rate     # e.g., 4,250 MMK/USDT

# Step 3: Local → Intermediate (currency conversion)
intermediate = local / local_to_inter_rate  # e.g., MMK/THB

# Step 4: Intermediate → KRW (remittance to Korea)
krw_final = intermediate * inter_to_krw_rate * (1 - remit_fee)

# Result
profit = krw_final - krw_start
print(f"Profit: ₩{profit:,} ({(profit/krw_start)*100:.2f}%)")
```
