# K-Store PHP Setup (kstore.privseai.com)

## Caddy Config
```caddy
kstore.privseai.com {
	tls /etc/letsencrypt/live/privseai.com/fullchain.pem /etc/letsencrypt/live/privseai.com/privkey.pem
	root * /var/www/dropship
	php_fastcgi unix//run/php/php8.3-fpm.sock
	file_server
	encode gzip
	header {
		X-Content-Type-Options "nosniff"
		X-Frame-Options "SAMEORIGIN"
		Referrer-Policy "strict-origin-when-cross-origin"
	}
}
```

## Product Detail Pages
- Main store: `/var/www/dropship/index.php` — 28 K-products grid with category filters
- Product detail: `/var/www/dropship/product.php` — individual product pages with:
  - Buy Now button (CJ Dropshipping link)
  - Recipe section linking product to recipe short
  - Social share buttons (Instagram/TikTok/YouTube)
  - Shipping info

## PHP File Permissions
Files created by root default to 600. PHP-FPM runs as www-data and cannot read them. Always chmod to 644:
```bash
chmod 644 /var/www/dropship/*.php
```

## Product-to-Short Linking Pattern
Each product page links to its matching recipe short and vice versa. The product ID in the URL (e.g., `?id=buldak`) maps to the recipe name for cross-linking.

## Social Share Integration
Product pages include share buttons that link to:
- Instagram (via direct URL or Infolink)
- TikTok (via direct URL)
- YouTube (@kpopinmyanmar channel)

## YouTube Channel (@k-anim-d6l)
A second YouTube channel for Korean animation/recipe shorts content. Create upload scripts that accept channel parameter to target this channel instead of @kpopinmyanmar.
