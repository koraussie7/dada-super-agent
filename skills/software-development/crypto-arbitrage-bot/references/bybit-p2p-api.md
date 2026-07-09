# Bybit P2P API Reference

## Endpoint

```
POST https://api.bybit.com/v5/p2p/item
Content-Type: application/json
```

## Buy USDT (from cheapest seller)

```python
payload = {
    "userId": "",
    "tokenId": "USDT",
    "currencyId": "VND",
    "payment": [],
    "side": "SELL",       # Advertiser sells → I buy
    "size": "10",         # Page size
    "page": 1,
    "amount": "",
    "authMaker": False,
    "canTrade": True
}

# Sort by price ascending, pick first:
items.sort(key=lambda x: float(x['price']))
best_price = float(items[0]['price'])
```

## Sell USDT (to highest buyer)

```python
payload = {
    "userId": "",
    "tokenId": "USDT",
    "currencyId": "VND",
    "payment": [],
    "side": "BUY",        # Advertiser buys → I sell
    "size": "10",
    "page": 1,
    "amount": "",
    "authMaker": False,
    "canTrade": True
}

# Sort by price descending, pick first:
items.sort(key=lambda x: float(x['price']), reverse=True)
best_price = float(items[0]['price'])
```

## Response Format

```json
{
    "retCode": 0,
    "retMsg": "OK",
    "result": {
        "items": [
            {
                "price": "26904",
                "amount": "50000",
                "nickName": "seller123",
                "orderCompleteNum": 1500,
                "recentOrderNum": 50,
                "recentExecuteNum": 48,
                "recentCancelNum": 2,
                "recentCompletionRate": 96.0,
                "recentAdmOrderCompletionRate": 96.0,
                "minAmount": "50000",
                "maxAmount": "50000000",
                "payments": [
                    {"type": "BANK", "name": "Vietcombank"}
                ],
                "currencyId": "VND",
                "tokenId": "USDT",
                "side": "SELL",
                "lastAgencyTime": 1680000000,
                "createDate": 1680000000,
                "orderId": "xxxx"
            }
        ]
    }
}
```

## Error Codes

| retCode | Meaning |
|---------|---------|
| 0       | Success |
| 10001   | System error |
| 10003   | Parameter error (check payload structure) |
| 10010   | Rate limited |
| 10012   | IP restricted |
