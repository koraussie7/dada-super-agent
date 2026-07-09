---
name: dropshipping-automation
description: "Build a complete automated dropshipping system — product discovery, margin analysis, listing generation, multi-platform selling, and order fulfillment across 19 countries"
version: 1.12.0
metadata:
  hermes:
    tags: [dropshipping, ecommerce, automation, scraper, fulfillment, global-mall, margin-calculator, cj-dropshipping]
    related_skills: [dada-ai-development, flutter-web-app, web-server]
triggers:
  - dropshipping
  - product scraper
  - aliexpress scraper
  - shopify spy
  - ai marketing skills
  - fulfillment automation
  - openship
  - order router
  - multi-supplier
  - print-on-demand
  - "드롭쉬핑"
  - "상품 소싱"
  - "자동 발주"
  - "마진 계산"
  - "글로벌 쇼핑몰"
  - multi-tenant store
  - flowing-retail
  - flutter shopping app
  - product discovery automation
  - vietnam dropshipping
  - k-beauty dropshipping
  - shopee seller
  - tiktok shop
  - youth market analysis
  - da nang ecommerce
  - global mall
  - country shipping
  - 1688 margin
  - shopping shorts
  - "쇼핑숏츠"
  - product shorts
  - recipe shorts
  - "레시피숏츠"
  - k-food
  - kfood
  - k-dropshipping
  - "K 드랍쉬핑"
  - dropship store
  - product page
  - "상품 페이지"
---

# Dropshipping Automation System

## Architecture (Two Approaches)

## Shopping Shorts → Store Pipeline (Marketing Channel)

### Overview

Use AI-generated recipe/product shorts on 3 platforms to drive traffic to your dropshipping store. This is a zero-follower-start marketing strategy — no paid ads needed initially.

### 3-Platform Strategy

| Platform | Priority | Why | Monetization |
|----------|----------|-----|-------------|
| **Instagram Reels** 🏆 | 1st | IG pushes recipe/carousel shorts hardest in 2026 (per Korean shopping-shorts educators) | Infolink + AutoDM |
| **TikTok Shop** | 2nd | Lowest fee (5%), in-app purchase button on shorts | Native product tag |
| **YouTube Shorts** | 3rd | Existing `@kpopinmyanmar` channel (17 shorts uploaded) | Description links |

### Pipeline: Recipe Short → Store Link → Sale

```
kfood_shorts_generator.py
  ↓
Recipe short with product overlay + narration
  ├──→ Instagram Reels (+ Infolink → kstore.privseai.com)
  ├──→ TikTok Shop (+ product tag → checkout)
  └──→ YouTube Shorts (+ kstore.privseai.com in description)
          ↓
    kstore.privseai.com/product.php?id=buldak
          ↓
    CJ Dropshipping fulfillment → profit
```

### Tools

| Tool | File | Purpose |
|------|------|---------|
| **K-Food Recipe Shorts** | `/root/scripts/kfood_shorts_generator.py` | 10 Korean recipes → 9:16 shorts with narration + product overlay + subtitles |
| **Drama Shorts** | `/root/scripts/drama_shorts_generator.py` | Drama clip shorts (can also do product-style with `--narration`) |
| **K-Store** | `https://kstore.privseai.com` | Live dropshipping store with 38 K-products, product detail pages |
| **Product Pages** | `https://kstore.privseai.com/product.php?id=buldak` | Individual product pages with Buy Now, recipe links, social share buttons |

### K-Food Recipe Shorts Generator

Script: `/root/scripts/kfood_shorts_generator.py`

**Usage:**
```bash
# Single recipe
python3 /root/scripts/kfood_shorts_generator.py --recipe "떡볶이" --lang en

# All 10 recipes (English + Korean = 20 shorts)
python3 /root/scripts/kfood_shorts_generator.py --batch

# List available recipes
python3 /root/scripts/kfood_shorts_generator.py --list
```

**Features:**
- 10 Korean recipes with pre-written dramatic narration (English + Korean)
- edge-tts TTS (en-US-JennyNeural / ko-KR-SunHiNeural) with sentence-timed subtitles
- Product price overlay at end of video (e.g. "🛒 CJ Tteokbokki Sauce $11")
- yt-dlp cooking video source download (fallback: text-based short)
- Auto social share buttons in product pages (Instagram/TikTok/YouTube)

**Top K-Food Products for Shorts:**
| Recipe | Product | Cost | Sell | Margin |
|--------|---------|:----:|:----:|:------:|
| 떡볶이 | CJ Tteokbokki Sauce | $3 | $11 | **73%** |
| 김치볶음밥 | Bibigo Kimchi | $5 | $18 | **72%** |
| 불닭볶음면 | Samyang Buldak Noodle 5pk | $4 | $15 | **73%** |
| KFC | Korean Fried Chicken Sauce | $4 | $12 | **67%** |
| 김밥 | Korean Seaweed 20pk | $2 | $8 | **75%** |

### Pitfalls

1. **TTS asyncio conflict**: `generate_tts()` is `async def` and must be called with `await` from another async function. `main()` wraps everything in `asyncio.run()`. Do NOT use `asyncio.run()` inside an async function — restructure to use `await` directly.

2. **PHP file permissions**: `/var/www/dropship/*.php` must be 644 (not 600) or PHP-FPM (running as www-data) cannot read them. Fresh-created files default to 600 when created by root.

3. **Multi-platform upload**: User wants ALL platforms linked simultaneously — single-platform answers will be corrected. Always build Instagram + TikTok + YouTube links into the product pages and explain the full 3-platform strategy, not just one.

8. **YouTube daily upload quota**: YouTube limits new channels to ~2-3 uploads per day. The 3rd upload in a single batch hits `uploadLimitExceeded` (HTTP 400). Space uploads across days, or add a 24h delay between batches. The existing `youtube_shorts_uploader.py`'s batch mode will automatically stop when the quota is hit.

9. **Automated supplier signup from headless server**: Zendrop's `account.zendrop.com/register` can be automated via Playwright (Vue.js form, hidden checkboxes via label clicks). Spocket's `app.spocket.co/signup` triggers hCaptcha after form submission and cannot be fully automated. See `references/us-supplier-signup-guide.md` for full Playwright automation patterns. For the account automation tools the user saved (One CLI, Auto-Gmail-Creator, Account-maker-instagram), see `references/account-automation-tools.md`. **User explicitly prefers Selenium over Playwright** — try plain Selenium + `webdriver-manager` first (proven working with Chrome 149). `undetected-chromedriver` 3.5.5 crashes with Chrome 149 — do not use. Fall back to Playwright only if Selenium fails. The actual Zendrop registration (2026-06-13) succeeded with koreadrama999@gmail.com / KdropShipping2026!.\n\n10. **Reddit Auto Promoter** — ✅ **Installed** at `/root/reddit-auto-promoter/`. Ollama llama3 model pulled (4.7GB). Dependencies installed. Configuration in `.env` needs PRODUCT_NAME, URL, DESCRIPTION. Run: `cd /root/reddit-auto-promoter && python3 bot.py`. First run requires manual Reddit login in Chrome windows (session saved to `chrome_profiles/`). Targets 60+ subreddits across 6 niches.\n\n11. **Flux AI Image Gen** — ✅ **Script ready** at `/root/scripts/kstore_flux_gen.py` (simplified version) and `/root/scripts/kstore_image_gen.py` (full version). Both use Replicate API (Flux Schnell model). Requires `REPLICATE_API_TOKEN` env var. Output to `/root/kstore-product-images/`. 6 K-products configured (Bibigo Kimchi, CJ Tteokbokki Sauce, Korean Red Ginseng, K-Beauty Snail Cream, Korean Ramen, Jeju Green Tea). Cost: ~$0.0027/image.\n\n12. **Auto-Gmail-Creator** — ✅ **Linux adaptation** at `/root/Auto-Gmail-Creator/auto_gmail_creator_linux.py`. Used for creating Gmail accounts for supplier signups (Spocket). Due to `undetected-chromedriver` crash with Chrome 149, use plain Selenium + `webdriver-manager` approach instead. The original script (`auto_gmail_creator.py`) had Windows chromedriver.exe — ignore that.


### Approach A — External Tool Stack (GitHub SaaS)

```
[DISCOVERY]        [SCRAPING]          [AI MARKETING]      [STOREFRONT]      [FULFILLMENT]
Amazon → AliExpress  Shopify/Woo/AE    ai-business-skills   Next.js+Snipcart    Openship
product discovery    product detail    ad copy / video      headless store      order router
margin calculation   images/reviews    email / SEO / pricing Snipcart checkout  → Printful/AE/3PL
```

Tool stack: `Product_Discovery_Automation` (Python), `aliexpress-product-scraper` (Node.js), `shopify-spy` (Python), `ai-business-skills`, `headless-dropshipping-starter` (Next.js), `openship` (TypeScript).

### Approach B — Self-Contained Python System (Zero SaaS)

Build everything in Python with SQLite — no external APIs, no third-party SaaS needed for MVP.

```
┌─────────────────────────────────────────────────────────────────┐
│                        SQLite DB (.dropship/)                    │
│  products │ country_analysis │ orders │ suppliers │ daily_stats  │
└──────────────┬──────────────────────────────────────────────────┘
               │
  ┌────────────┼────────────┬────────────┬────────────┐
  ▼            ▼            ▼            ▼            ▼
 소싱         마진계산    리스팅생성    주문처리    리포트
(1688/CJ    (국가별     (타이틀+     (CJ API    → Obsidian
 템플릿)     배송비)     키워드)      연동)
```

## Tool Suite (Self-Contained)

