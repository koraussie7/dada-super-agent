---
name: loops-ai-commerce
category: software-development
triggers:
  - loops ai commerce
  - loops 커머스
  - loops 상품
  - loops product
  - loops 상품탐지
  - loops product tag
  - loops detect products
  - loops cart
  - loops checkout
  - loops stripe
  - loops payment
  - loops vendor
  - loops seller
  - loops live stream
  - loops live commerce
  - loops analytics
  - loops affiliate
  - loops auto store
  - loops nginx bug
  - loops docker deploy
  - loops fastcgi buffers
description: AI 커머스 풀스택 — Loops 숏폼 플랫폼에 Product/CRUD/Cart/Checkout/Stripe/Vendor/Live/Analytics/Affiliate/Auto-Store 기능 추가 + Docker/Caddy 배포
---

# Loops → AI Commerce

Loops (Laravel 12, PHP 8.4, MySQL 9, Vue 3)에 AI 기반 커머스 기능을 추가하는 전체 워크플로우.

## Architecture
```
Loops (Laravel) ← REST → AI Microservice (Python/FastAPI/OpenAI Vision)
     ↓                         ↓
  MySQL (products/orders)    Port 8500 (Docker)
  Caddy (loops-ai.privseai.com)

Video Upload Pipeline:
  VideoController.store()
    → VideoThumbnailJob → VideoOptimizeJob → VideoProcessingCompleteJob → DetectVideoProductsJob
                                                                              ↓
                                                                   AI /detect-products API
                                                                              ↓
                                                              Product (auto-create) + ProductVideo (link)
```

## Phase 1: 기반 구축

### Step 1: DB 마이그레이션 + Models

Migration files (3개):
- `database/migrations/YYYY_MM_DD_000001_create_products_table.php`
  - Columns: id, profile_id, name, description, price, currency, images(json), category, tags(json), stock, status, external_url, timestamps
- `database/migrations/YYYY_MM_DD_000002_create_product_video_table.php`
  - Columns: product_id(FK), video_id(FK), comment_id, bounding_box_x/y/w/h, timestamp_start/end, detection_method, confidence
  - Pivot table with unique constraint on (product_id, video_id, timestamp_start)
- `database/migrations/YYYY_MM_DD_000003_create_orders_table.php`
  - Columns: buyer_profile_id, seller_profile_id, product_id, video_id, quantity, unit_price, total, currency, status, payment_method, payment_id, shipping_address(json), notes

Models (3개):
- `app/Models/Product.php` — HasFactory, belongsToMany videos with pivot fields
- `app/Models/ProductVideo.php` — Uses `$table = 'product_video'`, belongsTo product + video
- `app/Models/Order.php` — belongsTo product, buyer(Profile), seller(Profile)

### Step 2: Product CRUD API

- `app/Http/Controllers/Api/ProductController.php`
  - Methods: index, store, show, update, destroy, search, linkVideo
  - Authorization: owner check via `$request->user()->is_admin` (boolean, not isAdmin())
  - Auth middleware on mutating endpoints: `->middleware('auth:web,api')`
  - Public endpoints: index, show, search (no auth required)
- Routes in `routes/api.php`:
  - Import: `use App\Http\Controllers\Api\ProductController;`
  - Routes: `api/v1/commerce/products/*` (7 endpoints)

### Step 3: AI 비전 마이크로서비스

Directory: `/root/loops-ai/`
- `main.py` — FastAPI app with 5 endpoints:
  - `GET /health` — health check
  - `POST /ai/detect-products` — upload image → detect products (OpenAI Vision / local fallback)
  - `POST /ai/generate-tags` — description → hashtags + category
  - `POST /ai/search-similar` — image + candidate products → similarity scores
  - `POST /ai/recommend` — placeholder for Phase 2
- `services/product_detector.py` — OpenAI Vision API integration (gpt-4o-mini), JSON response format, bounding box, confidence, auto-resize

### Step 4: Docker + Caddy 배포

- `Dockerfile` — python:3.11-slim, uvicorn on port 8500
- Docker build: `cd /root/loops-ai && docker build -t loops-ai-commerce:latest .`
- Docker run: `docker run -d --name loops-ai --restart unless-stopped -p 8500:8500 -e OPENAI_API_KEY=*** loops-ai-commerce:latest`
- docker-compose: Add to `/root/dada-universe/docker-compose.yml` under `loops-ai:` service
- Caddy: `loops-ai.privseai.com` → `reverse_proxy localhost:8500`

## Phase 2: AI 커머스 코어

### Step 5: 비디오 업로드 시 자동 상품 탐지 파이프라인

**`app/Jobs/Video/DetectVideoProductsJob.php`** — Laravel queue job:
- Dispatched as the last step of the video upload chain:
  ```
  VideoThumbnailJob → VideoOptimizeJob → VideoProcessingCompleteJob → DetectVideoProductsJob
  ```
- Chain setup in `VideoController::store()`:
  ```php
  VideoThumbnailJob::withChain([
      new VideoOptimizeJob($model),
      new VideoProcessingCompleteJob($model),
      new DetectVideoProductsJob($model),  // ← add this at the end
  ])->dispatch($model);
  ```
