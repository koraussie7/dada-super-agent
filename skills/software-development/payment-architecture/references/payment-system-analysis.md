---
name: payment-system-analysis
description: Analyze a website's payment/business model — pricing, payment gateways, monetization model (tokens/subscription/PPV), legal entity, and jurisdiction. Covers adult/cam/subscription platforms and general e-commerce.
version: 1.0.0
author: Hermes Agent (session-derived)
license: MIT
metadata:
  hermes:
    tags: [payment, analysis, business-model, pricing, legal, research]
    related_skills: [website-research, ecommerce-research, web-research, korean-payment-integration]
---

# Payment System Analysis

Analyze any website's payment infrastructure, pricing model, business structure, and monetization strategy. Works for adult cam sites, premium VOD platforms, subscription services, and general e-commerce.

## When to Use

User gives you a URL and asks to "analyze the payment system", "check pricing", "find out how this site makes money", "what payment gateways do they use", or "who runs this site."

**Two major categories of analysis:**
- **Consumer-facing** — token/subscription/PPV/adult/cam/e-commerce sites (Steps 1–8 below)
- **Enterprise/B2B fintech platform** — white-label software, payment processors, API-based platforms. These have source-code licenses, transaction tiers, and support contracts instead of token packages. See Step 9 for B2B pricing analysis methodology.

## Methodology

### Step 1: Navigate & Bypass Age Gates

Many sites (especially adult) require age confirmation:

```
browser_navigate(url)  →  click age-18+/confirm button
```

Look for: "I am 18+", "Enter", "Straight/Gay/Trans" entry buttons, cookie banners.

### Step 2: Identify the Monetization Model

Determine which type the site uses:

| Model | Description | Example Sites |
|-------|-------------|---------------|
| **Token-based** | Buy virtual currency → tip/spend on live shows | stripchats.io, Stripchat, Chaturbate |
| **Subscription (Premium)** | Fixed monthly/yearly fee → ad-free/4K/exclusive content | xnxx.tv (Gold), Pornhub Premium |
| **Pay-Per-View (PPV)** | Pay per specific video or live event | Many cam sites, OnlyFans-type |
| **Hybrid** | Free tier + premium upsell + tips | Most adult platforms |
| **Freemium** | Basic free, paid features | Dating apps, gaming |
| **Affiliate/Ad-based** | Free content, monetized via ads + affiliate links | Tube sites (non-premium) |

### Step 3: Find the Pricing Page

Common URL patterns to try:
```
/ tokens, / gold, / premium, / membership, / upgrade
/ pricing, / plans, / subscribe, / vip
/ buy, / purchase, / payments, / wallet
/ packages, / store, / shop
```

If redirecting logged-out users, note this — it means pricing is conditional.

### Step 4: Extract Price Information

**From browser (visible elements):**
- Scan page for token amounts, dollar values, package sizes
- Check sidebar filters (e.g., "비공개 쇼 8~12 토큰" reveals model price ranges)
- Look for tip menus, goal bars, private show rates

**From web_search:**
Search for pricing info using:
```
"{domain}" tokens price
"{domain}" premium cost
"{domain}" membership pricing 2026
```

### Step 5: Identify Payment Gateways

**Visual signals on the page:**
- Footer logos: VISA, Mastercard, American Express
- Processor names: CCBill, Stripe, PayPal, SegPay, Verotel, Epoch, Paxum
- "Powered by..." text at checkout

**Browser console probes:**
```javascript
// Find payment-related links
document.querySelectorAll('a[href*="gold"], a[href*="premium"], a[href*="payment"], a[href*="purchase"], a[href*="subscribe"], a[href*="checkout"], a[href*="buy"], a[href*="ccbill"], a[href*="epoch"], a[href*="verotel"]')
// Search page text for processor names
document.body.innerText.match(/ccbill|stripe|paypal|segpay|verotel|epoch|paxum|neteller|skrill/gi)
```

**Terms of Service analysis:**
- Navigate to `/terms`, `/terms-of-service`, or `/legal`
- Extract the legal entity name and jurisdiction
- Example: "Technius Ltd, Limassol, Cyprus" → Cyprus company, EU jurisdiction
- Example: "Bridgemaze Partners s.r.o, Prague, Czech Republic" + "Miami, FL, USA"

**Payment domain check:**
Sometimes payment processing lives on a separate subdomain:
```
gold.example.com / pay.example.com / billing.example.com
checkout.example.com / info.example.com / members.example.com
```

### Step 6: Legal Entity & Jurisdiction Research

From the Terms of Service, extract:

| Field | What to look for |
|-------|-----------------|
| **Company name** | Usually in "We are [Company Name]" |
| **Legal form** | Ltd, LLC, GmbH, s.r.o, Inc, Corp |
| **Registration number** | HE349515 (Cyprus), 075 51 77 (Czech), etc. |
| **Registered address** | Street, city, postal code, country |
| **Jurisdiction enforcement** | Where disputes are resolved |
| **Additional entities** | Some have dual HQ (e.g., Czech + USA) |

**What jurisdiction implies:**
- **Cyprus** — common for adult platforms (favorable tax, EU member)
- **Czech Republic** — common for European tube sites
- **Netherlands/Curaçao** — common for gaming/gambling
- **Panama/Delaware/Wyoming** — privacy-focused incorporations
- **USA (Florida/Delaware)** — US-facing businesses

### Step 7: Revenue Model Estimation

**For token-based sites:**
```
Estimated user spend = Token package price × number of packages sold
Model earnings = Tokens held × token value (e.g., $0.08/token on large packs)
Platform take = 40-60% of user spend
```

**For subscription sites:**
```
Revenue = Monthly price × active subscribers
Annual revenue = Monthly × 12 × subscribers (accounting for churn)
```

