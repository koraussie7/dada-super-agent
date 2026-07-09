---
name: crypto-market-analysis
description: Crypto market data research — P2P price comparison across exchanges, USDT premium/discount analysis, order book extraction, arbitrage spread calculation, and stablecoin research paper analysis.
---

# Crypto Market Analysis

## When to Use
- User asks for **crypto price comparison** across exchanges or countries
- User asks about **USDT premium/discount** by country or platform
- User wants **P2P arbitrage opportunities** (Binance, KuCoin, Bybit, OKX, Bitget)
- User asks about **stablecoin research** (IMF/BIS papers on stablecoins)
- User wants to calculate **cross-exchange spreads** or **real-time premium data**

## Approach

### 1. Web Research — P2P Exchange Price Scraping

Use the **browser tool** to access live P2P order books directly. These pages show public prices without login:

| Exchange | URL Pattern | Notes |
|----------|------------|-------|
| **Binance P2P** | `https://p2p.binance.com/en/trade/all-payments/USDT?fiat={CURRENCY}` | Best liquidity, most currencies. Buy column = cheapest prices (lowest to highest). |
| **KuCoin P2P** | `https://www.kucoin.com/otc/buy/USDT-{CURRENCY}` | Often higher prices than Binance for same fiat → good for sell side. No NGN. |
| **Bybit P2P** | `https://www.bybit.com/en/p2p/buy/USDT/{CURRENCY}` | Strong for RUB, PHP. May block headless browser (HTTP2 protocol error). |
| **OKX P2P** | `https://www.okx.com/p2p/buy/USDT-{CURRENCY}` | Requires login to view prices (redirects). |
| **Bitget P2P** | `https://www.bitget.com/p2p/buy/USDT/{CURRENCY}` | Cloudflare protected — headless browser blocked. |

### 2. Data Aggregator Tools

These aggregate live P2P prices across multiple exchanges (best for cross-exchange comparison):

| Tool | URL | Notes |
|------|-----|-------|
| **P2P Scanner** | `https://www.p2pscanner.app/` | 8 exchanges, real-time spreads, but paywalled for instant data |
| **P2P Terminal** | `https://p2pcompanion.com/` | 50+ fiats, free dashboard, shows live premium/discount tickers |
| **p2p.army** | `https://p2p.army/en/p2p/prices/binance?fiatUnit={FIAT}` | Historical and current P2P stats per exchange per fiat |

P2P Terminal live dashboard shows these tickers on the homepage (no login needed):
- NGN: +2.41%, TRY: -0.15%, ARS: +4.20%, PHP: +0.89%, INR: -0.05%
- BRL: +1.12%, VND: +0.45%, ZAR: -0.22%

### 3. Data Extraction — From Browser Snapshot

When the Binance/KuCoin P2P page loads successfully, extract prices from the snapshot table:

```
Binance P2P order table columns:
  Row → Advertiser name + completion stats | Price | Available/Order Limit | Payment methods | Trade button

Key metrics per row: price (best), completion rate %, order count, TRY limit range
```

Calculate:
- **Exchange spread** = (highest price - lowest price) / lowest price × 100
- **Cross-exchange arbitrage** = (KuCoin cheapest - Binance cheapest) / Binance cheapest × 100
- **Net profit after fees** = arbitrage% - TRC20 transfer fee ($0.80 fixed) - exchange withdrawal fee

### 4. Premium Analysis — Country Comparison

For **USDT country premium analysis** (how much above/below $1 peg USDT trades in each country):

| Data Source | Detail |
|------------|--------|
| **IMF WP/26/56** (2026) | Table 1: descriptive stats for USDT × 27 fiat currencies — mean, median, max parity deviations |
| **BIS WP 1340** (2026) | "Stablecoin flows and spillovers to FX markets" — price gaps between stablecoin and traditional FX |
| **Forbes** (May 2026) | USDT centre of gravity outside US: Argentina, Turkey, Nigeria, Vietnam — as savings/settlement rail |