- Also add to VideoCustomThumbnailJob chain (same pattern)
- Imports needed: `use App\Jobs\Video\DetectVideoProductsJob;`

**Job Flow:**
1. Receive video model (fresh from DB)
2. Check thumbnail exists (`$video->has_thumb && $video->thumbnail_path`)
3. Download thumbnail from S3 to temp file
4. POST to AI service: `{aiUrl}/ai/detect-products` with thumbnail as `file` attachment
5. Parse response JSON `{products: [{name, category, confidence, bounding_box}]}`
6. For each product: `Product::firstOrCreate()` by name + profile_id
7. Link: `ProductVideo::create()` with detection_method='ai_auto'
8. Log results

**Config: `config/services.php`:**
```php
'loops_ai' => [
    'url' => env('LOOPS_AI_URL', 'http://loops-ai:8500'),
],
```

**Env:** `LOOPS_AI_URL=http://172.22.0.1:8500` (set in docker-compose `environment:` section)

### Step 6: 비디오 상품 API

**`app/Http/Controllers/Api/CommerceVideoController.php`:**
- Method: `getVideoProducts(Request, string $videoId)` — returns products linked to a video
- Query: `ProductVideo::where('video_id', $videoId)->with('product')->whereHas('product', fn => active)->orderBy('timestamp_start')`
- Response shape: `{video_id, products: [{id, product_id, product_name, price, currency, images, bounding_box, timestamps, detection_method, confidence}], count}`

**Route:** `GET /api/v1/commerce/products/by-video/{videoId}`

**Import:** `use App\Http\Controllers\Api\CommerceVideoController;`

### Step 8: 장바구니 & 체크아웃 시스템

**`app/Http/Controllers/Api/CartController.php`** — 세션 기반 장바구니:
- All endpoints require `auth:web,api`
- Cart stored in `session()->get("commerce_cart.{$profileId}", [])`
- `index()` — enrich items with live Product data; skip inactive/deleted products
- `add()` — validate product_id + quantity (1-99); increment qty if already in cart
- `update()` — set quantity; splice out if 0 or negative
- `remove()` — splice by cart_id
- `clear()` — forget the session key
- Response: `{items: [{cart_id, product_id, product_name, price, image, quantity, subtotal}], total, count, currency}`

**`app/Http/Controllers/Api/CheckoutController.php`**:
- `checkout()` — iterate cart, `Order::create()` each (transactional), clear cart
- `orders()` — paginated order list for buyer_profile_id
- `show()` — single order with ownership check

**Routes (9 new):**
```php
Route::get('/v1/commerce/cart', ...);           // view
Route::get('/v1/commerce/cart/count', ...);      // badge count
Route::post('/v1/commerce/cart/add', ...);       // add item
Route::put('/v1/commerce/cart/{cartId}', ...);   // update qty
Route::delete('/v1/commerce/cart/{cartId}', ...);// remove item
Route::post('/v1/commerce/cart/clear', ...);     // clear all
Route::post('/v1/commerce/checkout', ...);       // create orders
Route::get('/v1/commerce/orders', ...);          // list orders
Route::get('/v1/commerce/orders/{id}', ...);     // view order
```
All cart/checkout routes use `->middleware('auth:web,api')`.

**`resources/js/components/Commerce/CartDrawer.vue`**:
- Teleported slide-in drawer (right, 400px, z-50)
- Product list: image, name, price, +/- qty controls, delete button
- Subtotal line + checkout button (disabled during checkout)
- Empty state: icon + "Your cart is empty" message
- Loading spinner during fetch
- `watch(show)` triggers `fetchCart()` each time drawer opens
- All API calls wrapped in try/catch; 401 silently ignored (not authenticated)

### Step 7: Vue 상품 태그 UI

**`resources/js/components/Commerce/ProductTag.vue`:**
- Float tag overlay: Shows product name + price tag at bounding box position (or bottom-right default)
- Visible only when video currentTime is within product's timestamp_start~timestamp_end range
- Click tag → Product Card modal (Teleported to body)
- Product Card: image (or placeholder icon), name, description, category, price, "Buy Now" button (external URL), confidence badge
- Compact interaction flow: no circular dep, pure props + emits

**Integration in `VideoPlayer.vue`:**
- Import: `import ProductTag from '@/components/Commerce/ProductTag.vue'`
- Import: `import axios from 'axios'`
- State: `currentTime`, `videoDuration`, `videoProducts`, `productsLoaded`
- Player event: `player.on('timeupdate', () => { currentTime.value = player.getCurrentTime(); videoDuration.value = player.getDuration() })`
- Product fetch: `axios.get('/api/v1/commerce/products/by-video/${props.videoId}')` on mount
- Template: `<ProductTag :products="videoProducts" :current-time="currentTime" :video-duration="videoDuration" />` inside the video container div

## Env & Config Setup