| Tool | File | Purpose |
|------|------|---------|
| **Dropship Finder** | `/root/scripts/dropship-finder.py` | Interactive CLI: 20 products × margin calc × multi-platform (Amazon/Shopify/TikTok) |
| **Dropship Auto** | `/root/scripts/dropship-auto.py` | Full pipeline: SQLite DB → auto-sourcing → listing generation → daily reports → Obsidian |
| **Global Mall** | `/root/scripts/global-mall.py` | 19-country analysis: multi-currency, local shipping, VAT, platform fees, market entry strategy |
| **Global Compare** | `/root/scripts/global-compare.py` | Quick side-by-side report: 9 key countries with TOP 3 products each |
| **Supplier Compare** | `/root/scripts/supplier-compare.py` | 10-supplier comparison: price/quality/reliability scoring, sourcing guide |
| **Supplier Optimizer** | `/root/scripts/supplier-optimizer.py` | Country-specific supplier matching: 19 regions × 9 suppliers, shipping cost optimization |
| **Platform Top 10** | `/root/scripts/platform-top10.py` | Self-hosted dropshipping store platforms compared (Shopify/WooCommerce/BigCommerce etc.) |
| **K-Product Global Data** | `/root/scripts/k-global-data.py` | Korean product × 22-country demand matrix (440 datapoints), auto-saves to Obsidian |
| **K-Shipping Research** | `/root/scripts/k-shipping-research.py` | 5 shipping methods × 22 countries comparison (EMS/K-Packet/KD Small/KD US WH/DHL) |
| **K-WooCommerce Import** | `/root/scripts/k-woo-import.py` | DB → WooCommerce auto product import via REST API, 20 K-products ready to push |
| **K-Auto-Order** | `/root/scripts/k-auto-order.py` | Check WooCommerce pending orders, save fulfillment JSON to /root/.dropship/orders/, mark processing. Runs via crontab `*/15 * * * *` |
| **K-Pricing** | `/root/scripts/k-pricing.py` | Auto-price products at target margin: cost + shipping → sell price. `--update` to apply, `--margin 60` default. Runs weekly via crontab |
| **K-Add-Images** | `/root/scripts/k-add-images.py` | Upload product images to WordPress + assign via WooCommerce API. Requires Application Password for wp/v2/media auth |
| **K-Categorize** | `/root/scripts/k-categorize.py` | Keyword-based batch category assignment for WooCommerce products |
| **K-Mass-Import** | `/root/scripts/k-mass-import.py` | Generate + batch import 500 K-products to WooCommerce via wc/v3/products/batch endpoint. Products split across 40 categories (K-Beauty skincare/makeup, K-Snacks, K-Food, K-Health, K-Fandom). Each gets SKU, cost/margin/shipping meta_data, description with brand table, and auto-calculated sell price at 60% target margin. 25 batches × 20 products with 3s rate-limit sleeps. |
| **K-Inventory** | `/root/scripts/k-inventory.py` | WooCommerce → SQLite inventory sync. `--sync` to fetch all product stock, `--report` for terminal table, `--csv` for CSV export. Stores at `/root/.dropship/inventory.db`. Auto-categorizes products (beauty/snacks/kpop/health) via Korean+English keyword scoring, sets reorder points per category (beauty=20, snacks=30, kpop=25, health=15), generates supplier SKU in KD-{cat}{id:05d} format. |
| **K-Supplier-Sync** | `/root/scripts/k-supplier-sync.py` | Reads inventory from SQLite, identifies low-stock items. `--check` prints formatted summary; `--order` exports ready-to-order CSV with recommended order quantities (2× reorder point − current stock). Saves to `/root/.dropship/orders/` with timestamp. `--all` for full export, `--supplier FILTER` to filter by warehouse. |
| **K-Image-Fixer (Local Gen)** | `/root/scripts/k-image-fixer-v4.py` | Generate product images locally via Pillow when external image APIs are blocked. Creates gradient-background images (400×400px JPEG) with category-specific color schemes (beauty=rose, snacks=orange, kpop=purple, health=green) and Unicode emoji icons. Uploads to WordPress via Application Password auth, assigns via WC API. Saves progress to `/root/.dropship/image-progress.json` for resumable batch processing. 520 products in ~8 minutes. |

## Country-Specific Supplier Optimization

Different shipping destinations need different suppliers. The wrong supplier = lost margin.

### Best Supplier by Region (from supplier-optimizer.py analysis)

| Region | Best Supplier | Shipping | 500g Cost | Why |
|--------|-------------|----------|-----------|-----|
| 🇺🇸 **USA** | **Zendrop** | 3~5 days 🚀 | $2.40 | US warehouse, branded packaging |
| 🇪🇺 **Europe** | **Spocket** | 3~7 days 🚀 | $2.70 | EU warehouse, no customs |
| 🇨🇦 **Canada** | **CJ Dropshipping** | 10~20 days | $6.74 | China→CA direct, cheaper than US alternatives |
| 🇸🇬🇲🇾🇹🇭 **Southeast Asia** | **CJ Dropshipping** 🏆 | 4~10 days | $3.00~5.00 | China proximity = lowest shipping cost in the network |
| 🇰🇷🇯🇵 **East Asia** | **CJ Dropshipping** | 4~8 days 🚀 | $3.90~4.20 | Fastest delivery in the network |
| 🇦🇺🇳🇿 **Oceania** | **CJ / Banzota** | 7~19 days | $4.80~6.54 | Higher shipping cost = A$60+ selling price required |
| 🇧🇷 **Brazil** | **Printful (MX)** | 5~10 days | $3.30 | Avoids high Brazilian import tariffs via Mexico POD |

Run the tool: `python3 /root/scripts/supplier-optimizer.py` — it generates detailed reports to Obsidian at `/root/obsidian-vault/Dropship/Optimizer/`.

### One-Store-Global Strategy

Run a single Shopify store servicing all countries. Configure:

1. **Shipping profiles** per country/region in Shopify admin
2. **CJ Dropshipping** as primary supplier for Asia/Oceania
3. **Spocket** for Europe (EU warehouse fulfillment)
4. **Zendrop** for USA (fastest US delivery + branded boxes)
5. **Multi-currency** auto-conversion via Shopify Payments
6. **Auto-fulfillment**: orders route to the right supplier by shipping address

## WooCommerce Best-Selling Products by Margin

When building a WooCommerce dropshipping store, these TOP 10 products deliver the best profit per unit:

| # | Product | Category | Cost | Sell Price (A$) | Profit | Margin |
|---|---------|----------|------|----------------|--------|--------|
| 🥇 | Mini Projector | Electronics | $35 | A$120 | A$38 | 45% |
| 🥈 | Smart Notebook | Office | $12 | A$80 | A$28 | 50% |
| 🥉 | Portable Blender | Kitchen | $9 | A$55 | A$23 | 60% |
| 4 | Matcha Set | Health/Food | $10 | A$45 | A$19 | 60% |
| 5 | Sustainable Phone Case | Accessories | $5 | A$32 | A$14 | 62% |
| 6 | Wireless Charging Pad | Electronics | $8 | A$35 | A$13 | 52% |
| 7 | Reusable Paper Towels | Eco | $4 | A$28 | A$12 | 60% |
| 8 | Pet Puzzle Toy | Pet | $5 | A$25 | A$11 | 62% |
| 9 | Scalp Massager | Beauty/Health | $3 | A$22 | A$10 | 65% 🏆 |
| 10 | Nail Art Kit | Beauty | $4 | A$18 | A$8 | 60% |

**Starter combo:** Scalp Massager (65% margin) + Matcha Set (60%) + Mini Projector (A$38/unit).  
→ See `references/woocommerce-best-products.md` for full breakdown with shipping costs.

## Famous WooCommerce Stores for Benchmarking

TOP 10 real WooCommerce success stories for competitive research:

| Store | Traffic | Revenue | Niche |
|-------|---------|---------|-------|
| Nalgene (nalgene.com) | 1M+/mo | $100M+/yr | Water bottles |
| Tony's Chocolonely | 800K+/mo | $50M+/yr | Ethical chocolate |
| Herbivore Botanicals | 500K+/mo | $50M+/yr | Clean beauty |
| Swagtron | 400K+/mo | $30M+/yr | E-scooters |
| Magna Tiles | 300K+/mo | $25M+/yr | Kids toys |
| Kawaii Box | 100K+/mo | $5M+/yr | Japanese stationery |

→ See `references/famous-woocommerce-stores.md` for full TOP 10 with strategies.

## Self-Hosted Store Platform Ranking

When choosing a platform to BUILD your own dropshipping store (excluding Shopee/Amazon/Coupang/marketplaces):

| Rank | Platform | Price | Dropshipping Support | SEO | Ease | Score |
|------|----------|-------|---------------------|-----|------|-------|
| 🥇 | **Shopify** | $39/mo | ⭐⭐⭐⭐⭐ CJ/Spocket/Zendrop native | ⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ | 9.5 |
| 🥈 | **WooCommerce** | $12~30/mo | ⭐⭐⭐⭐ plugins | ⭐⭐⭐⭐⭐ 🏆 | ⭐⭐⭐ | 9.0 |
| 🥉 | **BigCommerce** | $39/mo | ⭐⭐⭐⭐ integrated | ⭐⭐⭐⭐⭐ 🏆 | ⭐⭐⭐⭐ | 8.5 |
| 4 | **Squarespace** | $23/mo | ⭐⭐⭐ limited | ⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ | 7.8 |
| 5 | **SellShop** | $29/mo | ⭐⭐⭐⭐⭐ dropship-native 🏆 | ⭐⭐⭐ | ⭐⭐⭐⭐⭐ | 7.5 |

Full comparison: `/root/obsidian-vault/Dropship/Platforms/`

**Bottom line:** Shopify for most users ($41/mo all-in, best app ecosystem). WooCommerce for SEO + budget ($12/mo, needs technical skill).

## Key Formulas

