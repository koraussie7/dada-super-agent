---
name: ecommerce-research
description: >-
  Market research for e-commerce and dropshipping — target demographics,
  product trends, Google Trends navigation, global market data (penetration
  rates by country), payment/logistics infrastructure assessment, and
  platform strategy comparison (marketplace vs standalone store).
---

# E-Commerce & Dropshipping Market Research

## When to Use
- User asks about **dropshipping** viability or product selection
- User asks about **ecommerce market** data (sizing, penetration, growth)
- User asks about **Google Trends** for shopping/market analysis
- User asks about **platform choice** (Shopee, Shopify, TikTok Shop, Lazada)
- User asks about **cross-border selling** or **global expansion**
- User asks about **consumer trends** in a specific country or demographic

## Workflow

### 1️⃣ Define the Target
Capture from the user:
- **Geography**: country, city (e.g. Da Nang, Vietnam)
- **Demographic**: age group (10s-20s), income level
- **Product category**: fashion, K-beauty, electronics, accessories
- **Platform**: marketplace (Shopee, Amazon) vs standalone (Shopify)

### 2️⃣ Google Trends Analysis
Navigate to Google Trends in the browser:

```
https://trends.google.com/trending?geo=VN    (Vietnam)
https://trends.google.com/trends/explore      (Explore for custom terms)
```

**Key interactions:**
- Change country: URL param `geo=VN` / `geo=KR` / `geo=AU` / `geo=US`
- Search terms: type in the searchbox and press Enter
- Category filter: click "All categories" button to see Shopping/Beauty/etc
- Time period: dropdown for 7d / 30d / 12m / 5y
- Web Search dropdown: switch to "Google Shopping" for shopping-specific data
- Rising queries section: shows +500% / +140% trends

**Pitfalls:**
- Google rate-limits aggressively (HTTP 429). If hit, wait and retry with a different page.
- Ref IDs change on every page load — always get a fresh snapshot before clicking.
- Google Trends defaults to the detected location (e.g. Germany), always verify the geo.
- City-level (Da Nang) isn't available — use country-level (Vietnam) instead.

### 3️⃣ Multi-Angle Web Research
Run **parallel web_search** with 3-5 different query angles simultaneously:

```python
# Pattern: same topic, different angles
search_1 = "Da Nang Vietnam youth shopping trends 2026"
search_2 = "xu hướng mua sắm giới trẻ Đà Nẵng 2026"   # Vietnamese
search_3 = "Gen Z Vietnam fashion beauty skincare trending 2026"
search_4 = "Shopee Vietnam best selling products 2026"
search_5 = "dropshipping Vietnam suppliers K-beauty fashion"
```

- Always include **local language search** (Vietnamese, Korean, etc.)
- Look for **numeric data** (percentages, dollar amounts, market sizes)
- Cross-reference 2-3 sources before presenting as fact

### 4️⃣ Market Sizing & Penetration Data
Global e-commerce penetration rates (as of 2026):

| Tier | Penetration | Countries |
|:----:|:----------:|:----------|
| 🥇 High | 30-47% | China (47%), Indonesia (32%), UK (31%), South Korea (30%) |
| 🥈 Medium | 15-22% | Germany (22%), Japan (20%), US (18%), Australia (17%), France (16%), Canada (15%) |
| 🥉 Emerging | 10-14% | Vietnam (13%), Thailand (12%), Philippines (11%), Malaysia (11%), India (10%) |
| 🌱 Developing | 3-10% | Mexico (9%), South Africa (6%), Nigeria (3%) |

See `references/global-ecommerce-penetration-2026.md` for full country-level detail.

**Dropshipping-specific stats:**
- Global dropshipping market: **$590B** (2026), CAGR 22-25%
- Dropshipping = **6.5%** of all online retail
- **2.77B** online shoppers worldwide
- Southeast Asia e-commerce: **$234B** GMV, 18% YoY growth, but only **12.8%** retail penetration

### 5️⃣ Infrastructure Assessment
Before recommending dropshipping, check:

| Factor | Ask / Verify |
|:------|:-------------|
| 💳 **Payment** | Credit card penetration? COD dominance? e-Wallet usage? |
| 📦 **Logistics** | National postal reliability? Marketplace shipping (e.g. Shopee SPX)? |
| 🤝 **Trust** | Marketplace buyer protection vs standalone site skepticism |
| 📱 **Mobile** | App-first or web-first? WhatsApp/Zalo communication? |
| 💰 **Tariffs** | Import duties, de minimis thresholds, recent changes |

### 5.5 🇻🇳 Vietnam Youth Market — Da Nang In-Depth

When researching the Vietnamese youth market (especially Da Nang or other tier-2 cities):

See `references/vietnam-youth-market-da-nang.md` for:
- Specific trending products with price points (fashion 63%, K-beauty 50%, accessories 40%)
- Channel preference by age group (TikTok Shop vs Shopee vs Lazada)
- Da Nang offline shopping hotspots
- Payment/Cash-on-Delivery dynamics specific to Vietnam
- Profit margin estimates per price tier

**Key Vietnam youth market signals:**
- TikTok Shop drives impulse purchases for 10-22 age group
- K-Beauty dominates skincare (Some By Mi, Anua Heartleaf are #1 performers)
- Price point ceiling ~300K VND ($12) for unplanned buys
- Shopee is the gateway — standalone stores face high COD abandonment risk

### 7.5 ✅ Premium Brand Aggregation Strategy (Multi-Brand Curator Model)

When the user asks about selling **multiple premium/luxury brands** on a personal website (aggregator/curator model):

**The model:**
```
User's idea: AI continuously monitors trending premium brands → auto-lists on personal website → dropships on order
```

**Legal/IP Reality Check (critical — this is the #1 reason this model fails):**

| Brand Tier | Examples | Dropship without authorization? |
|:----------|:---------|:-------------------------------|
| 🔴 Luxury | Gucci, Prada, LV, Dior, Chanel, Hermès | **Impossible** ❌ — brand will sue immediately |
| 🔴 Premium | Nike, Adidas, Gentle Monster | **Only via authorized dealer agreements** ❌ |
| 🟡 Contemporary | Some By Mi, COS, & Other Stories | **Partially possible** ⚠️ — depends on distributor contracts |
| 🟢 Independent/Local | Vietnamese local brands | **Freely possible** ✅ — approach for wholesale |

**🇻🇳 Vietnam's 2026 Amended IP Law (effective April 1, 2026):**
- Trademark protection **significantly strengthened**
- Unauthorized selling of branded goods = fines up to **500M VND (~$20,000)**
- Goods can be seized and destroyed
- Websites can be blocked
- Criminal charges possible for repeat/serious violations
- Brands like Nike, Adidas, LVMH have dedicated enforcement teams in Vietnam

**Three legal pathways to sell premium brands:**

1. **Authorized Reseller Partnership** (safest)
   - Apply to brand/distributor for wholesale/reseller account
   - Requires minimum order quantities (MOQ)
   - Full legal protection + brand marketing support
   - Start with: local Vietnamese brands first (lower barrier)

2. **Gray Market / Parallel Import** (risky)
   - Buy authentic products overseas → resell in Vietnam
   - Pros: authentic goods, First Sale Doctrine
   - Cons: brand can track and block you, no warranty support, Vietnam IP law 2026 makes this harder

3. **Premium Resale / Vintage** (legally safest for luxury)
   - Authenticated pre-owned goods
   - Fully legal (personal property transfer)
   - Growing trend in Vietnam
   - Model: "The RealReal / Vestiaire Collective" style

**The smart alternative — "Trend-Informed Product Development" instead:**

```
Instead of:  Unauthorized brand reselling (illegal)
Instead of:  Selling counterfeit (illegal + dangerous)

Do this instead:
  AI monitors what's trending (brands, styles, keywords)
  → Identifies product gaps and design directions
  → Sources via local OEM/private label
  → Sells under YOUR OWN brand at 50-70% margins
  → Zero legal risk, full brand ownership
```

This turns the AI trend monitoring from a sourcing tool into a **product development intelligence system** — the same data the aggregator model uses, but applied legally.

### 7.6 🎬 Korean Dropshipping YouTube Case Study Methodology

When the user shares a Korean dropshipping/e-commerce YouTube video (common pattern: "former civil servant turned 100B KRW seller" interview format):

**Step-by-step transcript analysis workflow:**

1. **Fetch transcript** with fallback:
   ```bash
   python3 SKILL_DIR/../youtube-content/scripts/fetch_transcript.py "URL" --language ko,en
   # If fails, retry without --language to get any available transcript
   ```

2. **Extract the core business model:**
   - Product sourcing: (global crawling, China 1688, AI image search)
   - Sales platform: (Coupang, Naver, Shopee, personal site)
   - Automation tools: (crawlers, AI content generators, analytics dashboards)
   - Logistics model: (dropshipping, Rocket Growth, direct fulfillment)
   - Monthly revenue scale and key metrics

3. **Translate each component to the user's target market (Vietnam):**
   - Korean logistics (Coupang Rocket Growth) → Vietnamese equivalent (Shopee SPX, GHN, Giao Hang Nhanh)
   - Korean payment (100% card) → Vietnam (60-70% COD)
   - Korean legal framework → Vietnam 2026 IP Law

4. **Extract market-agnostic universal lessons:**
   - Data-driven product selection ("팔리는 것만 남겨라" — keep only what sells)
   - Automation economics ("수동 208일 → 자동 1일" — 208 manual days becomes 1 day automated)
   - No emotional attachment ("내 상품을 사랑하지 마라" — don't love your products)
   - AI for content creation (5-minute product page generation)
   - The "sand sifting for gold" approach: list everything → let data reveal winners → scale those

**Common pitfalls in analyzing Korean case studies:**
- Don't assume Korea's infrastructure (100% card, nationwide next-day delivery) exists in Vietnam
- Don't take revenue numbers at face value — Korean YouTube "dropshipping guru" content often exaggerates
- Do note that both Korean examples in this session were former civil servants (공무원) — which is a storytelling trope, not a requirement for success
- Do extract specific tools mentioned (소싱라이프, 미리캔버스 AI, 제디터, 쿠팡윙 데이터) — these may have Vietnamese equivalents

### 7.7 🤖 AI + Human-in-the-Loop Curation Strategy

For users who want AI to handle the "always-on searching" of premium/trending products:

**Recommended architecture:**
```
AI Agent (cron job, runs daily):
  → Searches trends data (Google Trends, TikTok, Shopee hot items)
  → Identifies rising products with supporting data
  → Generates product brief: name, category, price point, trend trajectory
  → Saves to review queue

Human (you, 15 min/day):
  → Reviews AI recommendations
  → Approves/rejects based on brand authenticity, IP risk, supplier reliability
  → Authorized picks → upload to store
```

This is the **curated aggregation** model — AI does the heavy lifting, human does the final legal/compliance check. It's the same speed as full automation but without the IP liability.

| Criterion | 🏪 Marketplace (Shopee, Amazon) | 🌐 Standalone (Shopify, WooCommerce) |
|:----------|:-------------------------------:|:-----------------------------------:|
| Best for | Local/regional, low trust, COD markets | High-trust markets (US/EU/AU), branded goods |
| Startup cost | Free | $39-299/mo + marketing |
| Traffic source | Built-in (72M+ on Shopee) | Must self-acquire via ads |
| Customer data | Platform-owned | You own it |
| Logistics | Platform-provided (Shopee SPX) | Self-arranged |
| Margins after fees | 10-15% platform fee | 2.9% + $0.30 (Stripe) + app costs |

**Hybrid recommendation:** Start on a marketplace to validate product/market fit, then expand to a standalone store using proven product data.



### 8️⃣ Hybrid Strategy: Marketplace → Standalone

The recommended progression for emerging markets (Vietnam, Thailand, Philippines):

```
Stage 1: Marketplace First (3-6 months)
  ✅ Free to start, built-in traffic
  ✅ COD handled by platform (Shopee SPX)
  ✅ Test product-market fit with zero risk
  ✅ Collect sales data → identify winners

Stage 2: Data Handoff
  ✅ Best-sellers identified
  ✅ Customer reviews and feedback
  ✅ Optimal price points and margins known

Stage 3: Standalone Store Launch
  ✅ Proven products only (no guessing)
  ✅ Brand building on your own site
  ✅ Higher margins (no platform fee)
  ✅ Customer data ownership
  ✅ Retarget marketplace buyers via packaging inserts
```

**When NOT to start standalone (Vietnam context):**
- Target demographic is 10s-20s (app-first, trust marketplace buyer protection)
- COD dominates checkout preference (60-70% of transactions)
- You have no ad budget ($500+/month minimum)
- Products are low-price ($5-15) — ad cost exceeds product margin

### Cross-Platform Price Comparison

When the user asks to **compare prices across sourcing platforms (1688, AliExpress, CJ Dropshipping) and selling platforms (Shopee, Lazada)**:

**3-step methodology:**
1. **Collect product-level prices** from each source via web_search + browse
2. **Add estimated shipping** from source country (China) to target country (SE Asia, US, etc.)
3. **Compute total landed cost → compare to Shopee retail → margin analysis**

**Shipping cost references (500g baseline):**
- USA: $9-12 (7-17 days via CJ Dropshipping)
- Europe: $7-10 (6-18 days)
- SE Asia (Vietnam/Thailand/Malaysia): $4-7 (4-10 days)
- Philippines/Indonesia: $5-8 (5-12 days)

See `references/platform-price-comparison.md` for full category-level tables including:  
See `references/high-margin-dropshipping-products.md` for a curated TOP 10 list of highest-margin dropshipping products with verified costs, shipping, and margin analysis (pet brush 75%, LED mask 62%, portable blender 68%, etc.) — includes 🇦🇺 Australia minimum viable price floor rule.
- Smartphone accessories (TWS earbuds, cases, screen protectors)
- Fashion/apparel
- Beauty/skincare (lip tints, serums, masks)
- Electronics (power banks, smartwatches)
- Home & living

**Margin calculation formula:**
```
Product Cost + Shipping to customer = Total Landed Cost
Shopee Selling Price - (Shopee fee 10-15%) - Total Landed Cost = Gross Profit
Gross Profit / Selling Price = Net Margin %
```

**Key pricing rules:**
- 1688 = cheapest per-unit but MOQ 5-10+ and requires agent ($4-8 extra)
- CJ Dropshipping = no MOQ, free platform, integrated shipping → best for testing
- AliExpress = "free shipping" but the cost is baked into the higher price
- Shopee margin must account for 10-15% platform fee + 3% payment processing
- Shipping costs spike 20-40% during Chinese New Year (Jan-Feb) and Singles Day (Nov)

### 🔟 Data Presentation
- Use **flag emojis** (🇻🇳 🇺🇸 🇰🇷 🇯🇵 etc.) for countries
- Use **tables with emoji rank** (🥇🥈🥉)
- Show **comparison columns** for pros/cons
- Include **profit simulation** when relevant (cost, price, margin, volume) — use the 3-way table (1688 / CJ / AliExpress) sourcing comparison
- Flag **risks/pitfalls** in a separate section
- End with a **clear recommendation** (1-2 sentence verdict)

## Pitfalls
- **Don't promise specific profit numbers** — always frame as "example" or "estimate"
- **Don't assume COD is easy on personal sites** — 60-70% of Vietnamese e-commerce is COD, which is very hard for standalone stores
- **Don't confuse share-of-retail (penetration) with total market size** — US has ~18% penetration but $1.2T market (bigger than China's 47%)
- **Don't rely on a single web_search** — search in both English and local language
- **Don't forget the 90% failure stat** — 90-95% of Shopify dropshipping stores fail within 24 months
- **Google Trends gives relative interest (0-100), not absolute search volume** — a "100" peak means "highest relative to the period," not "100M searches"