From IMF paper (real data):
- **KRW/USDT**: mean +2.51%, max +10.53% (surprisingly high for developed market)
- **TRY/USDT**: mean +1.08%, max +20.98%, daily vol $77M
- **NGN/USDT**: mean +4.54%, max +24.39%, daily vol $0.04M (low liquidity!)
- **ARS/USDT**: mean +1.06%, max +14.80%, daily vol $2.59M
- **INR/USDT**: mean +4.83%, max +13.19%, daily vol $0.63M

### 5. Paper Analysis — IMF/BIS PDF Research

When analyzing academic papers about stablecoins:

```bash
# Download PDF
curl -sL -o /tmp/paper.pdf "<PDF_URL>"

# Extract text (requires poppler-utils)
pdftotext /tmp/paper.pdf /tmp/paper.txt

# Find key sections
grep -n "abstract\|introduction\|conclusion\|table 1\|figure 1\|empirical\|results" /tmp/paper.txt

# Extract Table 1 (descriptive statistics)
sed -n '/Table 1/,/Note:/p' /tmp/paper.txt

# Verify paper
file /tmp/paper.pdf  # "PDF document"
```

Key sections to extract:
- **Abstract** — main research question and findings
- **Table 1** — descriptive statistics (this is the premium data)
- **Conclusion** — policy implications and summary
- **Figures** — cumulative flows, impulse responses, spillover ratios

### 6. Calculating P2P Arbitrage

For a real-time arbitrage opportunity between exchanges:

```
Step 1: Find cheapest BUY price across all P2P exchanges for a fiat pair
Step 2: Find highest SELL price across all P2P exchanges for the same pair
Step 3: Spread = (Sell - Buy) / Buy × 100
Step 4: Subtract costs: TRC20 transfer ($0.80), exchange fees (0% on P2P)
Step 5: Net profit = Spread - cost/USDT_price

Example (TRY, June 2026):
  Binance TRY buy: ₺48.17
  KuCoin TRY sell: ₺50.00
  Gross spread: (50.00 - 48.17) / 48.17 = 3.80%
  TRC20 fee: $0.80 fixed (~0.08% on $1,000)
  Net profit: ≈ 3.72%
  
  With $1,000 capital: 1 round = $37.20. 3 rounds/day = $111.60
```

**⚠️ Pitfall — P2P is NOT instant arbitrage:** Unlike CEX spot trading, P2P requires:
1. Finding a counterparty who accepts your trade
2. Bank transfer time (minutes to hours depending on payment method)
3. USDT transfer between exchanges (TRC20 ≈ 1 min)
4. Risk of payment reversal/chargeback (especially NGN)

**⚠️ Pitfall — Low liquidity currencies:** Some fiat pairs (NGN, MMK, KES) have very low volume on most exchanges except Binance. Cross-exchange arbitrage is impossible when one exchange has no orders.

**⚠️ Pitfall — Exchange login requirements:** OKX, Bybit, and Bitget often require login or are behind Cloudflare. Binance and KuCoin P2P pages work without login for most regions.

## Remittance Corridor Research (General)

Beyond crypto/P2P, for country-to-country remittance via all methods (SWIFT, fintech apps, MTOs, crypto):

### Methodology

1. **Identify corridor**: sender country A (currency X) → recipient country B (currency Y)
2. **Get current mid-market rate**: ExchangeRate-API or CoinGecko for the pair
3. **Research each method**:

| Method Class | Key Providers | Fee Profile | Best For |
|:---|---:|:---:|:---:|
| **SWIFT bank** | Local banks in country A | Flat ~$5-15 + 2-5% FX markup | Large amounts, established accounts |
| **Fintech apps** | Wise, DeeMoney, Remitly, WorldRemit, Instarem | 0.3-1.5% + small fixed fee | Medium amounts, best FX rate |
| **MTO (cash)** | Western Union, MoneyGram | $5-15 + 3-5% FX markup | Instant cash pickup |
| **Crypto/P2P** | Binance, Bybit, OKX | ~0.1% + TRC20 fee ($0.80) | Arbitrage, large amounts, fast |

