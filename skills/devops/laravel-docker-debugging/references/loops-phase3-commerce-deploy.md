# Loops AI Commerce — Phase 3 Deployment Reference

## Files Created/Modified (Phase 3: Stripe + Vendor + AI Recommendations)

### Task 3.1 — Stripe Payment

| File | Purpose |
|------|---------|
| `app/Services/PaymentService.php` | Stripe API client — PaymentIntent CRUD, webhook dispatch, refunds |
| `app/Http/Controllers/Api/PaymentController.php` | 5 endpoints: create-session, webhook, success, cancel, refund |
| `routes/api.php` | Added `use` + 5 routes under `commerce/payment/` |
| `config/services.php` | Added `stripe` config block |
| `.env` | Added `STRIPE_KEY`, `STRIPE_SECRET`, `STRIPE_WEBHOOK_SECRET` |

**PaymentService API:**
- `createPaymentIntent(Order)` → `{id, client_secret}` or null
- `confirmPayment(Order, paymentMethodId)` → bool
- `handleWebhook(payload, sigHeader)` → `{type, handled, message?}`
- `processRefund(Order, ?amount)` → bool
- `cancelPaymentIntent(Order)` → bool
- `retrievePaymentIntent(id)` → PaymentIntent|null

**Webhook handlers (protected):**
- `handlePaymentIntentSucceeded` → sets order `paid`
- `handlePaymentIntentFailed` → sets order `cancelled` + error note
- `handleChargeRefunded` → sets order `refunded`
- `handleDisputeCreated` → logs warning only

### Task 3.2 — Vendor System

| File | Purpose |
|------|---------|
| `database/migrations/2026_06_11_000004_create_vendors_table.php` | profile_id FK, business_name/email/phone/description, status (pending/active/suspended/rejected), commission_rate, total_sales, balance, payout_method/details, verified_at |
| `app/Models/Vendor.php` | HasFactory + HasSnowflakePrimary, BelongsTo Profile, HasMany Product |
| `app/Http/Controllers/Api/VendorController.php` | 8 endpoints |
| `resources/js/components/Commerce/VendorRegistrationForm.vue` | Registration form UI |
| `resources/js/components/Commerce/VendorDashboard.vue` | Stats + tabs + edit profile |

**VendorController methods:**
| Method | Route | Description |
|--------|-------|-------------|
| `register` | POST /commerce/vendor/register | Create vendor application (pending) |
| `show` | GET /commerce/vendor | Current user's vendor profile |
| `update` | PUT /commerce/vendor | Update business info/payout |
| `dashboard` | GET /commerce/vendor/dashboard | total_products, orders, sales, balance |
| `products` | GET /commerce/vendor/products | Vendor's products (paginated) |
| `orders` | GET /commerce/vendor/orders | Orders for vendor's products |
| `adminIndex` | GET /commerce/vendor/admin | All vendors (admin only) |
| `adminVerify` | POST /commerce/vendor/admin/{id}/verify | Approve/reject (admin only) |

### Task 3.3 — AI Recommendation Engine

Added to `/root/loops-ai/main.py`:

| Endpoint | Method | Input | Output |
|----------|--------|-------|--------|
| `/ai/health` | GET | — | AI service status |
| `/ai/recommend-for-user` | POST | `{profile_id, limit}` | Simulated product recommendations |
| `/ai/similar-products` | POST | `{product_name, category}` | Similar product suggestions |

Currently returns simulated data (no ML model wired). Structure matches existing detector-based endpoints.

### UI Changes to Header.vue

Added to `resources/js/components/Layout/Header.vue`:
- Cart button (`bx bx-cart` icon) after upload button, visible when authenticated
- Badge showing cart count (capped at 99+), styled with `#F02C56`
- Opens `CartDrawer` component
- `fetchCartCount()` on mount + after checkout-success

## Key Deployment Commands (No Volume Mount Workflow)

Since `docker-compose.yml` only mounts `./storage` and `./bootstrap/cache`, new PHP/Vue files must be copied into the container:

```bash
# Copy all changed files
docker cp /root/loops-fork/app/Services/PaymentService.php loops-app:/var/www/html/app/Services/
docker cp /root/loops-fork/app/Http/Controllers/Api/PaymentController.php loops-app:/var/www/html/app/Http/Controllers/Api/
docker cp /root/loops-fork/app/Http/Controllers/Api/VendorController.php loops-app:/var/www/html/app/Http/Controllers/Api/
docker cp /root/loops-fork/app/Models/Vendor.php loops-app:/var/www/html/app/Models/
docker cp /root/loops-fork/routes/api.php loops-app:/var/www/html/routes/api.php
docker cp /root/loops-fork/config/services.php loops-app:/var/www/html/config/services.php
docker cp /root/loops-fork/.env loops-app:/var/www/html/.env
docker cp /root/loops-fork/database/migrations/*.php loops-app:/var/www/html/database/migrations/

# Fix permissions
docker exec -u root loops-app chown -R www-data:www-data \
  /var/www/html/app/ \
  /var/www/html/routes/ \
  /var/www/html/config/ \
  /var/www/html/database/migrations/ \
  /var/www/html/.env

# Migrate + cache
docker exec loops-app php artisan migrate --force
docker exec loops-app php artisan route:cache
docker exec loops-app php artisan config:cache

# Build frontend (if Vue files changed)
docker exec -u root loops-app chmod -R 777 /var/www/html/node_modules
docker exec loops-app npm run build

# Restart
docker restart loops-app
```

## Verifying Deployment

```bash
# Check routes are registered
docker exec loops-app php artisan route:list | grep commerce/

# Check container health
docker ps --filter name=loops --format "{{.Names}} {{.Status}}"

# Test product API
curl -s https://loops.privseai.com/api/v1/commerce/products | python3 -m json.tool

# Test AI health
curl -s http://172.22.0.1:8500/ai/health
```
