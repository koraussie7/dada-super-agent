# Loops AI Commerce — Deployment Checklist

## Full Implementation (Phase 1-4 Complete, 2026-06-12)

### Phase 1: Foundation (DB/API/AI Service)

| File | Type | Description |
|------|------|-------------|
| `database/migrations/2026_06_11_000001_create_products_table.php` | Migration | Products schema |
| `database/migrations/2026_06_11_000002_create_product_video_table.php` | Migration | Product-Video pivot |
| `database/migrations/2026_06_11_000003_create_orders_table.php` | Migration | Orders schema |
| `app/Models/Product.php` | Model | Product Eloquent model |
| `app/Models/ProductVideo.php` | Model | Pivot model |
| `app/Models/Order.php` | Model | Order Eloquent model |
| `app/Http/Controllers/Api/ProductController.php` | Controller | CRUD (index, store, show, update, destroy, search, linkVideo) |
| `routes/api.php` (modified) | Route | Commerce API routes (+ use imports) |
| `/root/loops-ai/main.py` | FastAPI | AI microservice (8 endpoints) |
| `/root/loops-ai/services/product_detector.py` | Service | OpenAI Vision integration |
| `/root/loops-ai/requirements.txt` | Deps | Python dependencies |
| `/root/loops-ai/Dockerfile` | Docker | Python 3.11-slim, uvicorn port 8500 |

### Phase 2: AI Commerce Core

| File | Type | Description |
|------|------|-------------|
| `app/Jobs/Video/DetectVideoProductsJob.php` | Job | Auto product detection on video upload |
| `app/Http/Controllers/Api/CommerceVideoController.php` | Controller | Get products by video |
| `app/Http/Controllers/Api/CartController.php` | Controller | Session-based cart (6 methods) |
| `app/Http/Controllers/Api/CheckoutController.php` | Controller | Order creation from cart |
| `config/services.php` (modified) | Config | services.loops_ai.url + services.stripe |
| `resources/js/components/Commerce/ProductTag.vue` | Vue | Product tag overlay + card modal |
| `resources/js/components/Commerce/CartDrawer.vue` | Vue | Slide-in cart drawer UI |
| `resources/js/components/Feed/VideoPlayer.vue` | Vue | Integrated ProductTag + time tracking |
| `resources/js/components/Layout/Header.vue` | Vue | Cart button with badge count |

### Phase 3: Payment & Seller System

| File | Type | Description |
|------|------|-------------|
| `app/Services/PaymentService.php` | Service | Stripe PaymentIntent/webhook/refund |
| `app/Http/Controllers/Api/PaymentController.php` | Controller | checkout-session/webhook/success/cancel/refund |
| `database/migrations/2026_06_11_000004_create_vendors_table.php` | Migration | Vendor profiles |
| `app/Models/Vendor.php` | Model | Vendor with commission/balance/payout |
| `app/Http/Controllers/Api/VendorController.php` | Controller | register/dashboard/products/orders/admin |
| `resources/js/components/Commerce/VendorRegistrationForm.vue` | Vue | Vendor application form |
| `resources/js/components/Commerce/VendorDashboard.vue` | Vue | Stats + products/orders tabs |
| loops-ai `/ai/recommend-for-user` | AI | Profile-based product recommendations |
| loops-ai `/ai/similar-products` | AI | Category-based similar product suggestions |
| loops-ai `/ai/health` | AI | AI service health check |

### Phase 4: Advanced & Monetization

| File | Type | Description |
|------|------|-------------|
| `database/migrations/2026_06_12_000001_create_live_streams_table.php` | Migration | Live streaming |
| `app/Models/LiveStream.php` | Model | LiveStream with product_ids JSON |
| `app/Http/Controllers/Api/LiveCommerceController.php` | Controller | Stream lifecycle + products + chat |
| `resources/js/components/Commerce/LiveStreamPlayer.vue` | Vue | Live player + product carousel + chat |
| `app/Http/Controllers/Api/CommerceAnalyticsController.php` | Controller | KPI/revenue/products/vendor/AI stats |
| `resources/js/components/Commerce/AnalyticsDashboard.vue` | Vue | KPI cards + revenue chart + top products |
| `database/migrations/2026_06_12_000002_create_affiliates_table.php` | Migration | Affiliate links |
| `app/Models/Affiliate.php` | Model | Affiliate with clicks/conversions/earnings |
| `app/Http/Controllers/Api/AffiliateController.php` | Controller | Link creation/click tracking/dashboard/admin |
| `resources/js/components/Commerce/AffiliateDashboard.vue` | Vue | Stats + create link + links table |
| `app/Console/Commands/AutoGenerateStore.php` | Command | AI product generation artisan command |
| `app/Http/Controllers/Api/AutoStoreController.php` | Controller | Generate/bulk-create/suggest categories |
| loops-ai `/ai/generate-products` | AI | Auto-generate product ideas |
| `app/Models/Affiliate.php` | Model | Affiliate tracking |

### Total: 53 Commerce Routes + 8 AI Endpoints

### Env Variables Set
- `LOOPS_AI_URL=http://172.22.0.1:8500` (in docker-compose environment)
- `OPENAI_API_KEY=***` (in loops-ai container)
- `STRIPE_KEY/STRIPE_SECRET/STRIPE_WEBHOOK_SECRET` (in .env, placeholder values)

### Running Services
- `loops-app` — Laravel (port 225) ✅ loops.privseai.com
- `loops-ai` — FastAPI AI service (port 8500) ✅ loops-ai.privseai.com
- `loops-horizon` — Queue worker
- `loops-scheduler` — Cron scheduler
