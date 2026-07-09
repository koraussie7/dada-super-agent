# Korean Product Shipping Comparison

>*This reference supplements the `dropshipping-automation` skill with detailed K-product shipping rate tables by method, weight, and country.*

## EMS (Korea Post) — $23~52 to USA (500g~5kg)

| Weight | USA | Canada | Japan | UK/Germany | UAE | Brazil |
|--------|-----|--------|-------|-----------|-----|--------|
| 0.5kg | $23 | $23 | $14 | $26 | $26 | $26 |
| 1.0kg | $26 | $26 | $17 | $29 | $29 | $29 |
| 2.0kg | $33 | $33 | $22 | $37 | $37 | $37 |
| 5.0kg | $52 | $52 | $35 | $58 | $58 | $58 |
| Delivery | 3~7d | 3~7d | 2~4d | 5~10d | 5~10d | 7~14d |

## K-Packet (Korea Post, <2kg only) — $8~22 to USA

| Weight | USA | Japan | UK | Singapore |
|--------|-----|-------|-----|-----------|
| 0.1kg | $8.00 | $5.50 | $9.00 | $5.50 |
| 0.5kg | $11.50 | $8.00 | $12.50 | $8.00 |
| 1.0kg | $15.50 | $11.00 | $17.00 | $11.00 |
| 2.0kg | $22.00 | $16.00 | $24.00 | $16.00 |
| Delivery | 7~14d | 3~7d | 7~14d | 4~8d |

## K-Dropshipping Small Packet (Business Rates) — $4~25 to USA

| Weight | USA | Japan | UK | Singapore | UAE | Brazil |
|--------|-----|-------|-----|-----------|-----|--------|
| 0.1kg | $4.00 | $2.50 | $5.00 | $3.00 | $5.00 | $6.00 |
| 0.5kg | $5.50 | $3.50 | $6.50 | $4.00 | $6.50 | $8.00 |
| 1.0kg | $9.00 | $6.00 | $10.00 | $7.00 | $10.00 | $13.00 |
| 2.0kg | $14.00 | $10.00 | $16.00 | $12.00 | $16.00 | $20.00 |
| 5.0kg | $25.00 | $18.00 | $28.00 | $20.00 | $28.00 | $35.00 |
| Delivery | 7~14d | 3~7d | 7~14d | 5~10d | 7~14d | 10~20d |

## K-Dropshipping US Warehouse — $2~15 to USA (Fastest)

| Weight | USA | Canada | Mexico |
|--------|-----|--------|--------|
| 0.05kg | $2.00 | $2.50 | $3.00 |
| 0.25kg | $2.50 | $3.00 | $4.00 |
| 0.5kg | $3.00 | $3.50 | $5.00 |
| 1.0kg | $5.00 | $5.50 | $8.00 |
| 2.0kg | $8.00 | $9.00 | $12.00 |
| 5.0kg | $15.00 | $17.00 | $20.00 |
| Delivery | **2~5d** | 3~7d | 5~10d |

## DHL Express — $28~55 to USA

| Weight | USA | UK | Japan | Singapore |
|--------|-----|-----|-------|-----------|
| 0.5kg | $28 | $30 | $20 | $20 |
| 1.0kg | $32 | $35 | $24 | $24 |
| 2.0kg | $38 | $42 | $28 | $28 |
| 5.0kg | $55 | $60 | $40 | $40 |
| Delivery | 2~4d | 2~4d | 1~3d | 1~3d |

## Critical Takeaway

**EMS direct shipping costs 7~10x more than K-Dropshipping US warehouse.** For a 50g 선세럼 ($6 cost, $21 sell):

| Method | Shipping | Profit | Margin |
|--------|----------|--------|--------|
| EMS | $23.00 | **-$8** | ❌ Loss |
| K-Packet | $11.50 | $3.50 | 17% |
| KD Small Packet | $4.00 | $11.00 | 52% |
| 🏆 KD US Warehouse | **$2.00** | **$13.00** | **62%** |

## Research Script

Run the automated research tool to regenerate this comparison at any time:
```bash
python3 /root/scripts/k-shipping-research.py
```

DB tables: `k_shipping_methods` (5 methods × 22 countries) and `k_shipping_strategy` (optimal method per product×country combo) in `/root/.dropship/global.db`.
