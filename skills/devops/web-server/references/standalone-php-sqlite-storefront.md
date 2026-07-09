# Standalone PHP + SQLite Storefront

A lightweight, zero-framework storefront pattern using Caddy + PHP-FPM + SQLite.

## When to Use

- You need a simple product catalog (not a full e-commerce platform)
- You don't want WordPress/WooCommerce overhead
- Products are static or rarely updated
- The store is a catalog/showcase, not a transactional shop

## Two Product Backends

### SQLite (large catalogs, 1000+ products)
Products pre-loaded into a `products.db` file. PHP queries, paginates, and sorts.

**Schema example:**
```sql
CREATE TABLE products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    brand TEXT,
    category TEXT,
    price_original TEXT,
    price_sale TEXT,
    discount TEXT,
    image TEXT,
    url TEXT,
    badges TEXT
);
```

### Hardcoded PHP Array (small catalogs, 30-100 items)
Products defined inline in `index.php`. No database dependency. Easier to edit directly.

```php
$products = [
  ['name' => 'Product Name', 'brand' => 'Brand', 'cat' => 'k-beauty', 'price' => 15.00, 'orig' => 25.00, 'img' => 'https://...', 'badge' => 'Bestseller'],
];
```

## Caddy Configuration

```caddyfile
store.yourdomain.com {
    tls /etc/letsencrypt/live/yourdomain.com/fullchain.pem /etc/letsencrypt/live/yourdomain.com/privkey.pem
    encode gzip
    header {
        Cache-Control no-cache, no-store, must-revalidate
        X-Frame-Options SAMEORIGIN
        X-Content-Type-Options nosniff
    }
    root * /var/www/store
    php_fastcgi unix//run/php/php8.3-fpm.sock
    file_server
}
```

## Critical Rules

### 1. Product Links Must NOT Point to External Source Sites
When data is sourced from another domain (e.g., miraon.org), strip the external URL:
```php
// ❌ Opens external site — user leaves your store
<a href="<?=htmlspecialchars($url)?>" target="_blank" rel="noopener">

// ✅ Stays on your store
<a href="/" class="product-card">
```

### 2. Multi-Agent File Modification Mitigation
When multiple agents edit the same file, `patch` fails because the file changes between reads. Use `sed -i`:
```bash
sed -i 's/OLD_NAME/NEW_NAME/g' /var/www/store/index.php
```

### 3. Branding Isolation
Replace all source-site branding (logo, name, footer references) with your own:
- Change `<title>` to your store name
- Update header logo/text
- Remove footer references to source domain
- Change language to target market language

## Product Image Sourcing

### Amazon (via browser)
1. `browser_navigate` to `https://www.amazon.com/s?k=<product>`
2. Click first result
3. Extract image URL:
   ```javascript
   document.querySelector('#landingImage')?.getAttribute('src')
   ```
4. Amazon `m.media-amazon.com` URLs work without auth

### Google Images (fallback)
Navigate to `https://www.google.com/search?tbm=isch&q=<product>` and extract image from search results.
