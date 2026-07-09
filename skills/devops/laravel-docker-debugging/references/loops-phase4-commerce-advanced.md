# Loops AI Commerce — Phase 4 Deployment Reference

## Files Created/Modified (Phase 4: Live Commerce + Analytics + Affiliates + Auto-Store)

### Task 4.1 — Live Commerce (Live Streaming)

| File | Purpose |
|------|---------|
| `database/migrations/2026_06_12_000001_create_live_streams_table.php` | profile_id FK, title, description, status (pending/live/ended/cancelled), stream_key (unique), viewer_count, max_viewers, thumbnail_url, scheduled_at/started_at/ended_at, product_ids (JSON), chat_enabled, recording_url |
| `app/Models/LiveStream.php` | HasFactory + HasSnowflakePrimary, BelongsTo Profile, casts: product_ids => array, viewer_count => int |
| `app/Http/Controllers/Api/LiveCommerceController.php` | 10 endpoints for stream lifecycle |
| `resources/js/components/Commerce/LiveStreamPlayer.vue` | Full live commerce player: video area + status badges + product carousel + live chat + product quick-view modal |

**LiveCommerceController methods:**
- `createStream` — POST — Create new stream, generate stream_key
- `startStream` — POST — Set status=live, started_at=now
- `endStream` — POST — Set status=ended, ended_at=now
- `getStream` — GET — Single stream details (public)
- `listStreams` — GET — All streams (public, paginated)
- `getActiveStreams` — GET — Currently live streams (public)
- `addProductToStream` — POST — Link product to live stream
- `removeProductFromStream` — DELETE — Unlink product
- `updateViewerCount` — POST — Increment/update count (public)
- `recordChatMessage` — POST — Store chat message

Auth required for all except: listStreams, getActiveStreams, getStream, updateViewerCount.

### Task 4.2 — AI Auto-Store

| File | Purpose |
|------|---------|
| `app/Console/Commands/AutoGenerateStore.php` | Artisan `commerce:auto-store {profile_id} {--category=} {--count=5}` — calls AI to generate products |
| `app/Http/Controllers/Api/AutoStoreController.php` | 3 endpoints for auto-generation |
| `/root/loops-ai/main.py` | Added `POST /ai/generate-products` endpoint |

**AutoStoreController methods:**
- `generate` — POST — Trigger AI product generation for vendor
- `bulkCreate` — POST — Accept array of products, create all at once
- `suggestCategories` — GET — Return available categories list

**AI Auto-Generation endpoint (POST /ai/generate-products):**
- Input: `{category: str, count: int, style: str}`
- Output: `{products: [{name, description, price, currency, category, tags, stock}], count, category, style}`
- Uses PRODUCT_TEMPLATES dictionary (7 categories x 7 products each) with +-10% price variance
- Categories: electronics, fashion, fitness, health, home, beauty, general

### Task 4.3 — Analytics Dashboard

| File | Purpose |
|------|---------|
| `app/Http/Controllers/Api/CommerceAnalyticsController.php` | 5 endpoints for commerce KPIs |
| `resources/js/components/Commerce/AnalyticsDashboard.vue` | Vue dashboard with KPI cards + revenue chart + tables |

**CommerceAnalyticsController methods (all auth:web,api):**
- `overview` — GET — total_revenue, total_orders, total_products, conversion_rate, avg_order_value, new_vendors, total_vendors
- `revenue` — GET — Last 30 days revenue grouped by date
- `products` — GET — Top 10 selling products with count + revenue
- `vendorPerformance` — GET — Per-vendor revenue/orders stats
- `aiAccuracy` — GET — AI detection stats (detected/total/manual/auto)

### Task 4.4 — Affiliate System

| File | Purpose |
|------|---------|
| `database/migrations/2026_06_12_000002_create_affiliates_table.php` | profile_id FK, referral_code (unique), product_id (nullable FK), commission_rate, commission_type, total_earned, total_clicks, total_conversions, status |
| `app/Models/Affiliate.php` | HasFactory + HasSnowflakePrimary, BelongsTo Profile + Product |
| `app/Http/Controllers/Api/AffiliateController.php` | 5 endpoints |
| `resources/js/components/Commerce/AffiliateDashboard.vue` | Vue dashboard with link creation + stats |