### Loops container ENV (direct, not .env file — env_file doesn't reliably pick up new vars)
```yaml
# In docker-compose.yml environment section:
environment:
  LOOPS_AI_URL: "http://172.22.0.1:8500"
```

The gateway IP `172.22.0.1` is the Docker bridge gateway of the `loops-fork_loops-network`. Verify connectivity:
```bash
docker exec loops-app curl -s http://172.22.0.1:8500/health
```

### docker-compose env_file vs environment directive
- `env_file` in docker-compose reads vars at container creation time
- If the container doesn't pick up new env vars from an updated .env, the env_file might not be reloading. **Fix:** Add directly to `environment:` in docker-compose.yml, then `docker rm -f loops-app && docker compose up -d loops`
- After container recreate, copy updated code files again (the new container starts from the base image)

### Stripe Config
```yaml
# In docker-compose.yml environment section (loops-app):
environment:
  STRIPE_KEY: "${STRIPE_KEY}"
  STRIPE_SECRET: "${STRIPE_SECRET}"
  STRIPE_WEBHOOK_SECRET: "${STRIPE_WEBHOOK_SECRET}"
```
Or set directly in `.env` file and `docker exec -u 0 loops-app sed -i` to inject.

**Important:** Stripe uses `test` mode by default. Keys must be set before any payment operations. The webhook secret must match the signing secret from Stripe Dashboard → Webhooks → Endpoint.

### Caddy — Stripe Webhook Route
Stripe webhook needs special handling because it's a POST with raw JSON body:
```caddy
loops.privseai.com {
    route /api/v1/commerce/payment/webhook {
        reverse_proxy localhost:225
    }
    route /* {
        reverse_proxy localhost:225
    }
}
```
Caddy automatically captures the raw body for the stripe webhook endpoint — no special middleware needed.

## Docker Compose Identity
**CRITICAL:** Multiple docker-compose.yml files may exist — verify which one is actually managing the container:
```bash
docker inspect <container> --format '{{index .Config.Labels "com.docker.compose.project"}}'
docker inspect <container> --format '{{index .Config.Labels "com.docker.compose.config-files"}}'
```

## Container Code Deployment

When deploying file changes without a full Docker rebuild (Loops app source code is NOT volume-mounted — only `./storage` and `./bootstrap/cache` are):
```bash
# 1. Copy files to container
docker cp /host/path loops-app:/container/path

# 2. Create parent dir if destination dir doesn't exist in container
# 🔴 docker cp does NOT create parent dirs inside containers!
docker exec -u 0 loops-app mkdir -p /var/www/html/path/to/new/dir

# 3. Fix permissions (files are owned by root after docker cp)
docker exec -u 0 loops-app chown www-data:www-data /container/path
docker exec -u 0 loops-app chmod 644 /container/path

# 4. Run migrations
docker exec loops-app php artisan migrate --force

# 5. Clear + re-cache
docker exec loops-app php artisan route:clear
docker exec loops-app php artisan route:cache
docker exec loops-app php artisan config:clear
docker exec loops-app php artisan config:cache

# 6. Rebuild Vue frontend (works inside container now)
docker exec loops-app npm run build

# 7. Restart container
docker restart loops-app
```

### Multi-file deployment (Phase 1-4 deployment example):
```bash
# Copy all new PHP files
docker cp /root/loops-fork/app/Services/. loops-app:/var/www/html/app/Services/
docker cp /root/loops-fork/app/Http/Controllers/Api/NewController.php loops-app:/var/www/html/app/Http/Controllers/Api/
docker cp /root/loops-fork/app/Models/NewModel.php loops-app:/var/www/html/app/Models/
docker cp /root/loops-fork/routes/api.php loops-app:/var/www/html/routes/api.php
docker cp /root/loops-fork/config/services.php loops-app:/var/www/html/config/services.php
docker cp /root/loops-fork/.env loops-app:/var/www/html/.env
docker cp /root/loops-fork/database/migrations/YYYY_MM_DD_new.php loops-app:/var/www/html/database/migrations/
docker cp /root/loops-fork/resources/js/components/Commerce/*.vue loops-app:/var/www/html/resources/js/components/Commerce/

# Fix permissions (all copied files owned by root)
docker exec -u 0 loops-app chown -R www-data:www-data \
  /var/www/html/app/Services/ \
  /var/www/html/app/Http/Controllers/Api/ \
  /var/www/html/app/Models/ \
  /var/www/html/routes/api.php \
  /var/www/html/config/services.php \
  /var/www/html/.env \
  /var/www/html/database/migrations/ \
  /var/www/html/resources/js/components/Commerce/
docker exec -u 0 loops-app find /var/www/html/app /var/www/html/database/migrations -type f -exec chmod 644 {} \;

# Deploy
docker exec loops-app php artisan migrate --force
docker exec loops-app php artisan route:cache
docker exec loops-app npm run build
docker restart loops-app
```

