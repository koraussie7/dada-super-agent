---
name: adult-site-payment-analysis
description: "Analyze adult entertainment site payment models, processors, pricing, and legal structure — token economics vs subscription, identifying the payment gateway, operating company, and compliance requirements."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [payment, analysis, adult, ccbill, high-risk, processor, token, subscription]
    related_skills: [web-research]
---

# Adult Site Payment System Analysis

## Overview

Analyze the payment infrastructure of adult entertainment websites — live cam platforms (token-based), premium tube sites (subscription-based), fan/clip stores, and dating platforms. Adult sites use specialized high-risk payment processors that differ significantly from mainstream e-commerce (Stripe/PayPal). This skill provides a systematic methodology for identifying the payment model, processor, pricing, operating company, legal jurisdiction, and revenue structure.

**Core principle:** Every adult site has a payment model you can reverse-engineer from publicly visible signals — no account creation needed.

---

## When to Use

- User asks "분석해조" (analyze this) for an adult/NSFW site
- User provides a URL and asks about pricing, payment model, or business structure
- Need to compare token-based vs subscription-based models
- Need to identify which high-risk processor (CCBill, Verotel, Epoch, SegPay) a site uses
- Investigating the operating company behind a site

---

## Analysis Framework — 7 Layers

### Layer 1: Site Category & Payment Model

Identify the site type first — this determines the payment model:

| Site Type | Payment Model | Examples |
|-----------|--------------|----------|
| **Live cam** | Token-based (prepaid) | stripchats.io, Chaturbate, Stripchat, LiveJasmin, BongaCams |
| **Premium tube** | Subscription (recurring) | xnxx.tv (GOLD), Pornhub Premium, Brazzers, BangBros |
| **Fan/club** | Subscription + PPV tips | OnlyFans, Fansly, ManyVids |
| **Clip store** | Per-video purchase | Clips4Sale, IWantClips |
| **Dating/escort** | Credits/pay-per-chat | AdultFriendFinder, Seeking |
| **AI companion** | Subscription + message credits | Character.AI NSFW clones |

**How to identify:** Look at the checkout flow — "buy tokens" → token-based. "Subscribe $X/month" → subscription. "Buy credits" → hybrid.

### Layer 2: Operating Company & Jurisdiction

Find the legal entity behind the site. This determines compliance requirements and chargeback recourse.

**Check these sources in order:**

1. **Site footer** — Usually has company name, registration number, address
2. **Terms of Service** — Section 1 or preamble always names the operating company
3. **Privacy Policy** — Data controller info
4. **WHOIS lookup** — Domain registration (may be privacy-shielded)
5. **About page** / Contact page

## Common Jurisdictions for Adult Sites (from ToS)

| Jurisdiction | Typical Entity | Reason |
|-------------|---------------|--------|
| **Cyprus** | Technius Ltd, WebGroup Cyprus | EU member, low corp tax (12.5%), adult-friendly banking |
| **Czech Republic** | Bridgemaze Partners s.r.o | EU member, adult industry hub |
| **Netherlands** | Various | Progressive laws |
| **Panama** | Various | Tax optimization |
| **UK** | Various | Strict but clear 2257 compliance |
| **USA (Miami FL)** | US LLC | 2257 compliance, content hosting |
| **USA (Delaware)** | LLC or C-Corp | $300 setup, best for startups + Stripe/Mercury accounts |

For detailed cost/comparison of company formation by jurisdiction, see `references/company-formation-costs.md` — covers setup fees, annual costs, bank account difficulty, and adult-industry suitability across 10 jurisdictions.

### Layer 3: Payment Processor Identification

This is the most important identification — the processor determines fees, settlement times, and card acceptance.

**Signals to look for (from most reliable to least):**

