# Implementation Phases

> 6-phase, ~30-day build plan for complete dropshipping automation system.

## Phase 0: Foundation (Days 1-3)
- Clone all repos into workspace
- Install dependencies (Node.js 24+, Python 3.10+, PostgreSQL)
- Configure `.env` with API keys (Snipcart, Printful, OpenAI/Anthropic, Klaviyo, Stripe)
- Set up PostgreSQL database for Openship
- Create `src/lib/ai-marketing.ts` — central AI execution engine

## Phase 1: Core API Integration (Days 4-8)
- Create `/api/ai/product-description.ts` — AI-generated product descriptions + SEO
- Create `/api/ai/pricing.ts` — Pricing ladder + BE-ROAS calculation
- Create `/api/ai/ad-copy.ts` — 6 ad variations via Skill 05 Dropshipping Mode
- Create `/api/ai/email-flows.ts` — Email sequence config via Skill 14
- Create `/api/klaviyo/proxy.ts` — Klaviyo API proxy for Snipcart webhook events

## Phase 2: Storefront Enhancements (Days 9-14)
- Enhance `Product.tsx` — benefit bullets, trust badges, urgency countdown, pricing ladder
- Complete `Hero.tsx` — benefit headline + CTA + trust badges
- Enhance `Layout.tsx` — free-shipping bar, exit-intent popup
- Create `UrgencyBar.tsx`, `ExitIntentPopup.tsx`, `PricingLadder.tsx`, `TrustBadges.tsx`

## Phase 3: Analytics & Tracking (Days 15-17)
- Create `AnalyticsTracker.tsx` — GA4/Meta/TikTok pixel events
- Initialize pixels in `_app.tsx`
- Dynamic per-product SEO via `next-seo`
- UTM parameter capture

## Phase 4: Email & Openship Fulfillment (Days 18-20)
- Extend Snipcart webhook — on order.completed: fire Klaviyo events, create Openship order
- Configure Openship: connect shop (Snipcart) → channel (supplier)
- Set up product matching in Openship
- Create Klaviyo flows: welcome, abandoned cart, post-purchase, win-back

## Phase 5: Ad Creative Pipeline (Days 21-25)
- Weekly ad creative batch process (10 ads/week via Skills 04 + 05)
- `/api/ai/audit.ts` — weekly ad performance audit (Skill 21)
- `dropshipping-journal.md` — running spend/revenue/ROAS tracker

## Phase 6: 30-Day Launch Workflow (Days 26-30)
- Follow `dropshipping-launch-global` workflow:
  - Week 1: Product research + store setup + supplier sourcing
  - Week 2: Landing page + first creative batch + sample test
  - Week 3: Ad testing ($300-500 budget) + weekly audit + iteration
  - Week 4: Scale/pivot decision + email flows live + compliance
