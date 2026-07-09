# Architecture — 5-Layer Dropshipping Automation System

## Layer 1: Product Discovery

| Tool | Function | Method |
|------|----------|--------|
| `Product_Discovery_Automation` (★70) | Amazon bestsellers → AliExpress price comparison | Selenium/Python — scrapes Amazon bestseller categories, extracts products, searches AliExpress for matches, calculates margin |

**Data flow**: Amazon BSR → product list → AliExpress search → price compare → margin calc → winning products

## Layer 2: Product Scraping

| Tool | Stores | Data Extracted |
|------|--------|----------------|
| `shopify-spy` (★108) | Shopify, WooCommerce | Title, price, variants, images, collections, JSONL output |
| `aliexpress-product-scraper` (★290) | AliExpress (by productId) | Title, images, variants/prices, reviews with photos, shipping, specs, store info |

**Note**: shopify-spy uses Scrapy (Python), aliexpress-scraper uses Puppeteer (Node.js 24+) with stealth plugin.

## Layer 3: AI Marketing

**`ai-business-skills`** (★405) — 60 production-ready skills (29 VN + 30 Global + 1 Foundation)

### Key skills for dropshipping:
| Priority | Skill | Output |
|----------|-------|--------|
| P0 | `29-dropshipping-mastery-global` | Full pipeline playbook (12 chapters) |
| P0 | `dropshipping-launch-global` (workflow) | 30-day launch plan with Gantt chart |
| P1 | `05-ad-copy-global` | 6 ad variations (TOFU/MOFU/BOFU), dropshipping mode |
| P1 | `04-script-video-global` | TikTok/Reels scripts, 5 hook types, viral score |
| P1 | `12-landing-page-brief-global` | Single-product LP, urgency/scarcity, mobile-first |
| P1 | `14-email-marketing-global` | Abandoned cart, welcome, post-purchase, win-back (4 regions) |
| P1 | `17-pricing-strategy-global` | 3-5x markup, BE-ROAS, price ladder |

## Layer 4: Storefront

| Tool | Stack | Payment | Deployment |
|------|-------|---------|------------|
| `headless-dropshipping-starter` (★830) | Next.js + TypeScript + Tailwind | Snipcart | Vercel |
| `openfront` (★79) | Next.js + KeystoneJS + Tailwind | Stripe (built-in) | Vercel/Railway |

**Snipcart integration points**: Product cards, cart, checkout, webhooks (order.completed → fulfillment).

## Layer 5: Fulfillment

**`openship`** (★1,161) — Order router connecting Shops → Channels.

### Core concepts:
- **Shops**: Where orders come from (Shopify, WooCommerce, custom)
- **Channels**: Where orders are fulfilled (3PL, supplier Shopify, email, Google Sheets)
- **Links**: Connect a shop to a channel for automatic forwarding
- **Matches**: Product-level mapping between shop products and channel products

### Supported channels:
- Shopify supplier stores
- 3PL fulfillment services
- Custom channels (email, Google Sheets, webhooks)
- ShipEngine/Shippo for shipping rate calculation

## Data Flow Diagram

```
Amazon BSR ──→ Product_Discovery_Automation
                     │
                     ▼
              Winning Product List
                     │
        ┌────────────┼────────────┐
        ▼            ▼            ▼
  shopify-spy   aliexpress-    manual entry
  (competitors)  scraper
        │            │
        └────────────┘
               ▼
        Product Database
               │
        ai-business-skills
        (descriptions, ad copy, email, SEO, pricing)
               │
               ▼
        headless-dropshipping-starter / Openfront
        (Snipcart checkout)
               │
               ▼
         🚀 OPenSHIP
        (order router)
        ┌────┴────┐
        ▼         ▼
    Printful   AliExpress/Spocket/CJ
    (POD)      (dropshipping)
```