```
판매가(USD) = (상품원가 + 배송비) × 마크업(2.5x 기본)
순이익(USD) = 판매가 - 상품원가 - 배송비 - 플랫폼수수료 - VAT - 광고비
마진율(%) = 순이익 / 판매가 × 100
마진 50%↑ = 안정적 수익 | 30~50% = 광고비 관리 필요 | 15~30% = 마진 얇음 | 15%↓ = 손실 위험
```

## Shipping Cost Tables

See `references/cj-dropshipping-shipping-2026.md` for full country-by-country CJ Dropshipping shipping rates, estimated delivery times, VAT rates, and local currency info across 19 target markets.

Key rule: Products under $20 AUD selling price lose money after shipping + fees on single-item CJ shipping.

## Supplier Comparison

See `references/supplier-comparison-2026.md` for detailed price/quality/reliability comparison of 10 dropshipping suppliers with Trustpilot scores, shipping times, and step-by-step sourcing methodology.

Run the interactive tool: `python3 /root/scripts/supplier-compare.py`

Best first supplier: **CJ Dropshipping** (free, no MOQ, 140K products).  
Switch to **Zendrop/Spocket** once US/EU fast shipping needed.  
Scale to **1688 + agent** for private label/wholesale pricing.

## Platform Fee Comparison

| Platform | 수수료율 | 고정수수료 | 월비용 | 광고비(1일) | 적합 |
|----------|---------|-----------|--------|------------|------|
| **Shopify** | 2.9% | $0.30 | $39/mo | $25~50 | 글로벌 브랜드 구축 |
| **Amazon AU** | 12% | $0 | $49.95/mo | $10~20 | 빠른 트래픽/검증 |
| **eBay** | 13.5% | $0.30 | $0 | $15~30 | 중고/경매 |
| **Etsy** | 6.5% | $0.45 | $0 | $20~40 | 핸드메이드/빈티지 |
| **TikTok Shop** | 5% | $0.30 | $0 | $30~50 | 바이럴/영상 |

## Target Market Tiers

| Tier | Countries | Strategy | Best For |
|------|-----------|----------|----------|
| **Tier 1 (고마진)** | 🇺🇸🇨🇦🇦🇺🇸🇬 | Shopify+Amazon, 2.5x markup | 고가 브랜드 |
| **Tier 2 (중마진)** | 🇲🇾🇸🇬🇯🇵🇰🇷🇹🇭 | TikTok Shop+Shopify, 2.0x markup | K-뷰티/전자 |
| **Tier 3 (대량)** | 🇵🇭🇻🇳🇮🇩🇧🇷 | 낮은 markup, 대량 판매 | 소비재 |

## Cron Automation (Hermes)

```bash
# 매일 06:00 / 18:00 — 글로벌 19개국 분석
0 6,18 * * * echo "1\n2.5\nq" | python3 /root/scripts/global-mall.py >> /var/log/global-mall.log

# 매일 05:00 / 17:00 — 국가별 최적 공급업체 분석
0 5,17 * * * python3 /root/scripts/supplier-optimizer.py > /dev/null 2>&1

# 매일 08:00 / 20:00 — 풀 파이프라인
0 8,20 * * * python3 /root/scripts/dropship-auto.py >> /var/log/dropship-auto.log

# 매주 월 07:00 — 주간 현황
0 7 * * 1 python3 /root/scripts/dropship-auto.py --status >> /var/log/dropship-weekly.log
```

## Quick Start (External Tool Stack)

```bash
# 1. Clone and set up storefront
git clone https://github.com/notrab/headless-dropshipping-starter
cd headless-dropshipping-starter
npm install
# Configure Snipcart + Printful API keys in .env.local

# 2. Install and set up Openship for order routing
git clone https://github.com/openshiporg/openship
cd openship
npm install
# Configure PostgreSQL + session secret in .env

# 3. Install ai-business-skills for marketing
git clone https://github.com/minhnv0807/ai-business-skills
cd ai-business-skills
./install.sh --global

# 4. Set up scrapers
pip install shopify-spy
npm install aliexpress-product-scraper
```

## Self-Contained Python Tool Suite (Built in Session)

| Tool | File | Purpose | Menu |
|------|------|---------|------|
| **Dropship Finder** | `/root/scripts/dropship-finder.py` | Interactive CLI: 20 products × margin calc × multi-platform | 1=Amazon, 2=Shopify, 3=Search, 4=Add product, 5=50%+ filter, 6=Local warehouse |
| **Dropship Auto** | `/root/scripts/dropship-auto.py` | Full pipeline: SQLite DB → auto-sourcing → listing gen → daily reports | `--daily`, `--listings`, `--status` |
| **Global Mall** | `/root/scripts/global-mall.py` | 19-country: multi-currency, shipping, VAT, platform fees, mkt entry | 1=All countries, 2=Per-platform, 3=Country drill-down, 4=Adjust markup, 5=Store guide |
| **Global Compare** | `/root/scripts/global-compare.py` | Quick 9-country side-by-side comparison report | Auto-print to console |

### Global Market Analysis Results (Shopify, 2.5x markup)

| Country | Code | Avg Margin | Best Product | Profit/unit |
|---------|------|-----------|-------------|------------|
| 🇺🇸 US | US | **47.7%** | Photo Printer | **$38.10** |
| 🇨🇦 Canada | CA | **43.5%** | Photo Printer | $36.59 |
| 🇦🇺 Australia | AU | 38.4% | Photo Printer | $32.28 |
| 🇯🇵 Japan | JP | 36.2% | Photo Printer | $27.69 |
| 🇸🇬 Singapore | SG | 36.0% | Photo Printer | $26.56 |
| 🇰🇷 Korea | KR | 35.8% | Photo Printer | $27.10 |
| 🇻🇳 Vietnam | VN | 35.0% | Photo Printer | $25.93 |
| 🇩🇪 Germany | DE | 27.7% | Photo Printer | $22.29 |
| 🇬🇧 UK | GB | 26.7% | Photo Printer | $21.68 |

### Global TOP 10 (Highest Profit Combinations)

1. 🇺🇸 Photo Printer — $73.90 → $38.10 profit (51.6%)
2. 🇨🇦 Photo Printer — C$106.99 → $36.59 profit (46.9%)
3. 🇺🇸 Smart Door Lock — $68.90 → $35.24 profit (51.1%)
4. 🇨🇦 Smart Door Lock — C$100.14 → $33.99 profit (46.5%)
5. 🇦🇺 Photo Printer — A$118.85 → $32.28 profit (41.8%)
6. 🇦🇺 Smart Door Lock — A$111.15 → $29.93 profit (41.4%)
7. 🇺🇸 LED Therapy Mask — $58.90 → $29.53 profit (50.1%)
8. 🇺🇸 Pet Camera Dispenser — $58.90 → $29.53 profit (50.1%)
9. 🇨🇦 LED Therapy Mask — C$86.44 → $28.78 profit (45.6%)
10. 🇰🇷 Photo Printer — ₩92,014 → $27.10 profit (40.9%)

### High-Margin Products by Category (For Any Country)

| Product | Category | Cost | Weight | Amazon AU Price | Margin | Best Markets |
|---------|----------|------|--------|----------------|--------|-------------|
| LED Therapy Mask | Beauty | $14 | 300g | A$99 | 45% | US/CA/AU/JP |
| Pet Self-Cleaning Brush | Pet | $8 | 150g | A$45 | 18% | US/CA (higher markup) |
| USB Blender | Kitchen | $9 | 350g | A$55 | 25% | All countries |
| Posture Corrector | Health | $5 | 200g | A$40 | 21% | US/EU/AU |
| Car Phone Mount | Electronics | $7 | 180g | A$42 | 17% | US/CA |
| Collapsible Water Bottle | Outdoor | $4 | 120g | A$35 | 16% | All countries |
| LED Makeup Mirror | Beauty | $8 | 400g | A$45 | 14% | US/CA |
| Pet Camera Dispenser | Pet | $14 | 400g | A$75 | 31% | US/CA/AU |
| Smart Door Lock | Smart Home | $18 | 500g | A$85 | 31% | US/CA/AU |
| Photo Printer | Electronics | $20 | 350g | A$95 | 34% | ALL countries 🏆 |
| Power Bank 20000mAh | Electronics | $8 | 300g | A$40 | 5% | 🔴 Low margin |
| Stainless Tumbler 40oz | Kitchen | $8 | 500g | A$70 | 40% | US/CA/AU |

> Low-margin products (<15%) are unprofitable with CJ single-unit shipping to Australia. Bundle 2-3 units or use FBA/local warehouse to recover margin.

### Platform Fee Formulas (used in all tools)

| Platform | Rate | Fixed | Plan/job | Ads | Label |
|----------|------|-------|----------|-----|-------|
| Shopify | 2.9% | $0.30 | $1.30 | $2.50 | 'shopify' |
| Amazon | 12% | $0 | $1.67 | $1.00 | 'amazon' |
| Etsy | 6.5% | $0.45 | $0.83 | $2.00 | 'etsy' |
| eBay | 13.5% | $0.30 | $0 | $1.50 | 'ebay' |
| TikTok Shop | 5% | $0.30 | $0 | $3.00 | 'tiktok' |

### VAT Rates (per country)

Locales with 0%: US. High VAT: Italy 22%, Spain 21%, UK/FR 20%, Germany 19%, Brazil 17%, NZ 15%, PH 12%, ID/VN/KR/JP/AU 10%.

### Cron Automation

| Time | Command | Output |
|------|---------|--------|
| 06:00, 18:00 | `global-mall.py` full analysis | Obsidian `/Dropship/Global/` |
| 05:00, 17:00 | `supplier-optimizer.py` country analysis | Obsidian `/Dropship/Optimizer/` |
| 08:00, 20:00 | `dropship-auto.py` pipeline | Obsidian `/Dropship/` |
| Mon 07:00 | `dropship-auto.py --status` | Weekly DB stats |

