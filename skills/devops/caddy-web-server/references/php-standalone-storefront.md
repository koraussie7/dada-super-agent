# Standalone PHP Storefront + SQLite Deployment

A lightweight alternative to Docker WordPress for serving e-commerce/product listing sites.

## Architecture

```
User → Cloudflare → Caddy (443) → PHP-FPM (unix socket) → PHP app → SQLite DB
```

No Docker, no WordPress, no MySQL — just a single PHP file + SQLite database + Caddy.

## When to Use

| Scenario | Why | Example |
|----------|-----|---------|
| Product catalog with 100-10K items | SQLite handles this easily, no MySQL needed | replica store, dropshipping catalog |
| No user registration / login | No session/auth complexity | browse-only storefront |
| Read-heavy with rare writes | SQLite handles concurrent reads well | product listing, gallery |
| Single-server deployment | No replication needed | small-to-medium store |
| Quick prototype → production | Single PHP file = instant deploy | MVP storefront |

## When NOT to Use

- User accounts / auth / shopping cart (need session management → WordPress/WooCommerce or a proper framework)
- Write-heavy (many concurrent orders) — SQLite locks on write
- Multi-server deployment
- Need admin dashboard (WordPress admin is hard to beat)

## Deployment Steps

### 1. Create the PHP file

A single `index.php` that:
- Connects to SQLite: `$db = new SQLite3('/path/to/products.db');`
- Queries products with pagination, category filter, sort
- Renders HTML with inline CSS (variables for theming)
- Handles all GET params (`page`, `cat`, `sort`)

### 2. Create the SQLite database

```bash
sqlite3 /var/www/store/data/products.db "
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
"
```

### 3. Caddy Configuration

```caddy
k-store.privseai.com {
    tls admin@example.com
    encode gzip

    root * /var/www/store
    php_fastcgi unix//run/php/php8.3-fpm.sock
    file_server
}
```

### 4. Key Patterns

**CSS Variable Theming:**

Define all colors in `:root` CSS variables for easy theme switching:

```css
:root {
  --bg-primary: #ffffff;    /* change this for dark/light theme */
  --text-primary: #1d1d1f;
  --accent: #e63946;
  --bg-card: #ffffff;
  --border-subtle: #e8e8ed;
}
```

Changing the entire site color scheme = changing ~10 CSS variables.

**Product Card Pattern:**

```html
<a href="/" class="product-card">
  <div class="card-img-wrap">
    <img src="..." alt="..." loading="lazy" onerror="...">
    <div class="card-badges">
      <span class="badge-discount">-50%</span>
    </div>
  </div>
  <div class="card-body">
    <span class="card-brand">Brand</span>
    <span class="card-title">Product Name</span>
    <div class="card-pricing">
      <span class="price-sale">₩50,000</span>
      <span class="price-original">₩100,000</span>
    </div>
  </div>
</a>
```

**Remove external links** — If the data came from another site, strip the `href` or point to `/` so users don't leave your site.

### 5. File Permissions

```bash
chown -R www-data:www-data /var/www/store/
chmod -R 644 /var/www/store/
find /var/www/store/ -type d -exec chmod 755 {} \;
```

PHP-FPM runs as `www-data`. The SQLite DB file AND the directory containing it must be writable by `www-data`.

## Pitfalls

- **PHP-FPM socket path varies by PHP version**: `php8.3-fpm.sock` vs `php8.2-fpm.sock`. Check with `ls /var/run/php/*.sock`.
- **SQLite WAL mode**: For better concurrent read performance, set WAL mode: `$db->exec('PRAGMA journal_mode=WAL;');`
- **Caching**: Without a caching layer, each page load hits SQLite. For <10K items and simple queries, this is fine (>100ms). Add Redis or APCu for higher traffic.
- **No admin panel**: All product management is manual SQL or a separate admin tool. Consider adding a simple password-protected admin endpoint.
- **Mobile Tap Highlight**: Add `-webkit-tap-highlight-color: transparent` to product cards for better mobile UX.
- **Image Loading**: Use `loading="lazy"` attribute AND a CSS shimmer animation to prevent layout shift while images load.
