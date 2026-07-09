# CJ Dropshipping Shipping Rates 2026 — Global Reference

Source: CJ Dropshipping official pricing, 500g package from China warehouse.

## Country Shipping Table

| Country | Code | Ship 500g (USD) | Ship 1kg (USD) | Delivery Days | Currency | VAT | Tier |
|---------|------|-----------------|----------------|---------------|----------|-----|------|
| USA | US | $9.56 | $14.20 | 9~17일 | USD | 0% | 1 |
| UK | GB | $7.79 | $11.50 | 7~12일 | GBP | 20% | 1 |
| Germany | DE | $7.71 | $11.30 | 8~15일 | EUR | 19% | 1 |
| France | FR | $8.41 | $12.50 | 6~12일 | EUR | 20% | 1 |
| Italy | IT | $8.94 | $13.20 | 10~18일 | EUR | 22% | 1 |
| Spain | ES | $8.41 | $12.50 | 7~15일 | EUR | 21% | 1 |
| Australia | AU | $10.90 | $14.50 | 9~19일 | AUD | 10% | 1 |
| Canada | CA | $11.24 | $15.00 | 10~20일 | CAD | 5% | 1 |
| New Zealand | NZ | $10.98 | $14.80 | 7~15일 | NZD | 15% | 1 |
| Mexico | MX | $10.71 | $14.50 | 12~17일 | MXN | 16% | 2 |
| Singapore | SG | $5.50 | $8.00 | 5~9일 | SGD | 9% | 2 |
| Malaysia | MY | $5.00 | $7.50 | 4~8일 | MYR | 0% | 2 |
| Thailand | TH | $5.00 | $7.50 | 4~8일 | THB | 7% | 2 |
| Vietnam | VN | $5.50 | $8.00 | 5~10일 | VND | 10% | 3 |
| Philippines | PH | $6.00 | $9.00 | 5~12일 | PHP | 12% | 3 |
| Indonesia | ID | $5.50 | $8.50 | 5~10일 | IDR | 11% | 3 |
| South Korea | KR | $6.50 | $9.50 | 4~8일 | KRW | 10% | 2 |
| Japan | JP | $7.00 | $10.00 | 4~7일 | JPY | 10% | 2 |
| Brazil | BR | $15.00 | $22.00 | 15~30일 | BRL | 17% | 3 |

## Weight-Based Shipping Calculator

```python
def calc_shipping(weight_g, country_shipping_500g, country_shipping_1kg):
    if weight_g <= 100:  return country_shipping_500g * 0.78
    elif weight_g <= 250: return country_shipping_500g * 0.90
    elif weight_g <= 500: return country_shipping_500g
    elif weight_g <= 1000: return country_shipping_1kg
    else: return country_shipping_1kg + (weight_g - 1000) / 1000 * 5
```

## Key Rules

- **Tier 1** (US/UK/DE/AU/CA): High shipping cost ($7.71~11.24) but high purchase power → 2.5x markup viable
- **Tier 2** (SG/MY/TH/KR/JP): Low shipping ($5~7) due to proximity to China → 2.0~2.5x markup
- **Tier 3** (VN/PH/ID/BR): Lowest shipping ($5~6) but low purchase power → 1.8~2.0x markup, volume game
- **Products under $20 AUD selling price lose money** after shipping + fees on single-item CJ shipping