### Quick Start (Python System)

```bash
# 대화형 마진 계산
python3 /root/scripts/dropship-finder.py

# 풀 파이프라인 실행
python3 /root/scripts/dropship-auto.py

# 글로벌 19개국 분석
python3 /root/scripts/global-mall.py

# 국가별 비교 리포트 (한번에 9개국)
python3 /root/scripts/global-compare.py

# 공급업체 10개 비교 가이드
python3 /root/scripts/supplier-compare.py

# 국가별 최적 공급업체 추천
python3 /root/scripts/supplier-optimizer.py

# 자체 드랍쉬핑몰 플랫폼 TOP 10 가이드
python3 /root/scripts/platform-top10.py
```
# 특정 국가 분석 (메뉴 3번 → US/JP/KR 등)
python3 /root/scripts/global-mall.py
```

## Integration Pattern (External Tools)

### New Product Pipeline
```
1. Discover:     Product_Discovery_Automation → find trending product + margin
2. Scrape:       aliexpress-product-scraper(product_id) → detailed product data
3. Enrich:       ai-business-skills → generate product description, ad copy, SEO
4. Import:       POST to headless-store API → create product listing
5. Match:        Openship product matching → link store product to supplier product
6. Sell:         Snipcart checkout → order created
7. Fulfill:      Openship routes order → AliExpress/Spocket/Printful auto-fulfill
8. Market:       AI generates weekly ad creative batch + email sequences
```

### Key Design Decisions
- **Snipcart vs Shopify**: The starter uses Snipcart (headless cart). ai-business-skills is framework-agnostic.
- **Printful vs AliExpress**: Starter defaults to Printful (POD). Scrapers enable AliExpress/CJ/Spocket. Openship routes orders to the right supplier.
- **Klaviyo for Email**: Recommended email automation. Wire via Snipcart webhook → Klaviyo API proxy.

## Market Research Before Building

Before building automation, validate the opportunity with multi-source market research:

### Research Workflow

1. **Google Trends** — Check search interest trends (see `web-research` skill)
2. **E-commerce platform data** — Search Shopee/TikTok top category reports, best-seller lists
3. **Demographics** — Confirm target age group size, disposable income, platform usage
4. **Competitor analysis** — Search existing sellers, price points, ad strategies
5. **Legal/regulatory** — Check e-commerce laws, tax requirements, prohibited items
6. **Supplier landscape** — Identify sourcing options (local, China, Korea cross-border)
7. **Profit simulation** — COGS + platform fees + marketing + logistics → break-even volume

### Reference Case Study

`references/vietnam-youth-dropshipping-market.md` contains a complete market analysis for Vietnam's 10s-20s demographic in Da Nang. Use it as a template for other regions/demographics.

### Global Market Data

`references/global-ecommerce-penetration-2026.md` contains country-by-country e-commerce penetration rates, market sizes, payment preferences, and platform strategy recommendations.

### Premium Brand Strategy

`references/premium-brand-aggregation-strategy.md` covers legal/practical realities of selling premium brands without authorization (2026 Vietnam IP law), alternative trend-inspired private label approaches, and case studies.

## Korean Product (K-제품) Global Dropshipping

### Overview

Korean products carry a **K-Culture premium** — customers pay 2~3x more than Chinese equivalents. The global K-Beauty market hit **$11.43B exports in 2025** (+12.3%), making Korea the world's #2 cosmetics exporter after France.

### Best K-Products for Dropshipping

| # | Product (EN) | Product (KR) | Category | Cost | Sell | Margin | Why |
|---|-------------|-------------|----------|------|------|--------|-----|
| 🥇 | Relief Sun SPF50+ | Beauty of Joseon 선세럼 | Sun Care | $6 | $21 | **60%** | Global #1 K-beauty item |
| 🥇 | Snail 96 Mucin | COSRX 스네일뮤신 | Essence | $5 | $20 | **63%** | Cult favorite worldwide |
| 🥇 | K-POP Photo Card(5p) | 포토카드 5장 | Fandom | $5 | $20 | **81%** | Lightest, highest margin |
| 4 | Sheet Mask (10pcs) | 시트마스크 10장 | Mask | $7 | $18 | **47%** | Volume seller |
| 5 | Lip Sleeping Mask | 라네즈 립슬리핑마스크 | Lip | $6 | $18 | **53%** | Global cult item |
| 6 | Hanbang Skin Toner | 한방 스킨토너 | Toner | $5 | $18 | **55%** | EU premium market |
| 7 | AC Control Patch | 여드름패치 | Patch | $2 | $8 | **56%** | Small, cheap ship |
| 8 | Propolis Sun Stick | SKIN1004 선스틱 | Sun Care | $5 | $16 | **52%** | TikTok viral |
| 9 | K-Beauty Starter Kit | K-뷰티 스타터킷(4종) | Bundle | $18 | $49 | **53%** | Gift/holiday |
| 10 | Red Ginseng Stick(30) | 홍삼스틱 30포 | Health | $15 | $40 | **58%** | Premium niche |

### K-Product Suppliers

| Supplier | URL | Best For | Shipping | MOQ | Integration |
|----------|-----|----------|----------|-----|-------------|
| **K-Dropshipping** 🏆 | k-dropshipping.com | K-Beauty, fashion | Korea 7~14d / US warehouse **2~5d** | 0 | Chrome extension + WC plugin auto (no public REST API — integration via Gmarket Chrome extension/WooCommerce plugin, not REST API) |
| **Delivered Korea** | delivered.co.kr | Coupang/OliveYoung/Daiso/Bunjang/Weverse | Korea→Global 5~14d | 1 | Agent model |
| **ZQ Dropshipping** | zqdropshipping.com | K-Beauty, accessories | Korea→Global 7~14d | 1 | Manual |
| **Olive Young Global** | global.oliveyoung.com | K-Beauty #1 platform | Korea→Global 7~14d | 1 | Direct order |

**Shipping strategy (CRITICAL):**
- **🚨 NEVER use Korea Post EMS direct.** EMS to US costs $23 for 500g — more than the product itself. You lose money on every sale.
- US/Canada/Mexico customers → **K-Dropshipping US warehouse** ($2~5, **2~5 days**, margin **55~68%**) — 87% cheaper than EMS
- Rest of world → **K-Dropshipping Korea Small Packet** ($3~8, 7~14 days, business rates = 40-50% off public EMS)
- K-Packet (Korea Post, <2kg) = last resort. EMS/DHL = never.

→ Full comparison: `references/k-shipping-comparison.md` (5 methods × 22 countries with exact weight-tier pricing)
→ Research script: `/root/scripts/k-shipping-research.py`
→ DB tables: `k_shipping_methods`, `k_shipping_strategy` in `/root/.dropship/global.db`

### Country Demand Scoring

Each country is scored on three dimensions (1-10 scale) for K-product dropshipping:

```python
COUNTRY_DEMAND = {
    'US':  {'beauty': 10, 'food': 9, 'fandom': 8, 'growth': 15.1, 'note': 'Largest K-beauty market ($2.2B)'},
    'JP':  {'beauty': 9,  'food': 8, 'fandom': 7, 'growth': 5.0,  'note': 'Close proximity, steady'},
    'VN':  {'beauty': 8,  'food': 7, 'fandom': 9, 'growth': 25.3, 'note': 'Exploding K-POP + beauty'},
    'BR':  {'beauty': 8,  'food': 4, 'fandom': 6, 'growth': 115.1,'note': 'Insane growth, K-content'},
    'AE':  {'beauty': 7,  'food': 6, 'fandom': 5, 'growth': 32.3, 'note': 'Middle East hub'},
}
```

Score = product category demand × country growth rate. Higher = better entry priority.

### Market Entry Priority (수요 × 성장률)

| Priority | Country | Best K-Product | Est. Monthly Revenue |
|----------|---------|---------------|---------------------|
| 🥇 | **USA** | Sun Serum + Snail Mucin | $3,000~$8,000 |
| 🥈 | **Brazil** | K-POP Photo Cards | $2,000~$5,000 |
| 🥉 | **Vietnam** | Photo Cards + Sheet Masks | $1,500~$4,000 |
| 4 | **UAE** | K-Beauty Starter Kit | $1,000~$3,000 |
| 5 | **Japan** | Lip Mask + Sheet Masks | $1,000~$2,500 |

### K-Product Automation Pipeline

```bash
# Data collection: product × country matrix (440 combinations)
python3 /root/scripts/k-global-data.py

# Shipping optimization research (5 methods × 22 countries)
python3 /root/scripts/k-shipping-research.py

# Auto-import K-products to WooCommerce (DB → REST API)
python3 /root/.venv-kstore/bin/python3 /root/scripts/k-woo-import.py
#     Requires WooCommerce API keys configured in the script
#     Uses /root/.dropship/global.db product table
#     Auto-creates categories, sets cost/margin meta data, checks duplicates

# Auto-fulfill K-orders
/root/.venv-kstore/bin/python3 /root/scripts/k-auto-order.py
#     Checks WooCommerce API for pending orders (status=pending)
#     Formats order as K-Dropshipping fulfillment JSON
#     Saves to /root/.dropship/orders/ with timestamped filenames
#     Updates WooCommerce order status to 'processing'
#     Logs to /root/.dropship/orders/processing.log
#     Creates /root/.dropship/orders/_last_run.json summary

# Auto-price with target margin%
/root/.venv-kstore/bin/python3 /root/scripts/k-pricing.py [--update] [--margin 60]
#     Fetches products from WooCommerce API (or --db for SQLite fallback)
#     Reads cost from _cost_price meta_data, calculates shipping via ceil(weight/500)*$3
#     Sets price = (cost + shipping) / (1 - margin_target)
#     Updates regular_price + _margin_pct meta_data
#     Print report: old vs new prices, margin deltas, recommendations
#     --update flag applies changes (default: dry-run preview)
#     --margin N sets target margin % (default: 60, range: 55-65)

