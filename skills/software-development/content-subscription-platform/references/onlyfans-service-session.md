# OnlyFans-on-PeerTube Service — Session 2026-05-26

## Overview

Built a complete NestJS-onlyfans microservice (`/opt/onlyfans-service/`) that wraps PeerTube API with Stripe subscription/payment layer. The service handles auth (JWT + Argon2), creator profiles, subscriptions (Stripe), PPV, tipping, and content access control — while delegating all video storage/transcoding/streaming to PeerTube.

## Server Configuration

### Services Running

| Service | Port | Status |
|---------|------|--------|
| PeerTube | 9004 | Running (pid proc_54ae9beba16a) |
| OnlyFans Service | 4000 | Running (pid proc_69b29c70bee4) |
| PostgreSQL | 5432 | Local |
| Redis | 6379 | Local |

### PeerTube Access

- Admin user: `root` / `admin123` (password reset via DB bcrypt hash)
- OAuth client_id: `89g7rbhhf4nwhouffoa87sff0kdq6nzw`
- OAuth client_secret: `ey7LrxpIxxc3vKqNBmWLPUvzk4eXuMfe`
- Videos uploaded: 0 (fresh instance)

### OnlyFans Service Access

- .env: `/opt/onlyfans-service/.env`
- PostgreSQL DB: `onlyfans` (already created, tables pushed)
- **Stripe**: LIVE keys configured
  - Secret Key: ✅ `sk_live_51R8N3cDVSCvIduNd...`
  - Webhook: ✅ Created via REST API at `https://onlyfans.kbizhub.com/api/v1/payments/webhook`
  - Webhook Secret: ✅ `whsec_lmXytjkIrwQE1dEUcTn4WVxPJEeOZSoL`
  - Events subscribed: `invoice.payment_succeeded`, `customer.subscription.deleted`, `payment_intent.succeeded`, `checkout.session.completed`
  - Live PaymentIntent test: ✅ `pi_3TbHxbDVSCvIduNd1F9EkEb9` ($9.99, status: requires_payment_method)
- Public API URL: `https://onlyfans.kbizhub.com` (via Caddy + Cloudflare)
- Build: `npx tsc --experimentalDecorators --emitDecoratorMetadata --module commonjs --target ES2021 --outDir dist --esModuleInterop --skipLibCheck --resolveJsonModule`

## Caddy Reverse Proxy

Config at `/etc/caddy/Caddyfile.onlyfans`:

```caddy
http://onlyfans.kbizhub.com {
    encode zstd gzip
    request_body { max_size 5G }
    reverse_proxy 127.0.0.1:4000 {
        transport http { read_timeout 300s; write_timeout 300s }
    }
    header {
        Access-Control-Allow-Origin "*"
        Access-Control-Allow-Methods "GET, POST, PUT, DELETE, PATCH, OPTIONS"
        Access-Control-Allow-Headers "Content-Type, Authorization, Stripe-Signature"
    }
}
```

Imported in main Caddyfile with `import Caddyfile.onlyfans`.
**Key insight**: `http://` prefix required when Cloudflare handles SSL — otherwise Caddy auto-HTTPS creates infinite 308 redirect loop.

## Database Schema

Prisma schema at `/opt/onlyfans-service/prisma/schema.prisma`:

- **User** (id, peertubeId, email, name, role: FAN/CREATOR/ADMIN, stripeCustomerId)
- **Creator** (userId[unique], subscriptionPrice, bio, avatar, coverImage, stripeAccountId, payoutEnabled, totalEarned)
- **Subscription** (fanId, creatorId, stripeSubId[unique], status, currentPeriodEnd) + unique constraint on [fanId, creatorId]
- **Post** (creatorId, peertubeVideoId?, type, title, content, mediaUrl, isPpv, ppvPrice, isPublished, likesCount)
- **Tip** (fanId, creatorId, amount, postId?, message, stripePiId)
- **Like** (userId, postId) + unique constraint on [userId, postId]

## API Endpoints

| Endpoint | Auth | Description |
|----------|------|-------------|
| POST /api/v1/auth/signup | No | Register (creates PeerTube user + local user) |
| POST /api/v1/auth/signin | No | Login (returns JWT) |
| GET /api/v1/auth/profile | JWT | Get profile with subscriptions + creator info |
| GET /api/v1/creators | No | List all creators |
| GET /api/v1/creators/:id | No | Get creator + posts |
| POST /api/v1/creators/register | JWT | Become a creator |
| PUT /api/v1/creators/profile | JWT | Update creator profile |
| GET /api/v1/creators/dashboard/earnings | JWT | Earnings dashboard |
| POST /api/v1/payments/subscribe/:creatorId | JWT | Subscribe with Stripe (paymentMethodId) |
| POST /api/v1/payments/cancel/:subscriptionId | JWT | Cancel subscription |
| POST /api/v1/payments/tip/:creatorId | JWT | Send tip |
| POST /api/v1/payments/webhook | No | Stripe webhook handler |
| GET /api/v1/payments/my-subscriptions | JWT | My subscriptions |
| GET /api/v1/payments/check-access/:videoId | JWT | Video access check |
| GET /api/v1/posts/feed | No | Public feed |
| POST /api/v1/posts | JWT | Create post (+ PeerTube upload) |
| GET /api/v1/posts/:id | JWT | Get post with access check |
| POST /api/v1/posts/:id/like | JWT | Toggle like |
| DELETE /api/v1/posts/:id | JWT | Delete post |

## Build & Run

```bash
# Build
cd /opt/onlyfans-service
npx tsc --experimentalDecorators --emitDecoratorMetadata --module commonjs --target ES2021 --outDir dist --esModuleInterop --skipLibCheck --resolveJsonModule

# Run
node dist/main.js
```

Known TS type errors during build are non-blocking; the JS output runs correctly.

## Stripe Setup (Completed 2026-05-26)

The `.env` now has LIVE Stripe keys. Setup steps used:

### 1. Get Stripe Secret Key
- From Stripe Dashboard → Developers → API Keys
- Set as `STRIPE_SECRET_KEY` in `.env`

### 2. Create Webhook Endpoint via REST API (no CLI needed)

```bash
curl -s https://api.stripe.com/v1/webhook_endpoints \
  -u "sk_live_xxx:" \
  -d "url=https://onlyfans.kbizhub.com/api/v1/payments/webhook" \
  -d "enabled_events[]=invoice.payment_succeeded" \
  -d "enabled_events[]=customer.subscription.deleted" \
  -d "enabled_events[]=payment_intent.succeeded" \
  -d "enabled_events[]=checkout.session.completed" \
  -d "api_version=2024-11-20.acacia"
```

Response includes `"secret": "whsec_xxx"` — set as `STRIPE_WEBHOOK_SECRET` in `.env`.

### 3. Verify with Test PaymentIntent

```bash
curl -s https://api.stripe.com/v1/payment_intents \
  -u "sk_live_xxx:" \
  -d "amount=999" \
  -d "currency=usd" \
  -d "payment_method_types[]=card" \
  -d "description=OnlyFans test payment"
```

**Important**: `payment_method_types[]=card` is required for new Stripe accounts — without it, Stripe returns "No valid payment method types for this Payment Intent".

### 4. Expose Service Publicly

See Caddy config above. The `http://` prefix is critical when Cloudflare handles SSL.

## Future Work

- Integrate Flutter app (DADA) with the service API
- Upload real videos to PeerTube
- Implement creator payout system (Stripe Connect)
- Add content moderation/reporting