### Fixing stale Nginx config (fastcgi_buffers bug)
The Docker image has a bug in `/etc/nginx/site-opts.d/http.conf` where `fastcgi_buffers` is written as `88k` instead of `8 8k`:
```bash
docker exec -u 0 loops-app sed -i 's/fastcgi_buffers 88k/fastcgi_buffers 8 8k/g' /etc/nginx/site-opts.d/http.conf
docker restart loops-app
```
This must be done AFTER every container restart/recreate because the bug is in the Docker image itself.

### Vue/JS Frontend
- If NPM build fails with `EACCES: permission denied, open node_modules/.vite-temp/`:
  ```bash
  docker exec -u 0 loops-app chmod -R 777 /var/www/html/node_modules/.vite-temp
  docker exec loops-app npm run build
  ```
- NPM build inside the container now works reliably (no OOM since 2026-06-11 update).
- Build output: ~56s on server, ~650ms for embed build.

### Fixing loops-ai container code
The loops-ai container also runs from a Docker image with no volume mount for source:
```bash
docker cp /root/loops-ai/main.py loops-ai:/app/main.py
docker restart loops-ai
```

## Phase 3: 결제 & 판매자 시스템

### Step 9: Stripe 결제 연동

**Install:**
```bash
docker exec loops-app composer require stripe/stripe-php
```

**Service: `app/Services/PaymentService.php`**
- Uses `StripeClient`, v2024-09-30.acacia API version
- Methods:
  - `createPaymentIntent(Order)` — creates PaymentIntent, stores `payment_id` on order, returns `{id, client_secret}`
  - `confirmPayment(Order, string $paymentMethodId)` — confirms, sets order status to `paid`
  - `handleWebhook(string $payload, string $sigHeader)` — verifies sig, dispatches to `payment_intent.succeeded`, `payment_intent.payment_failed`, `charge.refunded`, `charge.dispute.created`
  - `processRefund(Order, ?float $amount)` — full or partial refund
  - `cancelPaymentIntent(Order)` — cancels + sets order cancelled
- Config: `config('services.stripe.key')`, `config('services.stripe.secret')`, `config('services.stripe.webhook_secret')`

**Controller: `app/Http/Controllers/Api/PaymentController.php`**
- `createCheckoutSession(Request)` — validate product_id (exists, active), create Order in DB transaction, call PaymentService::createPaymentIntent(), rollback on failure
- `handleWebhook(Request)` — no auth, reads raw body via `$request->getContent()`, signature from header `stripe-signature`
- `success(Request, int $orderId)` — show order with product relation + status
- `cancel(Request, int $orderId)` — show cancelled order
- `refund(Request, int $orderId)` — admin/seller only, validate order in paid/completed state

**Config: `config/services.php`:**
```php
'stripe' => [
    'key' => env('STRIPE_KEY'),
    'secret' => env('STRIPE_SECRET'),
    'webhook_secret' => env('STRIPE_WEBHOOK_SECRET'),
],
```

**Routes (5 new):**
```php
Route::post('/v1/commerce/payment/create-checkout-session', ...)->middleware('auth:web,api');
Route::post('/v1/commerce/payment/webhook', ...)->name('stripe.webhook'); // NO auth
Route::get('/v1/commerce/payment/success/{orderId}', ...)->middleware('auth:web,api');
Route::get('/v1/commerce/payment/cancel/{orderId}', ...)->middleware('auth:web,api');
Route::post('/v1/commerce/payment/refund/{orderId}', ...)->middleware('auth:web,api');
```

### Step 10: 판매자/벤더 시스템

**Migration: `YYYY_MM_DD_000004_create_vendors_table.php`**
- Columns: profile_id (FK profiles), business_name, business_email, phone, description, status (pending/active/suspended/rejected), commission_rate (decimal 5,2 default 10.00), total_sales (decimal 12,2 default 0), balance (decimal 12,2 default 0), payout_method, payout_details (json), verified_at, timestamps
- Indexes: profile_id, status

**Model: `app/Models/Vendor.php`**
- HasFactory, HasSnowflakePrimary
- BelongsTo: profile(), products() HasMany
- Casts: commission_rate/total_sales/balance → decimal:2, payout_details → array, verified_at → datetime

**Controller: `app/Http/Controllers/Api/VendorController.php`**
All `auth:web,api`:
- `register()` — POST, create vendor with 'pending', duplicate check → 409
- `show()` — GET, vendor profile with relation
- `update()` — PUT, edit business + payout info
- `dashboard()` — GET, stats: total_products, total_orders, total_sales, balance
- `products()` — GET, vendor's products paginated
- `orders()` — GET, orders for vendor's products via whereHas, paginated with load
- `adminIndex()` — GET, all vendors with profile (admin check: `$request->user()->is_admin`)
- `adminVerify()` — POST, approve (set `verified_at`) or reject vendor

