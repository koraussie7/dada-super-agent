# Supplier Optimizer — Country Optimization Guide

Generated from session 2026-06-04. Run `python3 /root/scripts/supplier-optimizer.py` for live data.

## Key Insight: No Single Supplier Covers the World

CJ Dropshipping is great for Asia (cheap, close to China) but slow for US/Europe.
Spocket is great for US/EU (3-7 day warehouse delivery) but expensive for Asia.
Zendrop is best for USA (3-5 day, branded packaging) but limited global reach.
Printful is best for Mexico/Brazil (avoids high import tariffs via local POD production).

## Scoring Logic

Supplier scores are based on:
1. **Shipping speed** to target country (highest weight)
2. **Shipping cost** per 500g (medium weight)
3. **Product quality** rating (medium weight)
4. **Reliability/Trustpilot** score (medium weight)
5. **Platform fee** — free platforms get +0.5 bonus
6. **Directory penalty** — SaleHoo gets -3 (it's a directory, not fulfillment)
7. **Reliability penalty** — AliExpress gets -2

## Best Supplier Quick Reference

| Target Country | Best Supplier | Reason |
|---------------|--------------|--------|
| USA | Zendrop | 3-5 day, $2.40/500g, branded boxes |
| Canada | CJ Dropshipping | Cheapest option, decent speed |
| UK | Spocket | 3-7 day via EU warehouse |
| Germany | Spocket | 3-7 day via EU warehouse |
| France | Spocket | 3-7 day via EU warehouse |
| Italy | Spocket | 5-10 day via EU warehouse |
| Spain | CJ Dropshipping | Cheaper than Spocket |
| Singapore | CJ Dropshipping | 5-9 day, $3.30/500g |
| Malaysia | CJ Dropshipping | 4-8 day, $3.00/500g |
| Thailand | CJ Dropshipping | 4-8 day, $3.00/500g |
| Vietnam | Banzota | Custom sourcing + good regional shipping |
| Philippines | CJ Dropshipping | Only viable option |
| Indonesia | CJ Dropshipping | Only viable option |
| South Korea | CJ Dropshipping | 4-8 day, $3.90/500g |
| Japan | CJ Dropshipping | 4-7 day, $4.20/500g |
| Australia | Banzota | Better reliability than CJ |
| New Zealand | CJ Dropshipping | Only option |
| Brazil | Printful (MX) | Avoids high import tariffs |
| Mexico | Printful | Local POD production |

## One-Store-Global Playbook

A single Shopify store can service all 19 countries by:

1. **Region-based shipping profiles** — assign different rates per country group
2. **Multi-currency** — Shopify Payments auto-converts
3. **Supplier routing** — CJ for Asia, Spocket for EU, Zendrop for US
4. **Auto-fulfillment** — orders route by shipping address