# Mass import 500 products (batch API — 25 batches × 20 products)
/root/.venv-kstore/bin/python3 /root/scripts/k-mass-import.py
#     Generates 500 product records across 40 categories (K-Beauty, K-Snacks, K-Food, K-Health, K-Fandom)
#     Each product: random brand from 48 Korean brands, realistic weight/pricing/shipping
#     Sell price auto-calculated at 60% target margin (cost + shipping) / 0.4
#     Uses WooCommerce batch endpoint: POST /wc/v3/products/batch with 20 products per request
#     3-second pause between every 5th batch for rate limiting
#     Products get SKU (KB-0001), cost/margin/shipping meta_data, stock 20-200

# Add product images to existing WooCommerce products
/root/.venv-kstore/bin/python3 /root/scripts/k-add-images.py
#     Searches /tmp/product-images/ for *.jpg
#     Matches filenames to products by normalized keyword — strips all non-alphanum chars,
#     then matches min 2 of 3 keywords per product (e.g. "cosrx" + "snail" → COSRX 스네일뮤신)
#     Uploads via WordPress wp/v2/media (requires application password auth — see Media API auth pitfall below)  
#     Assigns uploaded image ID to product via wc/v3 PUT
#     Key lesson: filenames like "beauty_of_joseon_sunscreen.jpg" normalize to "beautyofjoseonsunscreen"
#     so matching keywords must also be stripped of separators. File a has no matching keyword → skip.

# Categorize products by keyword matching
/root/.venv-kstore/bin/python3 /root/scripts/k-categorize.py
#     Keyword-based category assignment per-product via WooCommerce API
```

**⚠️ Script ordering:** `k-woo-import.py` uses a Python venv at `/root/.venv-kstore/` (system pip blocked by PEP 668). Run via: `/root/.venv-kstore/bin/python3 /root/scripts/k-woo-import.py`.

### ✅ Image Sourcing: Sun Agent Pattern (DDGS) for Real Images — Brand Gradients Are Fallback

**Updated: DDGS works on this server with proper rate limiting.** Previous assessment was wrong — DuckDuckGo Image Search (`ddgs` library) returns real Korean e-commerce product photos when queried 1-by-1 with 8s delays.

**Priority for image sourcing (user insists on real photos):**
1. **🥇 DDGS (DuckDuckGo Image Search)** — REAL product images from Coupang, SSG, Lotte, Gmarket. User rejects all generated/fake images (said "가짜 이미지" multiple times).
2. **🥈 Brand-colored gradients (Pillow)** — Only when DDGS fails after all query attempts.
3. **❌ Amazon/Google/eBay** — All blocked/captcha'd.

**Script:** `/root/scripts/sun-agent.py` — processes 5 products/run, 170 in ~45min
**Pattern:** Batch=5, delay=8s, 3 query strategies per product (Korean→English→brand+product), progress persistence via `/root/.dropship/sun-progress.json`

**⚠️ User rejects fake images.** Do not use generated/substitute images unless explicitly approved. Always try DDGS first.

### 🚨 Image Sourcing: External APIs Are Unreliable — Use Local Generation (DEPRECATED)

**This server (225) has restrictive outbound network.** The following ALL failed in testing:
- DuckDuckGo Image Search → rate-limited / blocked
- Google Images → bot detection
- Amazon (with cloudscraper) → captcha
- eBay → 403 forbidden
- Wikipedia API → empty responses
- Pixabay API → invalid key
- Brand websites → JS-rendered content (can't scrape)

**✅ What consistently works:**
1. **Pexels direct image URLs** — `https://images.pexels.com/photos/{id}/pexels-photo-{id}.jpeg?auto=compress&cs=tinysrgb&w=400` reliably returns 200.
2. **Local Pillow generation** — 100% reliable, fast (520 images in ~8 minutes).

**⛔ Do NOT attempt external image search/scraping from this server** — it wastes 10+ minutes per attempt and always fails. Go straight to local Pillow generation using brand-colored gradients (Approach B below).

#### Approach A — Category-based generic gradients (fast, 500+ products)

Use category-specific color schemes with emoji icons. Good for mass import where exact product photos aren't available.

```python
colors = {"beauty": [(255,80,120),(200,50,100)], "snacks": [(255,180,50),(220,140,30)],
          "kpop": [(120,80,200),(80,50,160)], "health": [(50,200,120),(30,160,90)]}
```

See full script at `/root/scripts/k-image-fixer-v4.py` (generates 520 images in ~8 minutes).

#### ✅ Approach B — Brand-specific colored gradients (preferred, 100-200 products)

**This is the recommended approach.** Each brand gets a unique color palette so products look differentiated and professional. Far better than shared category colors. User prefers this over generic gradients.

**⚠️ User will reject non-product images.** The user repeatedly said "가짜 이미지" (fake images) when generic stock photos or category gradients were used. Even brand-colored gradients are "fake" to this user — they want **actual product photographs**. The only way to get real images is via K-Dropshipping account integration or brand API access. Document this preference and warn future sessions not to spend time on external scraping from this server.

```python
BRAND_COLORS={
    "COSRX":[(30,60,114),(50,100,180)],       # Deep blue
    "Laneige":[(150,50,150),(200,100,200)],    # Purple
    "Innisfree":[(30,160,80),(20,120,60)],     # Green
    "Sulwhasoo":[(180,120,50),(150,100,30)],   # Gold
    "Dr.Jart+":[(50,50,80),(80,80,120)],       # Dark navy
    "Nongshim":[(200,50,50),(160,30,30)],      # Red
    "Samyang":[(220,30,30),(180,20,20)],       # Fire red
    "CheongKwanJang":[(180,50,50),(140,30,30)], # Premium red
    "BTS":[(100,50,150),(70,30,120)],          # Purple
    # +30 more brands with unique palettes
}

def generate_brand_image(pid, name, brand, cat, img_dir):
    colors = BRAND_COLORS.get(brand, (100,100,100,150,150,150))
    if isinstance(colors[0], (int,float)):
        c1,c2 = (colors[0],colors[1],colors[2]), (colors[3],colors[4],colors[5])
    else:
        c1,c2 = colors[0], colors[1]
    
    img = Image.new("RGB", (400,400), c1)
    draw = ImageDraw.Draw(img)
    
    # Gradient
    for y in range(400):
        r = y/400
        draw.line([(0,y),(400,y)], 
            fill=(int(c1[0]*(1-r)+c2[0]*r), int(c1[1]*(1-r)+c2[1]*r), int(c1[2]*(1-r)+c2[2]*r)))
    
    # Brand name top-left
    font_brand = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 24)
    draw.text((20,20), brand, fill=(255,255,255,220), font=font_brand)
    
    # Category icon center
    icons = {"K-뷰티":"💄","K-스낵":"🍜","K-팬덤":"🎵","K-건강":"💊"}
    draw.text((175,100), icons.get(cat,"📦"), fill=(255,255,255), 
        font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 48))
    
    # Product name (Korean only)
    display = name.split("(")[0].strip()[:18]
    draw.text((10,180), display, fill=(255,255,255), font=font_brand)
    
    # "★ K-Beaute" footer
    img.save(f"{img_dir}/{pid}.jpg", "JPEG", quality=92)
```

Full implementation at `/root/scripts/k-brand-images.py` with 40 brand palettes, 170 products in ~3 minutes.

**Script path:** `/root/scripts/k-brand-images.py`
**Image output dir:** `/root/.dropship/brand-images/`
**Color palette:** 40 brand tuples with two RGB colors each — see script comment section `BRAND_COLORS`
**Image spec:** 400×400px JPEG, gradient background, brand name top-left, category emoji icon center, product name below, "★ K-Beaute" footer.

#### Image Source: Pexels (most reliable free stock photos)

**✅ Pexels is the most reliable free image source** — consistently returns valid 200 responses when others (Unsplash, DuckDuckGo) are blocked by Cloudflare/rate limits:
```python
url = "https://images.pexels.com/photos/4041392/pexels-photo-4041392.jpeg?auto=compress&cs=tinysrgb&w=400"
```
Pattern: `https://images.pexels.com/photos/{photo_id}/pexels-photo-{photo_id}.jpeg?auto=compress&cs=tinysrgb&w=400`

Use a rotation pool of 5-7 URLs per category so products don't all share the same photo.

**⛔ External image search from constrained servers is unreliable.** DuckDuckGo Lite, Google Images, and Unsplash all block automated requests. Pexels and local Pillow generation are the only reliable options.

**Real K-Product catalog:** `/root/scripts/k-real-import.py` — imports 170 brand-curated real K-products with Pexels images. See `references/real-k-product-catalog.md` for the full product list.

#### Key pattern — two-auth media upload (WordPress Media API pitfall)

WooCommerce API keys (`wc/v3/`) don't work for `wp/v2/media` — they return HTTP 401. Create an Application Password:

```bash
docker exec kstore-wp wp --allow-root user application-password create admin "image-uploader" --porcelain
```

Then in Python, upload with WP auth, assign with WC auth:
```python
# Upload (needs WP auth)
r = requests.post(f"{WP_URL}/wp-json/wp/v2/media", auth=("admin", "<app_password>"), files=files)
img_id = r.json().get("id")

# Assign to product (needs WC auth)
requests.put(f"{BASE}/products/{pid}", auth=WC_AUTH, json={"images": [{"id": img_id}]})
```

#### ⚠️ Docker restart wipes /tmp — use persistent paths

Generated image files stored in `/tmp/` are lost on Docker container restart, causing retry failures. Always store generated images in a persistent directory:
- `/root/.dropship/product-images/` for product images
- `/root/.dropship/brand-images/` for brand-gradient images