**Common token package sizes and pricing (Stripchat/XNXX standard):**

| Package | Tokens | Est. Price |
|---------|--------|------------|
| Starter | 90–100 | $9.99 |
| Basic | 200–330 | $19.99 |
| Standard | 500–550 | $44.99 |
| Premium | 1,000–1,050 | $79.99 |
| VIP | 2,500 | $179.99 |
| Platinum | 5,000–6,000 | $359.99 |

### Step 8: Cross-Site Comparison

When asked to compare, highlight:

- **Model difference**: Token-based vs subscription vs PPV
- **Price per minute/hour**: For cam sites, compare private show rates
- **Payment methods**: VISA/MC vs PayPal vs crypto
- **Legal footing**: Cyprus vs Czech vs US vs offshore
- **Content type**: Live cam vs recorded VOD vs hybrid

### Step 9: B2B Enterprise FinTech Platform Pricing Analysis

When the target is a white-label fintech platform, payment processor API, or B2B SaaS (e.g., SDK.finance, Stripe, Adyen, Marqeta), the analysis pattern differs fundamentally from consumer-facing sites.

#### What distinguishes B2B pricing analysis

| Consumer | B2B Enterprise |
|----------|---------------|
| Token packages ($9.99–$359.99) | Source-code licenses ($30K–$300K+) |
| Monthly subscriptions | Annual/lifetime contracts |
| Per-user billing | Transaction-volume pricing |
| Publicly listed prices | "Request a quote" model |
| Self-serve checkout | Sales-led negotiation |

#### Research methodology

**1. Pricing page investigation**
- Check: `/pricing`, `/pricing-saas`, `/getting-started/fees-and-payments`
- Most enterprise platforms hide full pricing — note this as a signal (not transparent vs fully public)
- Distinguish between: Development/staging pricing vs Live/production pricing

**2. Licensing model extraction**
Look for these dimensions (not always all disclosed):
```text
- Annual vs Lifetime vs Subscription (recurring vs one-time)
- On-premise vs Cloud vs PaaS deployment
- Source code access: full ownership vs API-only vs white-label
- Support tiers: included vs premium SLA
- Transaction fee structure: flat, tiered, or zero (volume-based)
```

**3. Company & jurisdiction research**
```bash
# Company registration
"SDK.finance" TechFin UAB Lithuania
# Check for proper EU registration number
# Verify physical address exists
```

Key questions:
- What country is the company registered in? (EU = regulated, stable)
- Is the legal entity different from the brand name?
- What compliance certifications exist? (PCI DSS, GDPR, ISO 27001, SOC2)
- What are the payment settlement terms? (T+1, T+3, monthly net?)

**4. Estimate total cost of ownership**
```text
TCO = License fee (annual or amortized lifetime)
    + Monthly platform fee (dev + live)
    + Per-transaction fees (tiered by volume)
    + Integration/customization costs
    + Support (included vs premium add-on)
```

**5. Compare against alternatives**
Research 2–3 competitor platforms to contextualize pricing (e.g., Stripe vs Adyen vs SDK.finance vs Mambu vs Thought Machine).

#### Example: SDK.finance pricing structure

| Component | Cost |
|-----------|------|
| Annual license | ~$30K–$100K/yr (est.) |
| Lifetime license | ~$100K–$300K+ (est.) |
| Development mode | ~$900/month |
| Live mode (minimum) | $2,500/month |
| Per-transaction fee | $0.10 → $0.00005 (volume-based) |
| Support | 6mo included, 12mo updates, extended via contract |

See `references/sdk-finance-pricing.md` for the full research data.

## Common Pitfalls

- **Age gates block access**: Must click through before pricing is visible. Some require account creation.
- **Pricing hidden behind login**: Many sites only show prices after signup. Rely on web search or ToS.
- **Payment processor not visible on main site**: Often only revealed at checkout step. Check the checkout subdomain.
- **White-label/rebranded platforms**: stripchats.io is a Stripchat clone; pricing mirrors the parent platform. Note this.
- **Dynamic pricing**: Some sites offer discounted first-month pricing (e.g., $9.99 first month, then $29.99).
- **Token economics vary by package**: Larger packages give better per-token rates. Give a range, not a single number.
- **Company names in ToS are sometimes shell entities**: Cross-reference with web search for the actual parent company.
- **B2B platforms rarely publish pricing**: "Request a quote" ≠ expensive. Some have affordable entry tiers. Check third-party review sites (SoftwareFinder, Capterra, G2) for price estimates.
- **Development vs Live pricing differs significantly**: B2B fintech platforms often have low dev mode fees ($900/mo) vs high live mode minimums ($2,500+/mo). Always distinguish these.
- **Per-transaction fees in B2B are volume-dependent**: The rate often drops from $0.10 to $0.00005 at high volumes. Don't report a single number — show the tiered range.
- **Fintech licensing is negotiable**: Enterprise quotes can vary 2-3x based on modules, customization scope, and support SLA. Public estimates are guidelines only.
- **Payment gateway availability ≠ merchant eligibility**: CCBill may support Lithuania for consumer payments, but merchant signup requires proof of business presence in a supported region. Check both dimensions separately.

## References

See `website-research` skill for traffic/revenue estimation methodology.
See `ecommerce-research` for product/audience demographics.
- `references/sdk-finance-pricing.md` — B2B enterprise white-label fintech platform pricing research (SDK.finance case study)
- `references/stripchats-io-analysis.md` — Consumer token-based cam site analysis example
- `references/xnxx-gold-analysis.md` — Consumer subscription VOD analysis example
- `references/hyperswitch-payment-orchestration.md` — Open-source payment orchestration via Hyperswitch: custom connector development, multi-PG routing, failover architecture, and CCBill integration strategy