**AffiliateController methods:**
- `createLink` — POST (auth) — Create affiliate link for product
- `myLinks` — GET (auth) — User's affiliate links with stats
- `trackClick` — GET (public) — Increment clicks, redirect to product
- `dashboard` — GET (auth) — Total earned/clicks/conversions
- `adminIndex` — GET (admin) — All affiliates with profile data

## Git Workflow (Read-Only Access)

When the GitHub account has pull-only permission on the upstream repo:

```bash
# 1. Fork the repo
gh api repos/<org>/<repo>/forks -X POST

# 2. Add fork as remote
git remote add fork https://github.com/<your-username>/<repo>.git

# 3. Push to fork (may need --force)
git push fork main --force

# 4. Create/update PR
gh pr create --repo <org>/<repo> --head <your-username>:main --base main ...
gh pr edit <number> --title "..." --body "..."

# 5. Clean up fork remote
git remote rm fork
```

## Complete Commerce Route Map (Phase 1-4)

**Total: 53 commerce routes** under /api/v1/commerce/*

Products: 8 | Cart: 6 | Checkout: 3 | Payment: 5 | Vendor: 8
Live Commerce: 10 | Analytics: 5 | Affiliate: 5 | Auto-Store: 3

## Deploying Test Video

```bash
# 1. Generate a small test video
ffmpeg -f lavfi -i color=c=red:s=640x480:d=5 \
  -f lavfi -i anullsrc=r=44100:cl=mono \
  -shortest -c:v libx264 -preset ultrafast -crf 28 \
  -c:a aac -b:a 64k /tmp/test-video.mp4 -y

# 2. Copy to container storage
docker cp /tmp/test-video.mp4 loops-app:/var/www/html/storage/app/public/videos/

# 3. Create Video record via artisan tinker or PHP script
docker exec loops-app php create-test-video.php
```

## PHP File Deployment (No Volume Mounts)

Loops docker-compose.yml only mounts ./storage and ./bootstrap/cache. All PHP/Vue source is in the image. To deploy:

```bash
# 1. Copy files
docker cp /root/loops-fork/app/NewController.php loops-app:/var/www/html/app/NewController.php

# 2. Fix permissions (docker cp creates files as root)
docker exec -u root loops-app chown www-data:www-data /var/www/html/app/NewController.php
docker exec -u root loops-app chmod 644 /var/www/html/app/NewController.php

# 3. Run migrations (with --force for production)
docker exec loops-app php artisan migrate --force

# 4. Rebuild caches
docker exec loops-app php artisan route:cache
docker exec loops-app php artisan config:cache

# 5. Build frontend (if Vue files changed)
docker exec -u root loops-app chmod -R 777 /var/www/html/node_modules
docker exec loops-app npm run build

# 6. Restart
docker restart loops-app
```

## Known Bugs

### Nginx fastcgi_buffers 88k (Container Unhealthy)

Fix: `sed -i 's/fastcgi_buffers 88k/fastcgi_buffers 8 8k/g' /etc/nginx/site-opts.d/http.conf`

This bug recurs when the Docker image is rebuilt. Fix the Dockerfile permanently by adding the sed to the build step.

### composer.json/composer.lock Not Synced

When running composer require inside the container, the host's composer.json is not updated. Copy back:
```bash
docker cp loops-app:/var/www/html/composer.json /root/loops-fork/composer.json
docker cp loops-app:/var/www/html/composer.lock /root/loops-fork/composer.lock
```

## Verification Checklist

```bash
docker ps --filter name=loops --format "{{.Names}} {{.Status}}"
docker exec loops-app php artisan route:list | grep -c "commerce/"
curl -s http://172.22.0.1:8500/ai/health
curl -s -o /dev/null -w "%{http_code}" https://loops.privseai.com
```
