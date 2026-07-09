# Shopify-Spy Quick Reference

## Installation
```bash
pip install shopify-spy
# or
pipx install shopify-spy
```

## Common Commands

```bash
# Quick peek (1 item, no file output)
shopify-spy scrape --peek https://hotstore.com

# Scrape with limit
shopify-spy scrape https://hotstore.com --limit 50

# Include collections and images
shopify-spy scrape https://hotstore.com --collections --images

# WooCommerce store
shopify-spy scrape --platform woocommerce https://some-store.com

# Multiple stores from file
shopify-spy scrape --url-file stores.txt

# Custom output
shopify-spy scrape https://hotstore.com --output ./my-data --format json

# Bypass robots.txt
shopify-spy scrape --ignore-robots https://hotstore.com
```

## Output Structure
```json
{
  "product": {
    "title": "Product Name",
    "variants": [{ "price": "29.99", ... }],
    "images": [{ "src": "https://...", ... }],
    ...
  },
  "url": "https://store.com/products/item",
  "store": "store.com",
  "image_urls": ["https://..."]
}
```

## WooCommerce Output
```json
{
  "id": 123,
  "name": "Product Name",
  "prices": { "price": "5200", "currency_code": "USD", "currency_minor_unit": 2 },
  "images": [{ "src": "https://..." }],
  "store": "store.com"
}
```
Note: WooCommerce prices are in minor currency units (divide by 10^unit).

## Parsing with jq
```bash
# Extract titles
cat output/*.jsonl | jq '.product.title'

# Extract price + title
cat output/*.jsonl | jq '{title: .product.title, price: .product.variants[0].price}'
```
