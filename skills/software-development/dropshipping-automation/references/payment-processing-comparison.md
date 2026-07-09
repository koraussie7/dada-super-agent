# Payment Processing for US-Targeted Dropshipping

>*Reference for the `dropshipping-automation` skill — entity selection, setup costs, fees comparison*

## The Decision

For a non-US resident running a US-targeted K-product WooCommerce store:

| Option | Setup | Annual | Trust | Effective Fee | Verdict |
|--------|-------|--------|-------|---------------|---------|
| 🏆 **US LLC + Stripe** | **$100** | $200 | ✅ US company | 2.9%+$0.30 | **BEST** |
| Airwallex | $0 | $0 | ⚠️ Low | 2.8%+$0.30 | OK fallback |
| 호주법인 + Stripe | $1,200~2,000 | $2,000~4,000 | ❌ Foreign | 3.1%+0.30+2% FX | ❌ Avoid |
| PayPal Standard | $0 | $0 | ⚠️ OK | 3.5%+$0.49 | Include as option |

## US LLC Setup (Non-Resident)

1. **Wyoming LLC via Firstbase** ($100 + state fee ~$100, 1~3d)
2. **IRS EIN** (included with Firstbase, 1~2d)
3. **Mercury Bank** (free, online, non-resident OK, 1~3d)
4. **Stripe account** (US LLC + Mercury routing, 1~2d)
5. **WooCommerce Stripe plugin** (free, native)

## 3-Month Projection ($5K/mo)

| Item | 🏆 US LLC+Stripe | 호주+Stripe | Airwallex |
|------|-----------------|-----------|-----------|
| Revenue | $5,000 | $5,000 | $5,000 |
| Card fee | -$145 (2.9%) | -$155 (3.1%) | -$140 (2.8%) |
| FX fee | **$0** (USD→USD) | -$100 (AUD conv) | -$25 (0.5%) |
| Net monthly | $4,855 | $4,745 | $4,835 |
| Annual net | $58,260 | $56,940 | $58,020 |
| Entity cost | -$200 | -$2,000 | $0 |
| **Annual final** | **$58,060** 🏆 | $54,940 | $58,020 |
| Settle time | 7d | 7~14d | 7~30d ⚠️ |
| US trust | High | Low | Low |

## Tax Note

- **US**: Non-resident LLC with no US-source income (products ship from Korea, no US office) = $0 US tax
- **Korea**: Report as foreign income under Korean tax law

## Pitfalls
- Stripe holds 7% for 90 days on new accounts
- Don't use shared Stripe accounts across different entities
- K-Dropshipping accepts USD directly — no conversion needed
- Always test with Stripe test mode before going live