1. **HTML source / page scripts** — Search for: `ccbill`, `verotel`, `epoch`, `segpay`, `stripe`, `securionpay`, `paddle`, `nowpayments`, `coingate`
2. **Card logos in footer** — Visa + MC + Discover + JCB = likely CCBill. Visa + MC only = Verotel or SegPay.
3. **Checkout URL patterns**: 
   - `ccbill.com` or `bill.ccbill.com` → CCBill
   - `verotel.com` → Verotel
   - `epoch.com` → Epoch
   - `segpay.com` → SegPay
4. **Payment page subdomain**: `info.xnxx.gold` (staging site for payment)
5. **OAuth / social login** — Google + X/Twitter indicates a modern stack (often SegPay or in-house)
6. **Network requests** — Watch for POST to known processor endpoints (use browser_console with dev tools)

**Processor identification cheat sheet:**

| Signal | Indicates |
|--------|-----------|
| Visa + MC + Discover + JCB in footer | CCBill (covers the most card brands) |
| SEPA option at checkout | Verotel (EU-focused) |
| Simple 1-page checkout | Epoch |
| Subscription-focused UI with strong rebill management | SegPay |
| Crypto toggle at checkout | NOWPayments or CoinGate integrated |
| No card brands shown, only "credit/debit card" | Generic — any processor |
| Google Pay / Apple Pay | Stripe or SegPay (rare for adult) |

### Layer 4: Pricing & Token Economics

**Token-based platforms:**

```
Method: Find private show price, compare with token packages
Token price = Package cost ÷ Number of tokens
Private show cost in USD = Show price in tokens × Token price
```

**Step 1:** Find the per-minute token price (usually shown on model page as "비공개 쇼 90 토큰")
**Step 2:** Find token packages by checking the "Buy Tokens" modal or pricing page
**Step 3:** Calculate effective USD cost:
- If 90 tokens/min and 90 tokens = $9.99 package → $9.99/min private show
- If 90 tokens/min and 1000 tokens = $79.99 → $0.08/token → $7.20/min

**Common token package pricing (Stripchat/Stripchats.io standard):**

| Package | Tokens | ~USD | Token cost |
|---------|--------|------|-----------|
| Starter | 90 | $9.99 | $0.111 |
| Basic | 200 | $19.99 | $0.100 |
| Standard | 500 | $44.99 | $0.090 |
| Premium | 1,000 | $79.99 | $0.080 |
| VIP | 2,500 | $179.99 | $0.072 |
| Platinum | 6,000 | $359.99 | $0.060 |

**Remember:** Bulk tokens cost less per token. Users paying per-minute via small packages pay more.

**Subscription-based platforms:**

```
Monthly price → Usually displayed upfront on the GOLD/premium page
Annual price → Annual ÷ 12 = effective monthly cost (discount % vs monthly)
```

**Common subscription pricing:**
- XNXX GOLD: $9.99/month or $95.88/year ($7.99/mo effective, 20% discount)
- Brazzers: $14.99/month
- BangBros: $14.95/month
- Pornhub Premium: $9.99/month

**Revenue estimation for token models:**
```
Model earnings = Total tokens × Token USD value × Model payout %
Platform cut = 40-60% (industry standard)
Model take-home = Total tokens × Token value × (100% - Platform cut)
```

Example: suki-1 has 70.4k tokens at $0.08/token = $5,632 gross
- Platform (60%) keeps ~$3,379
- Model (40%) earns ~$2,253

### Layer 5: Card Acceptance & Geo Restrictions

**Check which countries' cards the processor accepts:**

1. **CCBill** — Best global coverage. Accepts 196+ countries, including Korea (JCB), Japan, EU, US, Canada, Australia, Brazil, Mexico.
2. **Verotel** — Strong EU coverage, weaker for Asia/Japan. SEPA bank transfer as alternative.
3. **Epoch** — Moderate global coverage, strongest in US/UK/Canada.
4. **SegPay** — US/UK/Canada/EU focused.

**Korean card compatibility (important for Korean users):**