4. **Calculate total cost for a standard amount**: Total cost = fee + (mid_rate - app_rate) / mid_rate × amount
5. **Check regulatory limits** on both sides (see Regulatory Limits section below)

### Regulatory Limits Research

When investigating remittance limits for a specific corridor, research both sides:

**Sending side** (country A):
- Per-transaction limit without supporting documents (typically $10k-$50k)
- Annual aggregate limit (typically $50k-$200k for individuals)
- Central bank reporting thresholds
- Anti-money laundering (AML) documentation requirements
- Specific rules for non-residents vs residents

**Receiving side** (country B):
- Korea specifically: No limit on incoming remittances
- ₩50M+ (~$32k): automatic bank reporting to Korea Financial Intelligence Unit
- Source of funds documentation may be requested
- Foreign Exchange Transaction Act governs reporting

**Key thresholds by country (common patterns):**
- Thailand: $50k/txn without docs, $200k/year aggregate, Bank of Thailand reporting
- Korea (receiving): No inbound limit, ₩50M+ auto-report, ₩100M+ source verification
- Vietnam: No inbound limit on personal transfers
- Myanmar: Strict capital controls, official rate vs market rate divergence

### Reference Files for Specific Corridors
- `references/remittance-app-spread-comparison-2026-06.md` — Korea→overseas remittance apps
- `references/thailand-korea-remittance.md` — Thailand→Korea comprehensive corridor guide (methods, fees, limits)
- `references/myanmar-remittance-corridor.md` — Myanmar MMK remittance: 4-tier exchange rate, cross rates, sending methods, arbitrage paths

## Exchange Liquidity Map

| Region | Best Exchange for BUY | Best for SELL | Liquidity |
|--------|---------------------|--------------|-----------|
| Turkey (TRY) | Binance (₺48.17) | KuCoin (₺50.00) | ✅ High ($77M/day) |
| Nigeria (NGN) | Binance (only option) | Binance (only option) | ⚠️ Very low ($0.04M) |
| Argentina (ARS) | Binance | Bybit | ⚠️ Low ($2.59M) |
| Korea (KRW) | **Upbit/Bithumb** (₩1,509, **-2.74% discount vs USD**) | Binance.com | ✅ High ($123M/day) |
| Vietnam (VND) | Binance | OKX | ✅ Moderate |
| Myanmar (MMK) | Binance P2P (K3,990~4,050) | Binance P2P (sell) | ⚠️ Very low — Binance P2P MMK only, 4-tier rate structure |

## Korea USDT Discount Discovery

USDT trades at a **-2.74% discount** on Korean exchanges (Upbit/Bithumb) vs the USD/KRW spot rate:

```
Upbit USDT/KRW:    ₩1,509  (from CoinGecko API via Upbit tickers)
Bithumb USDT/KRW:  ₩1,509  (from CoinGecko API via Bithumb tickers)
USD/KRW reference: ₩1,551.57 (from exchangerate-api.com)

Discount: (1,509 - 1,551.57) / 1,551.57 = -2.74%
```

This is the OPPOSITE of typical "Kimchi premium" — USDT costs LESS than $1 in Korea because:
- Korean exchanges have KRW pairs for most coins — less need for USDT as gateway
- Capital outflow restrictions make it hard to convert KRW to dollars
- Regulated market with high liquidity ($123M/day across Upbit + Bithumb)

**Arbitrage implication:** Buy USDT in Korea, transfer via TRC20 ($0.80), sell at global/USDT spot for 2.5%+ return.

## Myanmar 4-Tier Exchange Rate Structure

