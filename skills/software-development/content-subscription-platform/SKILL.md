---
name: content-subscription-platform
description: Build a paid content subscription platform (OnlyFans-style) around a video/streaming backend — NestJS API, Stripe subscriptions & PPV, creator dashboard, content access control, and PeerTube/self-hosted video integration.
category: software-development
trigger: |
  User asks to build a subscription/paid-content platform
  User references OnlyFans, Patreon, Fansly, or creator monetization
  Task involves Stripe subscriptions + video content + access control
  Combining NestJS/Node.js backend with a video server
---

# Content Subscription Platform

## Architecture Overview

The platform wraps a video backend (PeerTube, self-hosted HLS, etc.) with a NestJS application that handles monetization: subscriptions, pay-per-view (PPV), tipping, and creator dashboards.

```
Subscriber/Fan                          Creator
    │                                      │
    ▼                                      ▼
┌─────────────────────────────────────────────────┐
│           NestJS Service (API + Stripe)           │
│  ┌──────────┐ ┌──────────┐ ┌─────────────────┐  │
│  │ Auth     │ │ Payments │ │ Content Access   │  │
│  │ JWT      │ │ Stripe   │ │ Free / Sub / PPV │  │
│  └──────────┘ └──────────┘ └─────────────────┘  │
│                   │                              │
│  ┌────────────────▼──────────────────────────┐   │
│  │       Video Backend Client                │   │
│  │  (PeerTube API, S3, local storage)        │   │
│  └────────────────┬──────────────────────────┘   │
└───────────────────┼──────────────────────────────┘
                    │
┌───────────────────▼──────────────────────────────┐
│       Video Backend (PeerTube, S3, etc.)          │
│  Upload, transcode, HLS stream, store media       │
└──────────────────────────────────────────────────┘
```

## Key Database Schema (Prisma)

### Core Entities

```
User (id, peertubeId, email, name, role: FAN|CREATOR|ADMIN, stripeCustomerId)
  │
  ├── Creator (id, userId[unique], subscriptionPrice, bio, avatar, coverImage,
  │            stripeAccountId, payoutEnabled, totalEarned)
  │     ├── Subscription (fanId, creatorId, stripeSubId, status[ACTIVE|CANCELLED|PAST_DUE])
  │     ├── Post (type[TEXT|PHOTO|VIDEO|AUDIO], isPpv, ppvPrice, peertubeVideoId, ...)
  │     └── Tip (fanId, amount, postId?, stripePiId)
  │
  └── Subscription (fanId, creatorId, status)  [as fan]
  └── Like (userId, postId)
```

### Key Design Decisions

- **Single User table** with role field (FAN/CREATOR/ADMIN) — avoids duplicating auth
- **Creator is a User extension**, not a separate auth entity
- **Subscription.status** tracks billing state; content access control checks this
- **Post.isPpv** + **Post.ppvPrice** for pay-per-view locking
- **PeertubeVideoId** links our posts to PeerTube videos (nullable for text/photo-only posts)

## Deployment — Caddy + Cloudflare

When deploying the NestJS service behind Cloudflare proxied DNS:

### Caddy Reverse Proxy Config

```caddy
# Cloudflare handles SSL termination → serve plain HTTP
# Use http:// prefix to avoid Caddy auto-HTTPS redirect loop
http://onlyfans.yourdomain.com {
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

### Cloudflare DNS — Key Insight
- A record → server IP with orange cloud ON
- Caddy serves HTTP on port 80; Cloudflare handles SSL
- **Without `http://` prefix**: Caddy auto-HTTPS redirects HTTP→HTTPS, Cloudflare already terminates HTTPS → infinite 308 loop
- **Fix**: `http://domain.com` in Caddy site address disables HTTPS for that block

### Main Caddyfile Import
```caddy
import Caddyfile.onlyfans
```
```bash
caddy validate --config /etc/caddy/Caddyfile
caddy reload --config /etc/caddy/Caddyfile
```

## Stripe Integration

### Subscription Flow

```
1. Fan POST /payments/subscribe/:creatorId  { paymentMethodId }
2. Backend creates/finds Stripe Customer (saves stripeCustomerId on User)
3. Stripe Subscription created with monthly price → stripeSubId saved
4. Webhook: invoice.payment_succeeded → extends currentPeriodEnd
5. Webhook: customer.subscription.deleted → sets status = CANCELLED
6. Access check: sub.status === 'ACTIVE' && currentPeriodEnd > now
```

### Payment Flows

| Flow | Stripe Feature | Implementation |
|------|---------------|----------------|
| Monthly subscription | Subscriptions API | `stripe.subscriptions.create({ items: [{price_data: {recurring: {interval: 'month'}}}] })` |
| Pay-per-view (PPV) | Payment Intents | One-time charge; store `stripePiId` on Tip tied to Post |
| Tips | Payment Intents | One-time charge; store `stripePiId` on Tip |
| Creator payouts | Stripe Connect | Creator has `stripeAccountId`; platform transfers via Connect |