| Processor | Korean Cards | Reason |
|-----------|-------------|--------|
| CCBill | ✅ Limited | JCB works, some Visa/MC may decline |
| Verotel | ❌ | No SEPA in Korea |
| Epoch | ❌ | No Korean-specific support |
| SegPay | ❌ | No Korean-specific support |
| Crypto | ✅ | No geo restrictions |

### Layer 6: Compliance Requirements

All adult sites must meet these to process payments:

1. **18+ Age Gate** — Required before any explicit content
2. **2257 Record-Keeping** — US federal law for all producers of explicit content (applies even to non-US sites if accessible in US)
3. **Terms of Service** — Must include refund policy, chargeback procedure, complaint handling
4. **Privacy Policy** — GDPR if EU users, CCPA if California users
5. **Cookie Consent** — EU ePrivacy directive
6. **DMCA/Copyright** — Content removal process
7. **Complaint Form** — Internal complaint handling system (mandatory for Visa/MC)

**Checklist for verification:**
- [ ] Age verification gate on entry
- [ ] Terms of Service link in footer
- [ ] Privacy Policy link
- [ ] Refund/Cancellation policy
- [ ] 2257 Compliance Statement
- [ ] Cookie consent banner
- [ ] Contact/Support page
- [ ] Content removal/DMCA page
- [ ] Parental controls info

### Layer 7: Comparison & Report

When comparing two or more sites, structure the report as:

```markdown
## 📋 기본 정보
| 항목 | Site A | Site B |
|------|--------|--------|
| 운영사 | | |
| 주소 | | |
| 모델 | 토큰/구독 | 토큰/구독 |
| 결제 | CCBill/등 | CCBill/등 |

## 💰 가격 비교
...

## 💳 결제 수단
...

## 📊 종합 분석
...
```

---

## Browser Investigation Sequence

When analyzing a new site via browser, follow this sequence:

1. `browser_navigate(url)` — Load the page
2. Handle age gate (if any) — click "I am 18+" or equivalent
3. `browser_snapshot()` — Survey the page for model info, private show prices, tip menus
4. **Check footer** — Company info, card logos, processor hints
5. **Click "GOLD" / "Premium" / "Buy Tokens"** — Navigate to pricing page
6. `browser_console(expression=...)` — Search HTML for processor names, payment URLs
7. **Check Terms of Service** (`/terms`) — Company name, registration, legal jurisdiction
8. **Look at checkout modal** — If accessible, note URL patterns, card logos, payment options
9. **Cross-reference with known pricing** — Compare with industry averages

**Pro tip:** Many adult sites hide pricing behind a login wall. For token prices, search the web for the site name + "token price" or check review sites.

---

## Common Processor Reference

See `references/adult-payment-processors.md` for detailed comparison of CCBill, Verotel, Epoch, SegPay, and crypto options.

---

## Pitfalls

- ⚠️ **Don't assume Stripe/PayPal** — Adult sites cannot use mainstream processors. If you find Stripe, the site is either non-explicit or flying under the radar.
- ⚠️ **Age gate blocks browser tools** — Always click through the age verification first before investigating payment pages.
- ⚠️ **Pricing often behind login** — You may need to search third-party review sites for actual pricing.
- ⚠️ **Token packages vary by region** — Different countries may see different prices and package sizes.
- ⚠️ **Payment processor ≠ acquiring bank** — CCBill is a gateway/processor that works with multiple acquiring banks underneath. The same CCBill checkout page can use different acquirers based on the merchant's risk profile.
- ⚠️ **Terms of service date matters** — Always note the "effective date" and "last modified" to gauge how current the legal info is.
- ⚠️ **Korean card acceptance is limited** — Only CCBill (with JCB) reliably processes Korean cards for adult sites.

---

## Related Skills

- `payment-system-analysis` — For general payment/business model analysis methodology (broader scope, includes non-adult e-commerce)
- `web-research` — For finding review sites with pricing data
- `website-research` — For analyzing general website traffic and tech stack