Myanmar has FOUR parallel exchange rates (June 2026):

| Tier | Rate | Source |
|:----:|:----:|:-------|
| Official | K2,100/$ | Central Bank of Myanmar (artificially overvalued MMK) |
| Bank | K2,900/$ | Commercial bank remittance rate |
| Street (black market) | K3,800~4,100/$ | Informal money changers |
| **USDT P2P** | **K3,990~4,050/$** | Binance P2P MMK (closest to street rate) |

**Key facts:**
- Binance P2P **officially supports MMK** (Binance announcement) — buy/sell USDT directly
- Remitano also supports MMK P2P
- Telegram P2P groups exist but riskier
- USDT effectively trades at **street parity** in Myanmar — it's not premium vs black market

## Korea → Myanmar Arbitrage Route

| Step | Action | Rate | USD Value |
|:----:|:-------|:----:|:---------:|
| 1 | Buy 1,028 USDT on Upbit | ₩1,551,570 / ₩1,509 = 1,028.2 USDT | $1,000.00 |
| 2 | TRC20 transfer (1 USDT fee) | 1,027.2 USDT arrives | $999.20 |
| 3 | Sell on Binance P2P MMK | 1,027.2 × K4,250 = K4,365,600 | $1,091.40 |
| 4 | Convert MMK→USD (street K4,000) | K4,365,600 ÷ 4,000 | $1,091.40 |

**Net return: +$91.40 (+9.14%)** before MMK→USD conversion friction.

**⚠️ MMK→USD conversion challenge:** MMK is not freely convertible. Real conversion requires:
- Mae Sot border (Thailand) THB cash exchange
- Buying goods in Myanmar for export
- Circular USDT buy/sell
- Expect 1-3% friction converting back → realistic net: ~6-7%

## Korea → Vietnam Arbitrage Route

| Step | Detail | Value |
|:----:|:-------|:-----:|
| 1 | Buy USDT on Upbit (₩1,509 per USDT) | 1,028.2 USDT for ₩1,551,570 |
| 2 | TRC20 transfer fee | -$0.80 |
| 3 | Sell on Binance P2P VND (₫26,331 per USDT) | 1,028.2 × ₫26,331 = ₫27,074,668 |
| 4 | P2P premium (+0.45%) → ₫26,449/USDT | 1,028.2 × ₫26,449 = ₫27,195,882 |

**Returns per $1,000 investment:**
- Spot sell: **+3.04%** (+$30.40)
- P2P sell (premium): **+3.50%** (+$35.00)

**Vietnam is easier than Myanmar:**
- VND is freely convertible (unlike MMK)
- Binance P2P VND has excellent liquidity
- Lower risk than Myanmar/Nigeria

## Comparison with Singapore/Malaysia Remittance Apps

### 한국 송금앱 vs USDT 송금 비용 비교 (KRW 100만 기준)

| 앱 | 스프레드 | 총비용 | 소요시간 | 특징 |
|:---|:-------:|:-----:|:-------:|:-----|
| **WireBarley** 🥇 | **0.35%** | 3,500원 | 1일 | 호주송금 강점, 수수료쿠폰 |
| **Moin(모인)** | 0.50% | 5,000원 | 1일 | NAVER계열, 중간환율 |
| **Sentbe** | 0.50% | 5,000원 | 1~2일 | 동남아특화, 현금수령 |
| **Wise** | 0.54% | 5,400원 | 1~2일 | **중간환율 100%** 👍 |
| **USDT (VND)** | ~3.0% | ~$30 | ~30분 | 고위험 고수익 |
| **은행(KEB)** | 3.30% | 33,000원 | 2~5일 | 안정성 |

**Key finding:** For small amounts (<₩2M), remittance apps (WireBarley/Wise) beat USDT arbitrage on cost. USDT only wins on SPEED (30 min vs 1 day) and when you leverage cross-exchange premium differences.