**Routes (8 new):**
```php
Route::post('/v1/commerce/vendor/register', ...)->middleware('auth:web,api');
Route::get('/v1/commerce/vendor', ...)->middleware('auth:web,api');
Route::put('/v1/commerce/vendor', ...)->middleware('auth:web,api');
Route::get('/v1/commerce/vendor/dashboard', ...)->middleware('auth:web,api');
Route::get('/v1/commerce/vendor/products', ...)->middleware('auth:web,api');
Route::get('/v1/commerce/vendor/orders', ...)->middleware('auth:web,api');
Route::get('/v1/commerce/vendor/admin', ...)->middleware('auth:web,api');
Route::post('/v1/commerce/vendor/admin/{id}/verify', ...)->middleware('auth:web,api');
```

**Vue: `resources/js/components/Commerce/VendorRegistrationForm.vue`** — 197 lines
- Fields: business_name (required), business_email, phone, description
- Validates + POSTs to `/api/v1/commerce/vendor/register`, shows success state with "pending" badge

**Vue: `resources/js/components/Commerce/VendorDashboard.vue`** — 421 lines
- 3 states: loading → not_registered (shows VendorRegistrationForm) → dashboard
- Stats cards (2×2 grid): Products, Orders, Total Sales, Balance
- Edit profile toggle with inline form
- Tabs: Products and Orders, lazy-loaded paginated lists
- Status badges: Active (green) / Pending (yellow) / Rejected (red)

### Step 11: AI 추천 엔진

**loops-ai endpoints (appended to `/root/loops-ai/main.py`):**
- `POST /ai/recommend-for-user` — `{profile_id, limit}` → simulated recommendations with product name, category, confidence, reason
- `POST /ai/similar-products` — `{product_name, category}` → similar products with similarity scores
- `GET /ai/health` — AI-specific health check: `{status, service, version, detector_ready}`

Arrays of curated product templates per category (electronics, fashion, fitness, health, home, general) for realistic simulation.

### Step 12: 장바구니 UI 통합

**Header.vue: 장바구니 버튼 추가**
- Import `CartDrawer` from `@/components/Commerce/CartDrawer.vue`
- Cart icon (`bx bx-cart`) with badge count from `/api/v1/commerce/cart/count`
- Badge capped at `99+`, styled `#F02C56` brand red
- `fetchCartCount()` called on mount + after checkout-success
- CartDrawer placed at bottom of template

## Phase 4: 고도화 & 수익화

### Step 13: Live Commerce

**Migration: `YYYY_MM_DD_000001_create_live_streams_table.php`**
- id (snowflake), profile_id (FK profiles), title, description, status (pending/live/ended/cancelled), stream_key (unique), viewer_count (default 0), max_viewers, thumbnail_url, scheduled_at, started_at, ended_at, product_ids (json), chat_enabled (default true), recording_url, timestamps
- Indexes: profile_id, status, stream_key

**Model: `app/Models/LiveStream.php`**
- HasFactory, HasSnowflakePrimary
- BelongsTo: profile()
- Casts: viewer_count → integer, max_viewers → integer, product_ids → array, chat_enabled → boolean, scheduled_at/started_at/ended_at → datetime

**Controller: `app/Http/Controllers/Api/LiveCommerceController.php`**
Auth middleware on all except listStreams, getActiveStreams, getStream:
- `createStream()` — POST, generate unique stream_key, create
- `startStream()`/`endStream()` — POST, set started_at/ended_at + status
- `getStream()` — GET, single stream with owner relation
- `listStreams()` — GET, all streams paginated
- `getActiveStreams()` — GET, live streams only
- `addProductToStream()`/`removeProductFromStream()` — manage product_ids JSON
- `updateViewerCount()` — POST, no auth, increment viewer_count
- `recordChatMessage()` — POST, logs chat (may store in DB or log)

**Vue: `resources/js/components/Commerce/LiveStreamPlayer.vue`** — Full live commerce player:
- Status-aware video area (live badge with viewer count / scheduled countdown / ended with recording link)
- Product carousel (horizontal scrollable cards: image, price, category)
- Live chat panel with message history + input field
- Product quick-view modal with Buy Now button
- Stream key copy for streamers
- Dark theme, responsive ⅔+⅓ grid on desktop, bx-icons, axios

### Step 14: Analytics Dashboard

**Controller: `app/Http/Controllers/Api/CommerceAnalyticsController.php`**
All `auth:web,api`:
- `overview()` — total_revenue, total_orders, total_products, conversion_rate (orders/views), avg_order_value, new_vendors, total_vendors
- `revenue()` — last 30 days revenue grouped by date
- `products()` — top 10 selling products with order count + revenue
- `vendorPerformance()` — vendor revenue/orders stats
- `aiAccuracy()` — AI detection stats (auto_detected, manual, accuracy_rate)

**Vue: `resources/js/components/Commerce/AnalyticsDashboard.vue`**
- 4 KPI cards: Total Revenue, Orders, Conversion Rate, AOV
- Revenue bar chart (CSS, last 30 days)
- Top Products table (name, orders, revenue)
- AI Accuracy section with progress bars
- Vendor Performance table
- Dark mode, bx-icons, Tailwind

### Step 15: Affiliate System

