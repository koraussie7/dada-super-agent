# AliExpress Product Scraper Quick Reference

## Requirements
- **Node.js >= 24.0.0** (required — uses modern ES features + Puppeteer)

## Installation
```bash
npm install aliexpress-product-scraper
# or for project:
npm install aliexpress-product-scraper@latest
```

## Basic Usage
```javascript
import scrape from 'aliexpress-product-scraper';

// Scrape by product ID
const data = await scrape('1005007429636284');
console.log(data.title, data.salePrice);
```

## Options
```javascript
const data = await scrape('1005007429636284', {
  reviewsCount: 50,           // Number of reviews (default: 20)
  filterReviewsBy: 'all',     // Star filter: 'all' | 1 | 2 | 3 | 4 | 5
  puppeteerOptions: {
    headless: true,
    args: ['--no-sandbox']
  },
  timeout: 90000,             // Navigation timeout in ms (default: 60000)
});
```

## Sample Output Fields
| Field | Description |
|-------|-------------|
| `title` | Product title |
| `productId` | AliExpress product ID |
| `images` | Array of image URLs |
| `description` | HTML description |
| `variants.options` | Option types (color, size, etc.) |
| `variants.prices` | SKU-level prices (original + sale) |
| `originalPrice` | Min/max original price |
| `salePrice` | Min/max sale price |
| `reviews` | Array of review objects with ratings, text, photos |
| `ratings` | Star distribution summary |
| `shipping` | Array of shipping options with cost + delivery time |
| `storeInfo` | Store name, logo, rating, isTopRated |
| `specs` | Product specifications (key-value pairs) |
| `currencyInfo` | Currency code |
| `orders` | Total order count |
| `quantity` | Total/available stock |

## Troubleshooting
| Issue | Fix |
|-------|-----|
| "Cannot find module" | Check Node.js >= 24 |
| Puppeteer Chrome not found | `npx puppeteer browsers install chrome` |
| Timeout errors | Increase timeout: `{ timeout: 90000 }` |
| Empty data | Product may be unavailable or blocked |