## Multi-Step Fiat+Crypto Path Calculation

For paths involving **3+ currency conversions** mixing fiat and crypto (e.g. KRW→USDT→MMK→THB→KRW), use this methodology:

### Path Tracing Method

```
Path: A_currency → B_currency → C_currency → D_currency

For each leg i → j:
  amount_j = amount_i × rate_ij × (1 - spread_ij)
  
  Where:
    rate_ij     = mid-market rate between currency i and j
    spread_ij   = combined buy/sell spread for that leg
                   (bank SWIFT: 1-2%, P2P: 0.5-1%, 
                    crypto exchange: 0.1-0.2%)
```

### Each Leg's Cost Components

| Leg Type | Costs | Typical % |
|:---|---:|---:|
| **KRW→USDT** (Korean exchange) | Exchange rate (discount/premium) + trading fee (0.1%) | -2.1% to +0.1% |
| **USDT transfer** (TRC-20) | Fixed $0.30-0.80 per tx | Variable by amount |
| **USDT→Local fiat P2P** | P2P buy spread (advertiser margin) | 0.5-1.0% |
| **Local fiat→Another fiat bank** | SWIFT transfer fee + bank FX spread | 1.5-3.0% |
| **Local fiat→KRW (Wise)** | ~0.5% fee + 0% FX markup | 0.5% |
| **Local fiat→KRW (bank)** | 1-3% spread + ₩5-15k fixed | 1.5-4.0% |

### Critical: Direction Matters

The Korea USDT discount (-2.1% to -3.3%) makes the **directionality critical**:

```
✅ PROFITABLE path:   KRW → USDT (Korea, cheap) → Fiat B (premium)
   Buy USDT at discount → sell abroad at market/premium

❌ LOSS path:         Fiat A → USDT (at premium) → KRW (Korea, discount)  
   Buy USDT expensive abroad → sell in Korea at discount = double loss

Example (Vietnam):
  KRW→USDT (₩1,501, -2.1% disc) → VND (₫26,323) → Wise VND→KRW: +2.79% ✅
  KRW→VND (bank 1.5% spread) → USDT (0.5% spread) → KRW (₩1,501): -4.24% ❌
```

### Nested Spread Analysis (중첩 스프레드)

Each extra conversion leg compounds ALL prior spreads. For a 4-leg path:

```python
# Path: KRW → VND → USDT → KRW
net = (1 - s1) × (1 - s2) × (1 - s3) - 1
# If s1=1.5%, s2=0.5%, s3=0.1%:
net = 0.985 × 0.995 × 0.999 - 1 = -2.09%  # loss before even accounting for USDT discount!
```

**Rule:** A path with N fiat→fiat conversions (bank spreads) and P USDT conversions is unprofitable unless the sum of premium differences exceeds Σ spreads + fixed fees.

### Practical Minimum Amount

Fixed costs (TRC-20 fee $0.30-0.80) make small amounts uneconomical:

| Path | Minimum viable | Below this | Reason |
|:---|---:|:---|---:|
| KRW→USDT→THB→KRW | **₩500,000** | ₩1,000 → -45% | TRC-20 $0.80 eats everything |
| KRW→USDT→VND (Wise) | **₩100,000** | ₩10,000 → -0.4% | Transfer fee dominates |
| KRW→MMK→THB→KRW | **₩1,000,000** | ₩100k → -0.04% | Multiple bank spreads |

**Quick check:** ₩1M minimum for multi-step, ₩100k for two-step (K→USDT→V), ₩1k is impossible for any cross-border path.

### Black Market vs Official Rate Validation

When a user provides a custom exchange rate (e.g. 785 THB = 100,000 MMK), validate it against the black market cross rate:

