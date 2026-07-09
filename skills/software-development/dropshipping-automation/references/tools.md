# Tool Reference

## Product Discovery

### Product_Discovery_Automation
- **URL**: https://github.com/nro111/Product_Discovery_Automation
- **Stars**: ★70
- **Language**: Python (Selenium + PhantomJS) — 2016 project, may need updates
- **Flow**: Amazon Bestseller categories → subcategories → products → AliExpress search → price comparison → margin calculation
- **Files**: `Main.py`, `Amazon/Amazon_Scraper.py`, `AliExpress/AliExpress_Scraper.py`
- **Note**: Uses PhantomJS (deprecated). Update to Selenium Chrome/Chromium for modern use.

## Product Scraping

### shopify-spy
- **URL**: https://github.com/429er/shopify-spy (originally ndgigliotti/shopify-spy)
- **Stars**: ★108
- **Language**: Python (Scrapy framework)
- **Install**: `pip install shopify-spy` or `pipx install shopify-spy`
- **Platforms**: Shopify (`/products.json`), WooCommerce (`/wp-json/wc/store/v1/products`)
- **Key flags**: `--peek` (1-item sample), `--limit N`, `--images`, `--collections`, `--ignore-robots`
- **Output format**: JSONL (default), JSON, CSV, XML
- **Output path**: `./output/data/{spider}_{timestamp}.jsonl`
- **Status file**: `./output/status/{spider}_{timestamp}_status.json`
- **Sample output**: `{product: {title, variants, images}, url, store, image_urls}`

### aliexpress-product-scraper
- **URL**: https://github.com/sudheer-ranga/aliexpress-product-scraper
- **Stars**: ★290
- **Language**: JavaScript (Node.js 24+, Puppeteer with stealth plugin)
- **Install**: `npm install aliexpress-product-scraper`
- **Usage**: `import scrape from 'aliexpress-product-scraper'; const data = await scrape('1005007429636284');`
- **Options**: `reviewsCount` (20), `filterReviewsBy` (star), `puppeteerOptions`, `timeout` (60000ms)
- **Data returned**: title, categoryId, productId, quantity, description, orders, storeInfo, ratings, images, reviews, variants/prices, specs, shipping, currencyInfo

## AI Marketing

### ai-business-skills
- **URL**: https://github.com/minhnv0807/ai-business-skills
- **Stars**: ★405
- **Language**: Markdown (Agent Skills Specification format — same as Hermes Agent)
- **Total skills**: 60 (29 VN + 30 Global + 1 Foundation)
- **Agents**: 5 (mkt-strategist, content-producer, performance-analyst, channel-operator, personal-brand-builder)
- **Workflows**: 15
- **Target regions**: US, EU, SEA, LATAM (Global cluster) + Vietnam (VN cluster)
- **License**: MIT
- **Install options**: Claude Code Plugin, `git clone + install.sh`, or copy `.md` files as system prompts
- **Key dropshipping skills**: 29-dropshipping-mastery-global (flagship), 05-ad-copy-global, 04-script-video-global, 12-landing-page-brief-global, 14-email-marketing-global, 17-pricing-strategy-global

## Storefront

### headless-dropshipping-starter
- **URL**: https://github.com/notrab/headless-dropshipping-starter
- **Stars**: ★830
- **Stack**: Next.js (TypeScript) + Snipcart + Printful + Tailwind CSS
- **Deployment**: Vercel (one-click)
- **Setup requirements**: Snipcart account (API key), Printful account (API key)
- **Key files**: `src/pages/index.tsx` (product grid), `src/components/Product.tsx` (product card), `src/pages/api/snipcart/webhook.ts` (order webhook), `src/lib/printful-client.ts` (Printful API)

### Openfront E-commerce
- **URL**: https://github.com/openshiporg/openfront
- **Stars**: ★79
- **Description**: Shopify alternative — Next.js + KeystoneJS + PostgreSQL
- **Features**: 78+ data models, multi-regional support, gift card/claims systems

## Fulfillment

### Openship
- **URL**: https://github.com/openshiporg/openship
- **Stars**: ★1,161
- **Stack**: Next.js 15 + KeystoneJS 6 + PostgreSQL + Tailwind + shadcn/ui
- **License**: AGPL-3.0
- **Core concept**: Order router connecting Shops → Channels
  - **Shops**: Where orders come from (Shopify, WooCommerce, custom API)
  - **Channels**: Where orders are fulfilled (3PL, supplier Shopify, Google Sheets, email)
  - **Links**: Auto-forward all orders from a shop to a channel
  - **Matches**: Product-level mapping between shop SKU and channel SKU
- **Demo**: https://os.openship.org (user: os@openship.org / pass: k54f5JaPI1gXze9IWD0%f!Sg@YQ*@ACyBv2)
- **Part of Openfront Ecosystem**: Openfront E-commerce + Openfront Restaurant + Openship