**Migration: `YYYY_MM_DD_000002_create_affiliates_table.php`**
- profile_id (FK profiles), referral_code (unique), product_id (nullable FK), commission_rate (decimal 5,2 default 10.00), commission_type (string default 'percentage'), total_earned (decimal 12,2 default 0), total_clicks (int default 0), total_conversions (int default 0), status (default 'active'), timestamps
- Indexes: profile_id, referral_code, status

**Model: `app/Models/Affiliate.php`**
- HasFactory, HasSnowflakePrimary
- BelongsTo: profile(), product()

**Controller: `app/Http/Controllers/Api/AffiliateController.php`**
- `createLink()` — POST, validate product_id, generate unique referral_code, create
- `myLinks()` — GET, user's links with click/conversion/earned stats
- `trackClick(code)` — GET, NO auth, increment clicks, redirect to product external_url
- `dashboard()` — GET, summary: total_earned, total_clicks, total_conversions, links_count
- `adminIndex()` — GET, all links with eager loaded profile+product (admin check)

**Vue: `resources/js/components/Commerce/AffiliateDashboard.vue`**
- Stats cards: Earned, Clicks, Conversions, Links
- Create Affiliate Link form with product selector dropdown
- My Links table with copy referral link button
- Dark mode, bx-icons, axios

### Step 16: AI Auto-Store

**Artisan Command: `app/Console/Commands/AutoGenerateStore.php`**
- Signature: `commerce:auto-store {profile_id} {--category=} {--count=5}`
- Verifies vendor exists via Vendor::where('profile_id', ...)
- Gathers existing products for style hint
- Calls `http://loops-ai:8500/ai/generate-products` with `{category, count, style}`
- Creates Product records from AI response with auto-generated names, prices, descriptions, categories, tags, stock
- Progress bar + error handling + result reporting

**loops-ai endpoint: `POST /ai/generate-products`**
- Input: `{category: str, count: int, style: str}`
- Returns: `{products: [{name, description, price, currency, category, tags, stock}], count, category}`
- Rich PRODUCT_TEMPLATES dict with 7 categories × 7 products each
- Prices get ±10% random variance for realism

**Controller: `app/Http/Controllers/Api/AutoStoreController.php`**
- `generate()` — POST, triggers AI generation for auth user's vendor
- `bulkCreate()` — POST, accepts product array, creates all at once with validation
- `suggestCategories()` — GET, returns 11 available categories

## Full Routes Summary (53 total, Phase 1-4)

```php
// Phase 2
GET|HEAD   api/v1/commerce/products                // public
POST       api/v1/commerce/products                // auth
GET|HEAD   api/v1/commerce/products/{id}            // public
PUT        api/v1/commerce/products/{id}            // auth
DELETE     api/v1/commerce/products/{id}            // auth
GET|HEAD   api/v1/commerce/products/search          // public
POST       api/v1/commerce/products/{id}/link-video // auth
GET|HEAD   api/v1/commerce/products/by-video/{videoId} // public

GET|HEAD   api/v1/commerce/cart                     // auth
GET|HEAD   api/v1/commerce/cart/count               // auth
POST       api/v1/commerce/cart/add                 // auth
PUT        api/v1/commerce/cart/{cartId}            // auth
DELETE     api/v1/commerce/cart/{cartId}            // auth
POST       api/v1/commerce/cart/clear               // auth
POST       api/v1/commerce/checkout                 // auth
GET|HEAD   api/v1/commerce/orders                   // auth
GET|HEAD   api/v1/commerce/orders/{id}              // auth

// Phase 3
POST       api/v1/commerce/payment/create-checkout-session  // auth
POST       api/v1/commerce/payment/webhook                  // NO auth
GET|HEAD   api/v1/commerce/payment/success/{orderId}        // auth
GET|HEAD   api/v1/commerce/payment/cancel/{orderId}         // auth
POST       api/v1/commerce/payment/refund/{orderId}         // auth

POST       api/v1/commerce/vendor/register                  // auth
GET|HEAD   api/v1/commerce/vendor                           // auth
PUT        api/v1/commerce/vendor                           // auth
GET|HEAD   api/v1/commerce/vendor/dashboard                 // auth
GET|HEAD   api/v1/commerce/vendor/products                  // auth
GET|HEAD   api/v1/commerce/vendor/orders                    // auth
GET|HEAD   api/v1/commerce/vendor/admin                     // auth (admin)
POST       api/v1/commerce/vendor/admin/{id}/verify         // auth (admin)

// Phase 4
GET|HEAD   api/v1/commerce/live-streams                    // public
GET|HEAD   api/v1/commerce/live-streams/active              // public
GET|HEAD   api/v1/commerce/live-streams/{id}                // public
POST       api/v1/commerce/live-streams                     // auth
POST       api/v1/commerce/live-streams/{id}/start          // auth
POST       api/v1/commerce/live-streams/{id}/end            // auth
POST       api/v1/commerce/live-streams/{id}/products       // auth
DELETE     api/v1/commerce/live-streams/{id}/products/{pid} // auth
POST       api/v1/commerce/live-streams/{id}/viewer-count   // NO auth
POST       api/v1/commerce/live-streams/{id}/chat           // auth

GET|HEAD   api/v1/commerce/analytics/overview               // auth
GET|HEAD   api/v1/commerce/analytics/revenue                // auth
GET|HEAD   api/v1/commerce/analytics/products               // auth
GET|HEAD   api/v1/commerce/analytics/vendor-performance     // auth
GET|HEAD   api/v1/commerce/analytics/ai-accuracy            // auth

POST       api/v1/commerce/affiliate/create                 // auth
GET|HEAD   api/v1/commerce/affiliate/my-links               // auth
GET|HEAD   api/v1/commerce/affiliate/dashboard              // auth
GET|HEAD   api/v1/commerce/affiliate/admin                  // auth (admin)
GET|HEAD   api/v1/commerce/affiliate/track/{code}           // NO auth

POST       api/v1/commerce/auto-store/generate              // auth
POST       api/v1/commerce/auto-store/bulk-create           // auth
GET|HEAD   api/v1/commerce/auto-store/categories            // public
```