### Webhook Endpoint Setup

#### Option A: Stripe Dashboard
1. Stripe Dashboard → Developers → Webhooks → Add endpoint
2. URL: `https://onlyfans.yourdomain.com/api/v1/payments/webhook`
3. Events: `invoice.payment_succeeded`, `customer.subscription.deleted`, `payment_intent.succeeded`, `checkout.session.completed`
4. Copy signing secret → set as `STRIPE_WEBHOOK_SECRET` in `.env`

#### Option B: Stripe REST API (curl)
```bash
curl -s https://api.stripe.com/v1/webhook_endpoints \
  -u "sk_live_xxx:" \
  -d "url=https://onlyfans.yourdomain.com/api/v1/payments/webhook" \
  -d "enabled_events[]=invoice.payment_succeeded" \
  -d "enabled_events[]=customer.subscription.deleted" \
  -d "enabled_events[]=payment_intent.succeeded" \
  -d "enabled_events[]=checkout.session.completed" \
  -d "api_version=2024-11-20.acacia"
# Response includes "secret": "whsec_xxx" — save this as STRIPE_WEBHOOK_SECRET
```

### PaymentIntent Creation
When creating PaymentIntents programmatically, new Stripe accounts require explicitly specifying payment method types:
```bash
curl -s https://api.stripe.com/v1/payment_intents \
  -u "sk_live_xxx:" \
  -d "amount=999" \
  -d "currency=usd" \
  -d "payment_method_types[]=card" \
  -d "description=PPV video purchase"
```
Without `payment_method_types[]=card`, Stripe returns: _"No valid payment method types for this Payment Intent"_

### Webhook Events to Handle

```
customer.subscription.created
customer.subscription.updated
customer.subscription.deleted
invoice.payment_succeeded
invoice.payment_failed
payment_intent.succeeded
```

## Content Access Control

### Access Resolution Order

```typescript
async checkVideoAccess(userId: number, videoId: number) {
  1. Find Post by peertubeVideoId
  2. If no Post → public video
  3. If Post.isPublished && !Post.isPpv → public
  4. Check Subscription (fanId=userId, creatorId, status=ACTIVE) → grant
  5. If Post.isPpv, check Tip (fanId, creatorId, postId) → grant
  6. Otherwise → deny (return price for payment prompt)
}
```

### Frontend Integration

```typescript
// Before showing video, check access
const { access, reason, price } = await api.get(`/payments/check-access/${videoId}`);

if (access) {
  // Show PeerTube embed or HLS player
  showVideo(videoId);
} else if (reason === 'subscription') {
  showSubscribePrompt(price);
} else if (reason === 'ppv') {
  showPaymentPrompt(price, videoId);
}
```

## PeerTube API Client

### Auth Flow

```typescript
// 1. Get OAuth client credentials from PeerTube DB
// ⚠️ LOCALHOST BLOCK: PeerTube returns 403 when /oauth-clients/local
//    is accessed from 127.0.0.1. Use the configured webserver hostname
//    as the Host header (e.g., '15.204.211.233:9004')
const client = await api.get('/oauth-clients/local', {
  headers: { Host: 'your-peertube-hostname:port' }
});
// { clientId, clientSecret }

// 2. Login as admin (stored in .env)
// ⚠️ PeerTube /users/token endpoint REQUIRES application/x-www-form-urlencoded
//    Pass credentials as the REQUEST BODY, not query params!
//    Using `params` (query params) causes 400 "Token is invalid" errors.
const token = await api.post('/users/token',
  new URLSearchParams({
    client_id, client_secret,
    grant_type: 'password',
    username, password,
  }).toString(),
  {
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
  },
);
// { access_token, refresh_token }

// 3. Use token for all subsequent API calls
api.defaults.headers.Authorization = `Bearer ${token}`;
```

### Key PeerTube API Operations

| Operation | Method | Endpoint | Notes |
|-----------|--------|----------|-------|
| List videos | GET | /videos | Public |
| Upload video | POST | /videos/upload | Requires token, multipart form |
| Get video | GET | /videos/:id | Returns files, streamingPlaylists |
| Delete video | DELETE | /videos/:id | Requires token |
| Create user | POST | /users | Requires admin token |
| Get videos list | GET | /videos?filter=local | Filter to local videos |

### Upload Flow

```typescript
const form = new FormData();
form.append('videofile', fs.createReadStream(videoPath));
form.append('name', title);
form.append('privacy', isPpv ? '3' : '1'); // 3=private, 1=public
form.append('channelId', '1'); // ⚠️ REQUIRED! Without channelId → 400 error
if (metadata.tags) form.append('tags', tags.join(','));

const res = await api.post('/videos/upload', form, {
  headers: { Authorization: `Bearer ${token}`, ...form.getHeaders() },
  maxContentLength: Infinity,
  maxBodyLength: Infinity,
});
```

