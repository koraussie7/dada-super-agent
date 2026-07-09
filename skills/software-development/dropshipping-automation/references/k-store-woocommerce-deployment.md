# K-Store WooCommerce Deployment Reference

## Docker Compose (Constrained VPS with /data)

```yaml
# /data/docker/wp-kstore/docker-compose.yml
services:
  wordpress:
    image: wordpress:6.7-php8.3-apache
    container_name: kstore-wp
    restart: unless-stopped
    ports:
      - "127.0.0.1:8084:80"
    environment:
      WORDPRESS_DB_HOST: db:3306
      WORDPRESS_DB_USER: kstore
      WORDPRESS_DB_PASSWORD: kstore2024!!
      WORDPRESS_DB_NAME: kstore
      WORDPRESS_CONFIG_EXTRA: |
        define('WP_MEMORY_LIMIT', '256M');
        define('WP_MAX_MEMORY_LIMIT', '512M');
    volumes:
      - /data/www/k-store:/var/www/html
      - /data/docker/wp-kstore/php.ini:/usr/local/etc/php/conf.d/99-kstore.ini
    depends_on:
      db:
        condition: service_healthy

  db:
    image: mariadb:11.4
    container_name: kstore-db
    restart: unless-stopped
    environment:
      MARIADB_ROOT_PASSWORD: kstore_root_2024!!
      MARIADB_DATABASE: kstore
      MARIADB_USER: kstore
      MARIADB_PASSWORD: kstore2024!!
    volumes:
      - /data/db/k-store:/var/lib/mysql
    healthcheck:
      test: ["CMD", "mariadb-admin", "ping", "-h", "localhost"]

  phpmyadmin:
    image: phpmyadmin:latest
    container_name: kstore-pma
    restart: unless-stopped
    ports:
      - "127.0.0.1:8085:80"
    environment:
      PMA_HOST: db
      PMA_USER: root
      PMA_PASSWORD: kstore_root_2024!!
```

## Caddy Reverse Proxy Config

```caddy
k-store.privseai.com {
    tls /etc/letsencrypt/live/privseai.com/fullchain.pem /etc/letsencrypt/live/privseai.com/privkey.pem
    reverse_proxy 127.0.0.1:8084
}
```

## WP-CLI Installation Commands

```bash
# Install WP-CLI inside container
docker exec -w /var/www/html kstore-wp wp core install \
  --url="https://k-store.privseai.com" \
  --title="K-Beaute | Korean Beauty Store" \
  --admin_user="admin" \
  --admin_password="<secure-pw>" \
  --admin_email="admin@domain.com" \
  --allow-root

# Update WP (minimum 6.9 for WooCommerce 10.x)
docker exec -w /var/www/html kstore-wp wp core update --allow-root
docker exec -w /var/www/html kstore-wp wp core update-db --allow-root

# Install WooCommerce + plugins
docker exec -w /var/www/html kstore-wp wp plugin install woocommerce --activate --allow-root
docker exec -w /var/www/html kstore-wp wp plugin install woocommerce-gateway-stripe --activate --allow-root
docker exec -w /var/www/html kstore-wp wp plugin install wordpress-seo --activate --allow-root
docker exec -w /var/www/html kstore-wp wp plugin install litespeed-cache --activate --allow-root
```

## Apple-Style Free Theme: Kadence

**Storefront** → 기본 WP 테마로 무난하지만 Apple 스타일 부족.
**Astra 4.13.4** → WP 7.0에서 `Class "Astra_Enqueue_Scripts" not found` 오류 발생. 최적화된 minified CSS가 WP 7.0과 호환 안 됨.
**Kadence 1.5.0** → ✅ 완벽 호환. Apple 스타일에 가장 가까운 무료 테마.

```bash
docker exec -w /var/www/html kstore-wp wp theme install kadence --activate --allow-root
```

## Apple CSS Enqueue Pattern

```php
// Add to theme's functions.php
add_action("wp_enqueue_scripts", function() {
    wp_enqueue_style("kstore-apple", content_url("/uploads/kstore/kstore-apple.css"), [], "1.0");
}, 999);
```

⚠️ **Pitfall:** `echo -e '...\n' >> functions.php` from shell heredocs leaks `-e` into PHP. Fix with `sed -i '/^-e$/d' functions.php`.

## WooCommerce Basic Setup

```bash
# US base + USD
docker exec -w /var/www/html kstore-wp wp option update woocommerce_default_country "US" --allow-root
docker exec -w /var/www/html kstore-wp wp option update woocommerce_currency "USD" --allow-root

# Shipping zones (storefront or kadence)
docker exec kstore-db mariadb -uroot -p<db-pw> <db> -e "
INSERT IGNORE INTO wp_woocommerce_shipping_zones (zone_name, zone_order) VALUES ('United States', 0);
INSERT IGNORE INTO wp_woocommerce_shipping_zones (zone_name, zone_order) VALUES ('International', 1);
"
```

## Port Allocation Reference

| Port | Service |
|------|---------|
| 8080 | loops (mapped from 225) |
| 8082 | IPFS |
| 8084 | k-store WordPress |
| 8085 | k-store phpMyAdmin |
| 3000 | Mastodon web |
| 4000 | Mastodon streaming |
| 8008 | Synapse |
| 8070 | feedpushr |
| 8191 | flaresolverr |
| 9000 | rustfs |
| 8091 | beszel |

## HTTP → HTTPS Redirect

Access via `http://127.0.0.1:8084` should give 302 redirect to `https://k-store.privseai.com`. Caddy handles TLS termination.

## Credentials (default)

| Service | URL | Username | Password |
|---------|-----|----------|----------|
| WordPress Admin | https://k-store.privseai.com/wp-admin | admin | kstoreAdmin2024!! |
| phpMyAdmin | http://225.55.243.225:8085 | root | kstore_root_2024!! |
| MariaDB | localhost:3306 | kstore | kstore2024!! |