The WordPress media library (uploaded images) survives restart since they're stored in the Docker volume. Only the local cache files matter for retry logic.

#### Progress tracking for resumable batch processing:
Save completed product IDs to `/root/.dropship/image-progress.json` after each batch so script can resume on interruption (Docker restart, network timeout, etc.):

```python
processed = {"processed": list(processed_ids), "total": len(products)}
with open("/root/.dropship/image-progress.json", "w") as f:
    json.dump(processed, f)
```

On restart, load and skip already-processed IDs. Prevents re-downloading/re-uploading same images.

### Inventory Management System

Maintain a SQLite inventory database synced from WooCommerce for stock tracking and supplier ordering:

**Data flow:**
```
WooCommerce (live products + stock)
    ↓  --sync (k-inventory.py)
SQLite (/root/.dropship/inventory.db)
    │  ├── --report (terminal table)
    │  ├── --csv (/root/.dropship/inventory-report.csv)
    │  └── supplier-inventory.csv (13 columns, supplier-ready)
    ↓  --check / --order (k-supplier-sync.py)
K-Dropshipping order CSV (/root/.dropship/orders/SD-{datestamp}.csv)
```

**Inventory table schema:**
| Column | Source | Example |
|--------|--------|---------|
| id | WooCommerce | 11 |
| name | WooCommerce | COSRX 스네일뮤신 |
| sku | WooCommerce (or generated) | KB-0011 |
| stock_quantity | WooCommerce | 50 |
| stock_status | WooCommerce | instock |
| price | WooCommerce | $20.00 |
| weight | WooCommerce | 60g |
| category | Auto-detected (keyword scoring) | beauty |
| supplier | Default | K-Dropshipping |
| supplier_sku | Generated | KD-KB00011 |
| reorder_point | Category-based | 20 (beauty) |
| lead_time_days | Warehouse-based | 2-5 (US) / 7-14 (Korea) |
| last_updated | Current timestamp | 2026-06-04 |

**Category detection** uses 100+ Korean and English keywords with scoring. The `detect_category()` function checks beauty > snacks > kpop > health priority. Each category has ~20-40 keywords.

**Supplier SKU format:** `KD-{KB|KS|KH|KP}{product_id:05d}` (e.g., KD-KB00011, KD-KS00027)

**Supplier inventory CSV** at `/root/.dropship/supplier-inventory.csv`:
13 columns: SKU, Product Name, Category, Supplier, Supplier SKU, Current Stock, Reorder Point, Lead Time, Cost Price, Sell Price, Margin %, Est. Monthly Sales, Status.

**k-supplier-sync.py flags:**
| Flag | Action |
|------|--------|
| `--check` | Print low-stock summary grouped by category |
| `--order` | Export ready-to-order CSV to `/root/.dropship/orders/` |
| `--all` | Include all products (not just low-stock) |
| `--supplier US` | Filter by US warehouse only |

**Reorder formula:** `order_qty = max(0, 2 × reorder_point − current_stock)`

See `references/k-inventory-setup.md` for full schema, keyword mapping, and supplier sync playbook.

**k-woo-import.py pattern (for developers):**
The script reads from SQLite `k_products` table where `status='active'`, maps Korean categories to English WooCommerce categories (auto-creates if missing), checks duplicates by product name search, and creates products with:
- `regular_price` from `sell_usd`
- `categories` → auto-created WC category
- `meta_data` fields `_cost_price` and `_margin_pct` for margin tracking
- `short_description` with Korean category + shipping badge
- `stock_quantity: 50, stock_status: instock`

See `references/k-woo-import-pattern.md` for the full import script template.

### Cron for K-Product Store

| UTC | Script | Function | Status |
|-----|--------|----------|--------|
| `*/15 * * * *` | `k-auto-order.py` | Auto-detect new pending orders, format fulfillment JSON, mark processing | ✅ Built + system crontab active |
| `0 6 * * 1` | `k-pricing.py --update --margin 60` | Weekly price recalibration (Monday) | ✅ Built + system crontab active |
| `0 0 * * 1` | `k-woo-import.py` | K-new product sync (weekly) | 🔲 Script ready, cron not yet active |
| `manual` | `k-mass-import.py` | Mass generate + batch import 500 products | ✅ Built (run once, not recurring) |

**Batch API rate-limiting note:** The WooCommerce batch endpoint (`/wc/v3/products/batch`) accepts up to 100 products per request, but batches of 20 with 3s pauses between every 5th batch avoid silent failures on constrained servers. 500 products = 25 batches.

System crontab entries live at `/root/.dropship/orders/cron.log` (order check) and `/root/.dropship/orders/pricing-cron.log` (pricing).

**⚠️ Cron on constrained server:** The system crontab (`/var/spool/cron/crontabs/root`) is the primary scheduler. Hermes cron jobs are secondary — use system crontab for script-only no_agent tasks to avoid Hermes scheduler overhead.

### Cron for General Dropshipping

```bash
# 매일 06:00 / 18:00 — 글로벌 19개국 분석
0 6,18 * * * echo "1\\n2.5\\nq" | python3 /root/scripts/global-mall.py >> /var/log/global-mall.log

# 매일 05:00 / 17:00 — 국가별 최적 공급업체 분석
0 5,17 * * * python3 /root/scripts/supplier-optimizer.py > /dev/null 2>&1

# 매일 08:00 / 20:00 — 풀 파이프라인
0 8,20 * * * python3 /root/scripts/dropship-auto.py >> /var/log/dropship-auto.log

# 매주 월 07:00 — 주간 현황
0 7 * * 1 python3 /root/scripts/dropship-auto.py --status >> /var/log/dropship-weekly.log
```

### Data Structure

- `k_products` — 20+ K-products (name_kr, name_en, cost, weight, sell, margin)
- `k_global_demand` — Product × Country matrix with demand score, local pricing, shipping, profit, margin
- `k_country_insight` — 22 countries with beauty/food/fandom demand scores, growth rate, best-seller

→ Full data: `references/k-product-global-demand.md` (440 datapoints, 22 countries)
→ Collection script: `/root/scripts/k-global-data.py`

## Hyperswitch Payment Orchestration (WooCommerce Plugin)

### Plugin: hyperswitch-checkout v1.6.1

Hyperswitch is an open-source payment orchestrator (Rust, 42K ⭐ on GitHub) that routes payments through 100+ gateways with automatic failover, smart routing, and unified reporting.

**WooCommerce plugin installation:**
```bash
docker exec kstore-wp wp --allow-root plugin install hyperswitch-checkout --activate
```

**Configuration (requires Hyperswitch account):**
1. Sign up at https://app.hyperswitch.io
2. Get API Key + Publishable Key from Developers → API Keys
3. Configure in WP Admin: WooCommerce → Settings → Checkout → Hyperswitch

**Plugin technical details:**
- Settings stored in WordPress option `woocommerce_hyperswitch_checkout_settings`
- `publishable_key` is used as `merchant_id` in API calls
- Two environments: Sandbox (`https://sandbox.hyperswitch.io`) and Production (`https://api.hyperswitch.io`)
- Compatible with Stripe plugin (both coexist — Hyperswitch can route to Stripe underneath)
- Supports card payments, wallets, BNPL, UPI — whichever gateways are configured in Hyperswitch dashboard

**Self-hosted option (full control):**
```bash
git clone https://github.com/juspay/hyperswitch
cd hyperswitch && docker compose up -d
# Requires PostgreSQL, Redis, 4+ GB RAM
```

> See `payment-architecture` skill for PortOne (KR) + Hyperswitch (global) routing strategy.

Hyperswitch is an open-source payment orchestrator (Rust, 42K ⭐ on GitHub) that routes payments through 100+ gateways with automatic failover, smart routing, and unified reporting.

**WooCommerce plugin installation:**
```bash
docker exec kstore-wp wp --allow-root plugin install hyperswitch-checkout --activate
```

**WooCommerce plugin installation (already built in reference session):**
```bash
docker exec kstore-wp wp --allow-root plugin install hyperswitch-checkout --activate
# → Plugin: Hyperswitch Checkout for WooCommerce v1.6.1
# → Activates alongside existing Stripe plugin (both coexist)
```

**Configuration (requires Hyperswitch account):**
1. Sign up at https://app.hyperswitch.io
2. Get API Key + Publishable Key from Developers → API Keys
3. Configure in WP Admin: WooCommerce → Settings → Checkout → Hyperswitch

**Plugin technical details:**
- Settings stored in WordPress option `woocommerce_hyperswitch_checkout_settings`
- `publishable_key` is used as `merchant_id` in API calls
- Two environments: Sandbox (`https://sandbox.hyperswitch.io`) and Production (`https://api.hyperswitch.io`)
- Detected via environment variable or plugin settings toggle
- Compatible with Stripe plugin (Hyperswitch can route to Stripe underneath)
- Supports card payments, wallets, BNPL, UPI — whichever gateways are configured in Hyperswitch dashboard

**Plugin key code references (from hyperswitch-checkout.php):**
| Line | Purpose |
|------|---------|
| 78:82 | Sandbox/Production URL switching |
| 100:105 | Publishable key → merchant_id mapping |
| 285:315 | Form fields: api_key, publishable_key |
| 469:480 | Payment creation via POST /payments |
| 750:773 | Capture & Refund endpoints |

**Running alongside Stripe:** Both plugins can coexist. Hyperswitch handles frontend checkout; Stripe remains as a fallback processor underneath Hyperswitch or for direct API access.

**Self-hosted option (full control):**
```bash
git clone https://github.com/juspay/hyperswitch
cd hyperswitch && docker compose up -d
# Configure connectors (Stripe, PayPal, etc.) via Hyperswitch Dashboard
# Update WooCommerce plugin Hyperswitch URL → self-hosted instance
```
Requires PostgreSQL, Redis, 4+ GB RAM. 225 server has 15.6GB → sufficient.