## TikTok 9:16 Portrait Video Optimization

All uploaded videos are forced to 9:16 portrait (720×1280) for TikTok-style vertical feed, regardless of source orientation.

### VideoOptimizeJob — ffmpeg crop + scale to 720×1280

**File:** `app/Jobs/Video/VideoOptimizeJob.php`

The key modification replaces the orientation-based scaling logic with forced 9:16 center-crop + scale:

```php
// OLD: orientation-based scaling
$scaleFilter = 'scale=720:-2';  // portrait videos only

// NEW: forced 9:16 center-crop + scale
$width = $videoStream->get('width');
$height = $videoStream->get('height');

// Center-crop to 9:16 before scaling
if ($width / $height > 9 / 16) {
    // Landscape or wider: crop width to 9:16 ratio
    $cropFilter = "crop=ih*9/16:ih";
} else {
    // Portrait or narrower: crop height to 9:16 ratio
    $cropFilter = "crop=iw:iw*16/9";
}
$scaleFilter = $cropFilter . ',scale=720:1280,format=yuv420p';

// Higher bitrate for TikTok quality
$maxBitrate = '4000k';
$bufSize = '8000k';

// Video dimensions stored to DB
$video->width = 720;
$video->height = 1280;
```

### VideoThumbnailJob — portrait thumbnails (540×960)

Same center-crop logic applied to thumbnail extraction:
```php
// Open video stream to detect dimensions
$mediaInfo = FFMpeg::fromDisk('s3')->open($video->vid);
$videoStream = $mediaInfo->getVideoStream();
$width = $videoStream->get('width');
$height = $videoStream->get('height');
// Apply 9:16 center-crop, then scale to 540×960
$scaleFilter = "scale=540:960";
if ($width && $height) {
    if ($width / $height > 9 / 16) {
        $scaleFilter = "crop=ih*9/16:ih,scale=540:960";
    } else {
        $scaleFilter = "crop=iw:iw*16/9,scale=540:960";
    }
}
```

### VideoPlayer.vue — forced 9:16 display

```javascript
// Both videoAspectClass and videoAspectStyle always return 9:16 portrait
const videoAspectClass = computed(() => {
    return 'lg:max-w-sm xl:max-w-md 2xl:max-w-lg lg:aspect-[9/16]'
})
const videoAspectStyle = computed(() => ({
    '--video-aspect-ratio': 9 / 16
}))

// Orientation detection permanently set to portrait
player.on('container:loadedmetadata', () => {
    videoOrientation.value = 'portrait'  // always 9:16 TikTok
})
```

### Container Deployment

After modifying Jobs, copy to container:
```bash
docker cp <host>/VideoOptimizeJob.php loops-app:/var/www/html/app/Jobs/Video/VideoOptimizeJob.php
docker cp <host>/VideoThumbnailJob.php loops-app:/var/www/html/app/Jobs/Video/VideoThumbnailJob.php
docker exec -u 0 loops-app chown www-data:www-data /path/to/files
docker exec loops-app npm run build  # for Vue changes
docker restart loops-app
```

## Verification

### Phase 1 verification
```bash
# Health
curl https://loops-ai.privseai.com/health

# Products API (public)
curl https://loops.privseai.com/api/v1/commerce/products

# AI detect
curl -X POST http://localhost:8500/ai/detect-products -F "file=@test.jpg"

# DB tables
docker exec loops-app php artisan tinker --execute="Schema::hasTable('products')"
```

### Phase 2 verification
```bash
# Video products API
curl https://loops.privseai.com/api/v1/commerce/products/by-video/{videoId}

# Job exists
docker exec loops-app php artisan tinker --execute="class_exists(App\Jobs\Video\DetectVideoProductsJob::class)"

# Config loaded
docker exec loops-app php artisan tinker --execute="config('services.loops_ai.url')"
docker exec loops-app php artisan tinker --execute="config('services.stripe.key')"
```