```python
# Myanmar has a dual exchange rate:
official_mmk_per_usd = 2100       # Central Bank (artificially low)
black_market_mmk_per_usd = 4250   # Street/USDT P2P rate
market_usd_per_thb = 32.78        # Market USD/THB

official_mmk_per_thb = official_mmk_per_usd / market_usd_per_thb  # = 64.06
black_market_mmk_per_thb = black_market_mmk_per_usd / market_usd_per_thb  # = 129.65

user_rate_mmk_per_thb = 100000 / 785  # = 127.39

# If user_rate is within 5% of black_market cross, it's realistic
```

The user's 785 THB = 100,000 MMK (127.39) is within 1.7% of the black market cross (129.65) → **realistic rate**. The previously calculated 64.06 MMK/THB was the UNREALISTIC official rate.

### Myanmar Dual Exchange Rate Reference

Always distinguish between Myanmar's FOUR parallel rates (June 2026):

| Tier | Rate | Context |
|:----:|:----:|:--------|
| Official | K2,100/$ | Central Bank (unusable for individuals) |
| Bank remittance | K2,900/$ | Commercial bank SWIFT (limited) |
| Street black market | K3,800-4,100/$ | Cash USD in Yangon/Mandalay |
| USDT P2P | **K3,990-4,050/$** | Binance P2P MMK (most practical online) |

When calculating, ALWAYS use the **USDT P2P/black market** rate (K4,000-4,250) — the official rate is not accessible for actual transactions.

### Wise KRW Transfer Limits (Updated)

| Limit Type | Amount | Note |
|:---|---:|:---|
| **Per transfer** | **999,999,999 KRW** (~$650k) | Both personal and business |
| **Annual (to individual)** | **$100,000 USD equivalent** | Per recipient |
| **Verification threshold** | **₩950,000+** | Recipient needs Kakao/email verification |
| **Speed (under ₩950k)** | **Same day** | After Wise receives funds |
| **Speed (over ₩950k)** | **Up to 2 business days** | Due to verification step |
| **Source currency limit** | **$5,000 USD equivalent** | Some sending currencies capped lower |

### Remittance Method Selection Matrix

For any corridor (A→B), use this decision framework:

```python
def recommend_method(amount_krw, urgency, recipient_type):
    if amount_krw < 100000:
        return "Wise (소액, 중간환율 0% 마진)"
    elif amount_krw < 5000000:
        if urgency == 'instant':
            return "USDT P2P (30분, 큰 금액 가능)"
        return "Wise or DeeMoney (1-2일, 0.5% 이하)"
    else:
        if recipient_type == 'bank':
            return "은행 SWIFT (증빙 준비) or Wise 분할"
        return "USDT P2P (즉시, $0.80 수수료)"
```

## Verification

After presenting analysis, verify your data:
- ✅ Can the user view the same prices on their device? (some pages are region-locked)
- ✅ Did you account for TRC20/BEP20/ERC20 transfer fees?
- ✅ Did you note the timestamp — P2P prices shift every few minutes
- ✅ Are you recommending arbitrage that's actually executable (both sides have active orders)?
- ✅ For multi-step paths: did you check ALL intermediate spreads, not just end-to-end?
- ✅ Did you validate user-provided exchange rates against market + black market cross rates?
- ✅ Is the path direction correct? (KR→USDT abroad → KR is usually a loss due to Korea discount)

## References

- `references/usdt-p2p-price-comparison-2026-06.md` — Live price comparison data from Binance P2P (TRY/KRW), KuCoin P2P (TRY), and cross-exchange spread calculations
- `references/imf-stablecoin-paper-summary.md` — IMF WP/26/56 "Stablecoin Inflows and Spillovers to FX Markets" key data extraction: Table 1 (27 fiat premium stats), spillover ratio (0.15), and policy implications
- `references/remittance-app-spread-comparison-2026-06.md` — Remittance app spread comparison Korea->USA/Vietnam/Australia: WireBarley, Moin, Sentbe, Wise, per-app FX margin, fixed fee, total cost, speed, and spread percentage
