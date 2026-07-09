# Kadence Apple-Style CSS for K-Store

Full Apple.com inspired CSS for Kadence WooCommerce stores.

## Usage

Add via **Appearance → Customize → Additional CSS** in WordPress admin, via `wp_update_custom_css_post()` in CLI, or enqueue via `functions.php`:

### Headless (CLI) — Recommended 🏆
```bash
docker exec kstore-wp wp --allow-root eval '
$css = file_get_contents("/path/to/kadence-apple.css");
wp_update_custom_css_post($css);
echo "✅ Apple CSS applied\n";
'
```

### Theme enqueue (functions.php):
```php
add_action('wp_enqueue_scripts', function() {
    $css = file_get_contents(__DIR__ . '/assets/kstore-apple.css');
    wp_add_inline_style('kadence-global', $css);
});
```

## Full CSS

```css
/* Apple Minimal Style for Kadence WooCommerce */
:root {
  --apple-blue: #0071e3;
  --apple-gray: #f5f5f7;
  --apple-text: #1d1d1f;
  --apple-text-secondary: #86868b;
  --apple-border: #d2d2d7;
}

body {
  font-family: -apple-system, "SF Pro Display", "SF Pro Text", "Helvetica Neue", sans-serif;
  color: var(--apple-text);
  background: #fff;
}

/* Header */
.site-header {
  background: rgba(255,255,255,0.97) !important;
  backdrop-filter: saturate(180%) blur(20px);
  -webkit-backdrop-filter: saturate(180%) blur(20px);
  border-bottom: 1px solid rgba(0,0,0,0.08);
}

/* Navigation */
.main-navigation a {
  font-size: 14px !important;
  font-weight: 400 !important;
  color: var(--apple-text) !important;
  letter-spacing: -0.01em;
}
.main-navigation a:hover {
  color: var(--apple-blue) !important;
}

/* Buttons — Apple pill style */
.wp-element-button, .button, .wc-block-components-button,
button[type="submit"], .added_to_cart {
  background: var(--apple-blue) !important;
  color: #fff !important;
  border-radius: 980px !important;
  font-size: 14px !important;
  font-weight: 500 !important;
  padding: 10px 22px !important;
  border: none !important;
  transition: all 0.2s ease !important;
  text-decoration: none !important;
}
.wp-element-button:hover, .button:hover {
  background: #0077ed !important;
  transform: scale(1.02);
}

/* Product Grid Cards */
.woocommerce ul.products li.product {
  background: #fff;
  border-radius: 18px;
  overflow: hidden;
  transition: all 0.3s ease;
  border: 1px solid var(--apple-border);
  padding: 16px;
}
.woocommerce ul.products li.product:hover {
  box-shadow: 0 8px 30px rgba(0,0,0,0.08);
  transform: translateY(-2px);
}
.woocommerce ul.products li.product .woocommerce-loop-product__title {
  font-size: 16px;
  font-weight: 500;
  color: var(--apple-text);
  padding: 8px 0 4px;
}
.woocommerce ul.products li.product .price {
  font-size: 18px;
  font-weight: 600;
  color: var(--apple-text);
}
.woocommerce ul.products li.product a img {
  border-radius: 12px;
  margin-bottom: 12px;
}

/* Product Page */
.product_title {
  font-size: 40px !important;
  font-weight: 600 !important;
  letter-spacing: -0.002em;
  line-height: 1.1;
}
.woocommerce-product-details__short-description {
  font-size: 17px;
  color: var(--apple-text-secondary);
  line-height: 1.5;
}

/* Cart */
.woocommerce-cart-form { border-radius: 18px; overflow: hidden; }
.cart_totals {
  background: var(--apple-gray);
  border-radius: 18px;
  padding: 24px;
}

/* Checkout */
#customer_details .col-1, #customer_details .col-2 {
  background: #fff;
  border-radius: 18px;
  padding: 24px;
  border: 1px solid var(--apple-border);
}
.form-row input, .form-row textarea, .form-row select {
  border: 1px solid var(--apple-border) !important;
  border-radius: 10px !important;
  padding: 12px 16px !important;
  font-size: 16px !important;
  transition: border-color 0.2s ease !important;
}
.form-row input:focus, .form-row textarea:focus {
  border-color: var(--apple-blue) !important;
  box-shadow: 0 0 0 3px rgba(0,113,227,0.2) !important;
  outline: none !important;
}

/* Footer */
.site-footer {
  background: var(--apple-gray) !important;
  border-top: 1px solid var(--apple-border);
  padding: 24px 0;
  font-size: 13px;
  color: var(--apple-text-secondary);
}

/* Sale Badge */
.woocommerce span.onsale {
  background: #ff3b30;
  border-radius: 16px;
  font-size: 12px;
  font-weight: 500;
  padding: 3px 8px;
  min-height: auto;
  line-height: 1.4;
}

/* Star Rating */
.star-rating span { color: #ff9f0a; }

/* Mobile */
@media screen and (max-width: 768px) {
  .product_title { font-size: 28px !important; }
  .woocommerce ul.products li.product { padding: 12px; }
}
```