### Phase 3 verification
```bash
# Payment routes
docker exec loops-app php artisan route:list | grep payment

# Vendor routes
docker exec loops-app php artisan route:list | grep vendor

# AI recommendation
curl -s -X POST http://172.22.0.1:8500/ai/recommend-for-user -H "Content-Type: application/json" -d '{"profile_id":1,"limit":2}'

# Cart badge API
docker exec loops-app php artisan route:list | grep cart

# Total commerce routes
docker exec loops-app php artisan route:list | grep -c "commerce/"
```

### Phase 4 verification
```bash
# Live routes
docker exec loops-app php artisan route:list | grep "live-stream"

# Analytics
docker exec loops-app php artisan route:list | grep analytics

# Affiliate
docker exec loops-app php artisan route:list | grep affiliate

# Auto-store
docker exec loops-app php artisan route:list | grep auto-store

# AI auto-generate
curl -s -X POST http://172.22.0.1:8500/ai/generate-products -H "Content-Type: application/json" -d '{"category":"fashion","count":2,"style":"Casual"}'

# Total is 53 routes
docker exec loops-app php artisan route:list | grep -c "commerce/"
```

## Pitfalls

### Caddyfile Editing
- `sed -i '/^loops.*{/a\...'` for multi-line inserts corrupts the file — inserts INSIDE the opening block instead of after the closing `}`
- SAFE: full-file extraction with head/tail, then `caddy validate --config /tmp/caddy --adapter caddyfile`, then cp
- SAFER: Use separate import files: `cat > /etc/caddy/Caddyfile.xxx << 'EOF'` then `echo 'import /etc/caddy/Caddyfile.xxx' >> /etc/caddy/Caddyfile`

### Docker Container File Editing
- `docker cp` creates parent dirs on HOST, NOT in container. `mkdir -p` target dir first when copying to container
- Files copied with `docker cp` are owned by `root:root` inside container. Always `docker exec -u 0 chown www-data:www-data <files>`
- **🔴 `docker cp` does NOT create parent directories inside containers!** When copying to a path where the parent dir doesn't exist in the container (e.g., `/var/www/html/resources/js/components/Commerce/ProductTag.vue` when `Commerce/` doesn't exist yet), the copy fails with "Could not find the file". Always `docker exec -u 0 mkdir -p /container/path/to/new/dir` first.
- For overwriting files in-use: `docker cp` + `cat >` pipe inside container overwrites inode in-place, avoiding "device or resource busy"

### Env File Issues
- `env_file` in docker-compose loads vars at container creation time. After editing `.env`, recreate the container: `docker rm -f <name> && docker compose up -d`
- Adding to `environment:` section directly in docker-compose.yml is more reliable than `.env` file
- After recreation, copy all modified code files again (container starts fresh from image)
- **CRITICAL: Multiple docker-compose.yml files may exist** — This server has Loops defined in BOTH `/root/loops-fork/docker-compose.yml` (active, project=loops-fork) AND `/root/dada-universe/services/loops/docker-compose.yml` (inactive reference). Editing the wrong `.env` file has no effect. Always check which project is actually managing the container:
  ```bash
  docker inspect <container> --format '{{index .Config.Labels "com.docker.compose.project"}}'
  docker inspect <container> --format '{{index .Config.Labels "com.docker.compose.config-files"}}'
  ```

### PHP/Laravel Quirks
- `$request->user()->is_admin` is a boolean property, NOT a method `isAdmin()` — accessing as `$user->isAdmin()` returns null (falsey), not an error
- `Auth::check()` vs auth middleware — the controller uses `->middleware('auth:web,api')` which sets `$request->user()`
- Route cache: `AUTORUN_LARAVEL_ROUTE_CACHE: "true"` caches routes at startup. Always `php artisan route:clear` after modifying routes
- Config cache: After config changes, run `php artisan config:clear && php artisan config:cache`
- **`routes/api.php` has TWO edit points per controller**: (1) add `use App\Http\Controllers\Api\XxxController;` at the top with other imports, (2) add the actual `Route::xxx(...)` call in the `Route::prefix('api')->group(...)` section. Forgetting either causes a silent 404 or class-not-found error.
- Loops uses `serversideup/php:8.4-fpm-nginx` image — nginx inside adds its own headers. Caddy double-header issue may need nginx `add_header` removal in Dockerfile

### Vue Frontend
- `@` is aliased to `resources/js/` in vite.config.js
- Vite build inside container now works reliably (~56s). If EACCES errors occur:
  ```bash
  docker exec -u 0 loops-app chmod -R 777 /var/www/html/node_modules/.vite-temp
  docker exec loops-app npm run build
  ```
- After npm run build, verify `public/build/` directory has new assets

### Network: Container → Container Communication
- Loops container is on `loops-fork_loops-network` (bridge, 172.22.0.x) — verify with `docker inspect loops-app --format '{{json .NetworkSettings.Networks}}'`
- AI service runs standalone Docker on host (port 8500)
- Loops container reaches AI via Docker bridge gateway: `http://172.22.0.1:8500`
- Hostname `loops-ai` only resolves if both containers share a Docker Compose network (same project)
- Verify: `docker exec loops-app curl -s http://172.22.0.1:8500/health`