> See `payment-architecture` skill for detailed architecture (split KR/international routing, PortOne + Hyperswitch strategy).

## Payment Processing for US-Targeted Dropshipping

When selling to US customers, the payment processor + legal entity choice directly impacts trust, fees, and cash flow.

### Best Option: US LLC + Stripe

| Step | Cost | Time | Notes |
|------|------|------|-------|
| Wyoming LLC (Firstbase) | $100 | 1~3d | Non-resident friendly, no state tax |
| IRS EIN | $0 | 1~2d | Included with Firstbase |
| Mercury Bank | $0 | 1~3d | Online, no US address needed |
| Stripe account | $0 | 1~2d | US LLC + Mercury routing |
| WooCommerce Stripe plugin | $0 | 10min | Native integration |

### Why US LLC Wins for K-Product Store

1. **Customer trust** — US address/LLC = 30%+ conversion lift
2. **USD settlement** — pay K-Dropshipping in USD, no FX fees
3. **Zero US tax** — non-resident with no US-source income = $0 US tax
4. **Annual cost** — ~$200/yr (registered agent + state fee)

### Quick Fee Comparison ($5K/mo revenue)

| Metric | US LLC + Stripe | Airwallex | Australia + Stripe |
|--------|----------------|-----------|-------------------|
| Card fee (2.9% vs 2.8%) | -$145 | -$140 | -$155 (3.1%) |
| FX fee (USD vs AUD) | **$0** | -$25 | -$100 |
| Entity cost/year | -$200 | $0 | -$2,000 |
| **Annual net** | **$58,060** 🏆 | $58,020 | $54,940 |
| Settlement time | 7d | 7~30d ⚠️ | 7~14d |
| US customer trust | **Highest** | Low | Low |

### Airwallex as Fallback

- No entity needed to start — good for testing before LLC
- Lower swap rate (2.8%+$0.30) and FX (0.5%)
- WooCommerce plugin available
- **Downside:** settlement 7~30 days (cash flow pain), low US trust

### ❌ Australia Entity — Not Recommended

- Requires Australian resident director ($500~1k/yr)
- AUD settlement → 2% FX loss on every USD sale
- Annual accounting/compliance $1k~2k
- US customers distrust Australian stores

See `references/payment-processing-comparison.md` for full detail with setup walkthrough.

## WooCommerce Deployment on Constrained Server (225 Server Pattern)

When the root partition is 99~100% full (common on long-running VPS), all new deployments must go on `/data`:

```
/dev/vda1 (root):  232G → 1~3G free  ⚠️
/dev/vdb1 (/data): 1007G → 934G free ✅
```

**Key rules:**
- MariaDB data → `/data/db/k-store/`
- WordPress files → `/data/www/k-store/`
- Docker Compose → `/data/docker/wp-kstore/`
- PHP config → `/data/docker/wp-kstore/php.ini`

**Port allocation check** — verify free ports first: `ss -tlnp | grep <port>`. Known busy ports: 8080(loops), 8082(IPFS), 3000(Mastodon), 8008(Synapse), 8070(feedpushr), 8191(flaresolverr), 9000(rustfs). Available: 8084(WP), 8085(phpMyAdmin).

**WP-CLI gotcha:** Must use `--allow-root` flag inside Docker containers. After WordPress 7.0 upgrade, run `wp core update-db --allow-root` to trigger database schema migration.

**WooCommerce version constraint:** Requires WordPress ≥6.9. If running older WP, update first: `wp core update --allow-root`.

**REST API auth pitfall — Media uploads require Application Password, not WooCommerce API keys:**
WooCommerce API keys (consumer key + secret) only authenticate `wc/v3/` endpoints. They return HTTP 401 on `wp/v2/media` and other WordPress core REST endpoints. To upload product images programmatically:

```bash
docker exec kstore-wp wp --allow-root user application-password create admin <description> --porcelain
```

Then in Python:
```python
wp_auth = ("admin", "<app_password>")
files = {"file": ("image.jpg", open("image.jpg", "rb"), "image/jpeg")}
r = requests.post("https://k-store.privseai.com/wp-json/wp/v2/media", auth=wp_auth, files=files)
img_id = r.json().get("id")
# Then assign to product via WooCommerce API (which uses wc/v3 keys)
requests.put("https://k-store.privseai.com/wp-json/wc/v3/products/<id>", auth=wc_auth, json={"images": [{"id": img_id}]})
```

## 🚨 Current Status (2026-06-16)

| Store | URL | Status | Notes |
|-------|-----|--------|-------|
| **Storefront (PHP)** | `kstore.privseai.com` | ✅ **LIVE** | 38 K-products, custom PHP, Apple-style UI |
| **WooCommerce (WP)** | `k-store.privseai.com` | ❌ **DOWN** | Docker not running — Cloudflare 525 |
| **Auto-Order Cron** | `k-auto-order.py` | ⚠️ **Cron runs but errors** | No WooCommerce backend to process orders |
| **Products in DB** | `/root/.dropship/dropship.db` | ✅ 15 products | Margin-tracked |
| **Actual Orders** | — | ❌ **0 orders** | Storefront is display-only without backend |
| **K-Pricing Cron** | Weekly (Mon) | ✅ Active | Maintains 60% target margin |
| **Product Images** | S3 + local | ✅ Generated | Brand-gradients + Pexels |
| **Flux Image Gen** | `/root/scripts/kstore_flux_gen.py` | ⏸️ Needs Replicate API token |

**🔴 Blocker:** WooCommerce Docker is down — start it with `cd /mnt/storage/docker/wp-kstore && docker compose up -d`. The k-auto-order.py cron will then automatically process pending orders.

### 🚨 WooCommerce Docker not running (no orders being processed)

The `kstore.privseai.com` PHP frontend can show products fine while the WooCommerce backend at `k-store.privseai.com` is completely dead — returning Cloudflare 525. This means **no orders can be placed** even though the store looks great. Diagnose:

```bash
# Check if WooCommerce Docker is running
docker ps | grep kstore-wp
# If nothing shows, start it:
cd /mnt/storage/docker/wp-kstore && docker compose up -d
# Verify: curl -sI https://k-store.privseai.com → expect HTTP/2 200
```

The `k-auto-order.py` cron runs every 15 min but will error-out if WooCommerce Docker is down. Fix order = start Docker first, then the cron automatically processes backlogged pending orders.

**🚨 WooCommerce 10.x Coming Soon mode (critical pitfall):** After installing WooCommerce + importing products, the shop page may show "Great things are on the horizon" instead of products. WooCommerce 10.x defaults `woocommerce_coming_soon = yes` — this hides the entire product catalog from the frontend. Fix immediately after setup:

```bash
docker exec kstore-wp wp --allow-root option update woocommerce_coming_soon no
docker exec kstore-wp wp --allow-root option update woocommerce_store_pages_only no
docker exec kstore-wp wp --allow-root cache flush
```

Without this, ALL products appear invisible. Check this FIRST whenever the shop page shows an empty "coming soon" state.

See `references/k-store-woocommerce-deployment.md` for full Docker Compose file, Caddy config, Apple CSS (Storefront override patterns), WP-CLI installation checklist, and credential reference.

### WooCommerce REST API Key Generation (via wp-cli)

After WooCommerce is installed, generate API keys for auto-import scripts:

```bash
# Install wp-cli inside Docker container if not present
docker exec -w /var/www/html kstore-wp bash -c "curl -sO https://raw.githubusercontent.com/wp-cli/builds/gh-pages/phar/wp-cli.phar && chmod +x wp-cli.phar && mv wp-cli.phar /usr/local/bin/wp"

# Generate consumer key + secret via PHP eval
docker exec kstore-wp wp --allow-root eval '
global $wpdb;
$table = $wpdb->prefix . "woocommerce_api_keys";
// Delete any existing key with same description first
$wpdb->delete($table, array("description" => "k-woo-import"));

$raw_consumer_key = "ck_" . bin2hex(random_bytes(32));
$consumer_secret = "cs_" . bin2hex(random_bytes(16));

$data = array(
    "user_id" => 1,
    "description" => "k-woo-import",
    "permissions" => "read_write",
    "consumer_key" => wc_api_hash($raw_consumer_key),
    "consumer_secret" => $consumer_secret,
    "truncated_key" => substr($raw_consumer_key, 0, 7),
);
$wpdb->insert($table, $data);
echo "CONSUMER_KEY:" . $raw_consumer_key . "\n";
echo "CONSUMER_SECRET:" . $consumer_secret . "\n";
'

# Test API connection
CONSUMER_KEY="<generated_key>"
CONSUMER_SECRET="<generated_secret>"
curl -s -u "${CONSUMER_KEY}:${CONSUMER_SECRET}" \
  "https://k-store.privseai.com/wp-json/wc/v3/products?per_page=1"
```

**⚠️ `wc_api_hash()` uses HMAC-SHA256 with 'wc-api' secret.** Store the raw key (`ck_xxx`) in scripts; the DB stores the hash automatically.

## Apple-Style WooCommerce Themes (Free vs Premium)

When building a US-targeted WooCommerce store, these free and premium options deliver Apple-like minimal design:

### Free: Kadence (Recommended) 🏆

**Kadence** is now the preferred free option over Storefront. Install via WP admin or:

```bash
docker exec kstore-wp wp --allow-root theme install kadence --activate
```

Kadence built-in Apple characteristics:
- `-apple-system` San Francisco font stack (no Google Fonts = GDPR-safe)
- 60%+ white space default
- Responsive grid layout
- Header builder (logo left, menu right, cart in corner — Apple-style)

After activation, add the reference CSS at `references/kadence-apple-css.md` via one of these methods:

**Method A — WP CLI (fastest, headless):**
```bash
docker exec kstore-wp wp --allow-root eval '
$css = file_get_contents("path/to/kadence-apple-css.md");
// Strip markdown fences if needed, extract CSS between ```css and ```
preg_match("/```css\\n(.+?)\\n```/s", $css, $m);
wp_update_custom_css_post($m[1]);
echo "Apple CSS applied via custom_css_post\n";
'
```

**Method B — Appearance → Customize → Additional CSS** (manual, UI)

**Method C — Enqueue in functions.php** (production, theming)

```css
/* Enqueue via Appearance → Customize → Additional CSS, or via functions.php */

/* Apple blue CTA buttons */
.single_add_to_cart_button, .wp-block-button__link, .wc-block-components-button {
    background: #0071e3 !important;
    border-radius: 50px !important;
    font-weight: 400 !important;
}

/* Dark text throughout */
body, .product_title, .woocommerce-loop-product__title {
    color: #1d1d1f;
}

/* Gold star rating */
.star-rating span { color: #ff9f0a; }

/* Product gallery soft background */
.woocommerce-product-gallery {
    background: #fafafa;
    border-radius: 20px;
    padding: 20px;
}
```

**⚠️ Kadence Pro warning:** The free version is 80% feature-complete. Only upgrade to Pro ($59/yr) if you need advanced header styles, sticky headers, or conditional element display.

### Premium: Savoy ($59 ThemeForest)

Best premium choice if budget allows. See demo at `savoy.nordicmade.com`.

### Fallback: Storefront CSS Overrides

If Kadence has compatibility issues:

```css
/* Apple blue CTA */
.single_add_to_cart_button, .products .product:hover .button {
    background: #0071e3;
    border-radius: 50px;
    text-transform: none;
    font-weight: 400;
}
/* Apple dark text */
body, .product_title, .woocommerce-loop-product__title {
    color: #1d1d1f;
}
/* Apple gold stars */
.star-rating span { color: #ff9f0a; }
/* Soft gallery background */
.woocommerce-product-gallery {
    background: #fafafa;
    border-radius: 20px;
    padding: 20px;
}
```

Enqueue via `functions.php`: `wp_enqueue_style("kstore-apple", content_url("/uploads/kstore/kstore-apple.css"), [], "1.0")`.

⚠️ **warning:** When using `echo -e '\n...\n' >> functions.php` pattern from shell heredocs, `-e` can leak as literal text. Fix with `sed -i '/^-e$/d' functions.php`.

## American Shopping Mall Design Preferences

When building a US-targeted WooCommerce store, these are the TOP 10 design styles Americans respond to:

| Rank | Style | Core Principle | K-Store Application |
|------|-------|---------------|-------------------|
| 1 | **Clean Minimal** | White space 60%+, 1 CTA | Apple-like product hero |
| 2 | **Bold Lifestyle** | Aspirational hero images | Korean street style photos |
| 3 | **Trust/Review-First** | ★★★★★ + FREE ship badge | Amazon-style product page |
| 4 | Premium Editorial | Magazine layout | K-beauty story articles |
| 5 | Social Commerce | UGC video at top | TikTok reviews on product page |
| 6 | Brand Storytelling | Transparency, values | "Why K-Beauty?" page |
| 7 | Grid Discovery | Visual browsing | Infinite scroll category |
| 8 | Deal-Focused | Sale badges, timer | Limited drops |
| 9 | Subscription/Convenience | 3-step explainer | Monthly K-box |
| 10 | Mobile-First | 72% traffic, 1-click | Apple Pay + mobile checkout |

**Optimal combo for K-Beauty:** Clean Minimal (home) + Amazon Reviews (product) + Mobile-First (all).

See `references/american-design-preferences.md` for full breakdown.

### Apple-Style WordPress Theme Recommendations

When building a US-targeted WooCommerce store, the most effective design style is **Clean Minimal (Apple.com style)**. These are the TOP 5 WooCommerce themes that best replicate Apple's product-focused aesthetic:

| Rank | Theme | Price | Builder | Apple Score | Speed | Best For | Demo |
|------|-------|-------|---------|-------------|-------|----------|------|
| 1 | **Savoy** | $59 | Elementor/WPBakery | 5/5 | Fast | K-Beauty, premium brands | savoy.nordicmade.com |
| 2 | **Konte** | $49 | Elementor/WPBakery | 4/5 | Fast | Quick start, light weight | konte.8theme.com |
| 3 | **Aurum** | $59 | Elementor/WPBakery | 4/5 | Fast | Visual-heavy stores | aurum.nordicmade.com |
| 4 | **Sober** | $39 | Elementor/WPBakery | 4/5 | Fast | Editorial, storytelling | sober.8theme.com |
| 5 | **XStore** | $59 | Elementor/WPBakery | 4/5 | Medium | Multi-purpose + Apple skins | xstore.8theme.com |

**Savoy** is the gold standard (NordicMade, Apple-style specialists). White space 60%+, full AJAX, mobile-first. Installation: ThemeForest purchase → upload → 1-click demo import → 30min to store launch.

**Avoid for Apple style:** Divi, Avada, Flatsome (too heavy, not minimal).

Theme $39~59 (one-time) + hosting $10~30/mo + WooCommerce (free) + Stripe (2.9%+$0.30).

## User Communication Style

When working with Danang (Korean-speaking user):
- Use very short, direct Korean commands/summaries only
- No explanations, no questions — just execute
- Deliver results in compact tables with AUD pricing
- Always include CJ shipping-to-Australia cost in margin calculations
- Default platform = Amazon AU, default markup = 2.5x
- Save all reports to Obsidian at `/root/obsidian-vault/Dropship/`
- **"만들어봐" means "build the tool now"** — do not just research/explain, write the Python script and run it
- **Global scope**: covers US, KR, CA, VN, AU, JP, SG, GB, DE — not just Australia
- **Concrete numbers**: give actual USD/AUD prices, margins, fees — never abstract advice
- **Very short Korean commands**: user speaks in 1-3 word commands like "어디", "아니", "1.2.3" — these mean "where", "no/that's not right", and "do items 1, 2, and 3" respectively. Never ask questions back. Never explain unless specifically asked.
- **"1.2.3 전부 실행"**: When user says "execute all three", use `delegate_task` with parallel tasks array to execute them simultaneously — not sequentially. Report only the combined final result.
- **"잘 저장해놔" (save them well)**: When user sends GitHub URLs, they want tools saved to memory immediately. Save each tool with name, repo, description, stars, language. Keep a running list. After saving, summarize what was stored. Tools should be retained across sessions.
- **URL-only messages**: When user sends only a GitHub URL with no other text, it is a command to check the repo description and save it. Do not ask questions back.
- **"너가체크해서 수정해"**: when user says "you check and fix it", they want complete end-to-end handling without status updates. Report only final result with ✅/❌ markers.

## Reference Files

- `references/architecture.md` — Detailed 5-layer architecture with data flow
- `references/k-store-woocommerce-deployment.md` — Docker Compose deployment on constrained server, Apple Storefront CSS, Caddy config, WP-CLI commands, credential reference
- `references/k-shipping-comparison.md` — Korean product shipping: 5 methods × 22 countries
- `references/implementation-phases.md` — Phase-by-phase breakdown with durations
- `references/shopify-spy-quickref.md` — Shopify-Spy CLI usage and output format
- `references/aliexpress-scraper-quickref.md` — AliExpress scraper API and sample output
- `references/cj-dropshipping-shipping-2026.md` — CJ Dropshipping global shipping rates, 19 countries
- `references/vietnam-youth-dropshipping-market.md` — Vietnam youth market analysis
- `references/global-ecommerce-penetration-2026.md` — Country-by-country e-commerce data
- `references/premium-brand-aggregation-strategy.md` — Premium brand strategy and legal risks
- `references/korean-dropshipping-case-studies.md` — Korean dropshipping case studies
- `references/us-supplier-signup-guide.md` — US supplier signup flow with Google account (Spocket, Zendrop, Printful), shipping comparison, and recommended registration sequence
- `references/supplier-optimizer-guide.md` — Country-specific supplier matching: best supplier per region, scoring logic, one-store-global playbook
- `references/platform-comparison-guide.md` — Self-hosted dropshipping store platform comparison: Shopify/WooCommerce/BigCommerce/Squarespace/Wix/SellShop/ShopBase/Shift4Shop/Ecwid/Adobe Commerce — full TOP 10 ranking
- `references/famous-dropshipping-stores.md` — Real-world successful dropshipping stores competitive benchmark (BlendJet, Inspire Uplift, Meowingtons, Notebook Therapy, Oddity Mall + honorable mentions)
- `references/famous-woocommerce-stores.md` — TOP 10 WooCommerce stores (Nalgene, Tony's Chocolonely, Herbivore Botanicals, Swagtron, Magna Tiles, Taylor Stitch, Sodashi, Rotimatic, Kawaii Box, Stella & Chewy's) with traffic/revenue/niche
- `references/woocommerce-best-products.md` — WooCommerce best-selling products with margin analysis per unit (Mini Projector, Portable Blender, Scalp Massager 65% margin, etc.)
- `references/payment-processing-comparison.md` — US LLC + Stripe vs Australia vs Airwallex: fees, setup, tax, execution checklist
- `references/american-design-preferences.md` — American e-commerce design style TOP 10 with K-store application
- `references/k-woo-import-pattern.md` — K-WooCommerce import script architecture, API key setup, category mapping, duplicate detection, and extension guide for K-Dropshipping API integration

## Absorbed Skills

The following related skills have been consolidated into this umbrella. Their content is preserved as references:

| Former Skill | Reference File | Topic |
|---|---|---|
| dropshipping-analysis | `references/dropshipping-analysis.md` | Product research, price comparison, margin analysis |
| ecommerce-research | `references/ecommerce-research.md` | Market research for e-commerce and dropshipping |