**ChannelId critical**: PeerTube requires `channelId` in upload FormData. Missing it returns HTTP 400 "invalid request" with no helpful error message. Default is `1` on fresh installs.

### PeerTube Privacy Levels

| Level | Meaning | Use Case |
|-------|---------|----------|
| 1 | Public | Free/teaser content |
| 2 | Unlisted | Link-only sharing |
| 3 | Private | Subscriber-only / PPV content |

For subscription/PPV content, upload as **private (3)** and use the NestJS access control layer to decide who sees the video.

## Pitfalls

- **Stripe webhook idempotency**: Use Stripe's `Idempotency-Key` header to avoid double-processing events
- **PeerTube OAuth client changes**: Each fresh PeerTube database creates NEW OAuth client credentials — save them after first setup or store in .env
- **PeerTube storage paths**: production.yaml MUST list ALL storage subdirectory paths (videos, web_videos, streaming_playlists, original_video_files, etc.) or transcoded files silently go nowhere
- **Upload flow privacy**: Private PeerTube videos won't federate but are still accessible via API with a valid token — NestJS access control layer is what actually gates content
- **Subscription status**: Don't rely solely on Stripe webhooks — periodically reconcile via Stripe API in case webhooks were missed
- **Token expiry**: PeerTube access tokens expire; implement refresh_token flow or re-login before batch operations
- **PeerTube OAuth token request**: `axios.post('/users/token', null, { params: {...} })` passes credentials as QUERY PARAMS, which PeerTube ignores. Must pass as x-www-form-urlencoded BODY: `new URLSearchParams({...}).toString()` as the second argument to `.post()`. Wrong approach returns 400 "Token is invalid".
- **PeerTube upload channelId**: Missing `channelId` in upload FormData returns HTTP 400 with no helpful message. Always append `form.append('channelId', '1')` (or get the actual channel ID via API).
- **FormData on Node.js**: Use `form-data` package, not the browser's FormData. Import with `const FormData = require('form-data')` to avoid ESM/CJS issues
- **Caddy behind Cloudflare — infinite 308 loop**: If Cloudflare proxies HTTPS and Caddy's auto-HTTPS is active, every request redirects HTTP→HTTPS → Cloudflare→Caddy→redirect loop. **Fix**: Use `http://domain.com` in the Caddy site address to disable auto-HTTPS for that block since Cloudflare handles SSL termination.
- **Stripe new account `payment_method_types`**: Fresh Stripe accounts need `payment_method_types[]=card` explicitly in PaymentIntent creation or it fails with "No valid payment method types". Activate payment methods in Stripe Dashboard first.

## Content Pipeline (Scraper → Upload)

### Batch Injection Script

Located at `/root/UltimaScraper/injector.py`. Takes already-downloaded media files and uploads them to the OnlyFans Service API, which handles PeerTube upload + PPV locking.

```bash
python3 injector.py --dir /path/to/videos --creator "Name" --price 4.99
```

See `references/batch-injection.md` for full usage.

### Lightweight OnlyFans Scraper (Playwright)

Located at `/opt/of_to_peertube.py` (created in session 2026-05-26). Downloads media from real OnlyFans.com creators and uploads to PeerTube. Uses **Playwright** to bypass Cloudflare/anti-bot (not direct `requests` which gets 403/404).

```bash
# Full pipeline: login → scrape top 18 creators → download → upload to PeerTube
python3 of_to_peertube.py
```

Key technique: Playwright opens headless Chromium, logs in with email/password, extracts auth from `localStorage['initObject']` (token, xbc, user-id), then uses `requests` for API calls and downloads.

See `references/scraper-tool.md` for the Playwright auth pattern.

### PeerTube Admin Patterns

See `references/peertube-admin-patterns.md` for:
- Host header bypass (OAuth client returns 403 on localhost)
- Password reset via PostgreSQL (with `$` escaping pitfalls)
- Upload flow via PeerTube API
- First-run notes (client credentials invalidate on DB reset)

### UltimaScraper Repo

Cloned at `/root/UltimaScraper` — https://github.com/UltimaHoarder/UltimaScraper (⭐ 4.2k). Its `ultima-scraper-api` Python package is installable (`pip3 install --only-binary :all: ultima-scraper-api`) but `ultima-scraper-collection` and `ultima-scraper-renamer` have dependency conflicts in the Hermes venv. For standalone scraping, use `scraper.py` instead.

## References

- `onlyfans-service-session.md` — Full implementation of NestJS + Stripe + PeerTube OnlyFans service built in session 2026-05-26
- `batch-injection.md` — Batch upload injector script usage
- `scraper-tool.md` — OnlyFans scraper for content ingestion (Playwright auth + requests download; replaces cookie-based fallback)
- `peertube-admin-patterns.md` — PeerTube API Host header bypass, password reset via PostgreSQL, upload flow, and first-run notes
