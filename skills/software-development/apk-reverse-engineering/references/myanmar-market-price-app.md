# Myanmar Market Price (MMP) App — Reverse Engineering Notes

**Package**: `com.david_khant.MyanmarMarketPrice` (Google Play)  
**Developer**: Hein Htet Aung (GitHub: `hein99`)  
**App type**: React Native (Expo) + Hermes engine v96  
**APK version analyzed**: 3.0.1 (2025-04-09)  
**APK size**: 56.9 MB (APKS bundle, base APK: 41.1 MB)

## API Server (Discovered via Hermes decompilation)

| Detail | Value |
|--------|-------|
| **Server** | `https://data-provider.getmmp.link` |
| **Base path** | `/v1` |
| **Auth** | `x-api-key` header |  
| **API Key** | `4f0b16e7b657302dfd92f3578cd263ae0c3fbc771d0eeca1b0143c8f26243ee9` |
| **SDK version** | Hermes v96 (React Native 0.76+) |

### Discovered Endpoints

| Endpoint | Description | Auth |
|----------|-------------|:----:|
| `GET /v1/test-connection` | Health check — `{"message":"Connection is OK!"}` | ❌ No |
| `GET /v1/currencies/latest-rates?isVisible=true` | Currency exchange rates (21+ currencies) | ✅ Yes |
| `GET /v1/myanmar-gold/latest-rates?isVisible=true` | Gold prices | ✅ Yes |
| `GET /v1/myanmar-gold/rates?myanmarGoldId=` | Gold by ID | ✅ Yes |
| `GET /v1/petrol/latest-rates?region_id=` | Fuel prices | ✅ Yes |
| `GET /v1/server-condition` | Server status | ✅ Yes |
| `GET /v1/app-versions/current?platform=` | App version check | ✅ Yes |
| `GET /v1/app-versions/latest?platform=` | Latest version | ✅ Yes |

### 4,330 MMK/USD — Origin Found

The **4,330** 실질중간값 (real mid-rate) is the **middle point between buy (4,280) and sell (4,380) rates** from the MMP live API:

```
USD: Buy=4,280  Sell=4,380  →  (4,280 + 4,380) / 2 = 4,330 MMK/USD
```

It is **not** hardcoded — the API serves live rates that update regularly.

### API Response Format

```json
{
  "latestRates": [{
    "id": 1,
    "currencyId": 1,
    "buyRate": "4280",
    "sellRate": "4380",
    "currency": {
      "code": "USD",
      "name": "United States Dollar",
      "symbol": "$",
      "isVisible": true
    }
  }, ...]
}
```

**Mid-rate formula**: `(float(buyRate) + float(sellRate)) / 2`

### Supported Currencies (from API)

USD, EUR, GBP, SGD, THB, CNY, MYR, JPY, KRW, AED, TWD, AUD, NZD, CAD, HKD, INR, MOP, VND, LAK, KHR, PHP

## Stationary API (Also Tested)

There's a second server **`condition-teller.getmmp.link`** — also alive but the data-provider subdomain is the actual data API with the API key from the compiled bundle.

## How the API Key Was Extracted

1. APK downloaded from `apk.house` (found base64-encoded `b=` param → decoded to direct S3 URL)
2. DEX files decompiled with `jadx` — no key found (native layer)
3. Hermes bytecode detected in `assets/index.android.bundle` (v96)
4. `P1sec/hermes-dec` installed from GitHub
5. `hbc-decompiler` produced `decompiled.js` (457K lines)
6. Grep for `baseURL` found: `https://data-provider.getmmp.link/v1`
7. Grep for `x-api-key` 5 lines later found the 64-char hex key
