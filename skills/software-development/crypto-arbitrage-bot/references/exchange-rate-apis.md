# Exchange Rate API Reference

## Free Real-Time APIs (no key required)

### 1. open.er-api.com (recommended)

```
GET https://open.er-api.com/v6/latest/KRW
```

Response:
```json
{
    "result": "success",
    "base_code": "KRW",
    "rates": {
        "USD": 0.00072,
        "VND": 18.2
    }
}
```

Usage:
```python
r = requests.get("https://open.er-api.com/v6/latest/KRW", timeout=10)
data = r.json()
vnd_rate = data['rates']['VND']  # 1 KRW = X VND
```

Also works with USD base:
```
GET https://open.er-api.com/v6/latest/USD
# → rates['KRW'], rates['VND']
```

### 2. exchangerate.host (backup)

```
GET https://api.exchangerate.host/latest?base=KRW&symbols=VND
```

### 3. KRW/VND Fallback Values

When APIs fail, use approximate last-known rates:
- 1 KRW ≈ 17.0~18.5 VND (check recent range)
- 1 USD ≈ 1,300~1,400 KRW (check recent range)
- 1 USD ≈ 25,000~26,000 VND (check recent range)

These change daily — hardcoding loses money.

## KRW/VND Rate via Indirect Calculation

```
KRW → USD → VND:
1. Get USD/KRW: GET https://open.er-api.com/v6/latest/USD → rates['KRW'] = 1350
2. Get USD/VND: GET https://open.er-api.com/v6/latest/USD → rates['VND'] = 25500
3. KRW/VND = VND / KRW = 25500 / 1350 = 18.89
```

Or direct:
```
GET https://open.er-api.com/v6/latest/KRW → rates['VND']
```
