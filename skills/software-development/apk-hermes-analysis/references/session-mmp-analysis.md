# Session Reference: MMP APK Analysis (2026-07-07)

## Target
Extract the real-time MMK exchange rate API endpoint and key from the "Myanmar Market Price" (MMP) Android app.

## App Info
- **Package**: `com.david_khant.MyanmarMarketPrice`
- **Google Play**: `https://play.google.com/store/apps/details?id=com.david_khant.MyanmarMarketPrice`
- **Developer**: Hein Htet Aung (hein99)
- **APK Version**: 3.0.1 (APKS bundle)
- **Framework**: React Native + Expo + Hermes engine v96
- **YouTube**: `https://www.youtube.com/@MyanmarMarketPrice`

## APK Acquisition
- **Source**: `https://apk.house/myanmar-market-price` (no Cloudflare)
- **Download URL extracted from page source**: Base64-decoded `b` parameter in `apk.house/go/?b=<base64>`
- **Direct URL**: `https://dlapk1101.apk.house/storage/19/016/417/1016417/split/356949/MMP.zip?s=<sig>&e=<expiry>`
- **APK size**: 56.94 MB (MMP-3.0.1.apk: 41.1 MB + config splits)

## Hermes Bytecode
- **Location**: `assets/index.android.bundle`
- **Format**: Hermes bytecode v96 (2,299,052 bytes)
- **Decompiler**: `hermes-dec` (`hbc-decompiler`)
- **Output**: 457,311 lines of decompiled JS

## Extracted API
- **Server**: `https://data-provider.getmmp.link/v1`
- **API Key**: `4f0b16e7b657302dfd92f3578cd263ae0c3fbc771d0eeca1b0143c8f26243ee9`
- **Auth Header**: `x-api-key`

### Endpoints
| Endpoint | Description |
|----------|-------------|
| `/v1/test-connection` | Health check (no auth required) |
| `/v1/currencies/latest-rates?isVisible=true` | All currency rates |
| `/v1/myanmar-gold/latest-rates?isVisible=true` | Gold prices |
| `/v1/petrol/latest-rates?region_id=` | Fuel prices |
| `/v1/server-condition` | Server status |
| `/v1/app-versions/current?platform=` | Version check |

### Sample Response (currencies)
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
  }]
}
```

The mid-rate = (buy + sell) / 2 = (4280 + 4380) / 2 = 4330 MMK/USD

## Decompilation Exact Matches
```
Line 381178: r4 = 'https://data-provider.getmmp.link/v1';    # API base URL
Line 381179: r1['baseURL'] = r4;
Line 381180: r4 = {};
Line 381181: r5 = '4f0b16e7b657302dfd92f3578cd263ae0c3fbc771d0eeca1b0143c8f26243ee9';   # API KEY
Line 381182: r4['x-api-key'] = r5;
Line 381183: r1['headers'] = r4;
```

## App Config (from `assets/app.config`)
- **Scheme**: `mmp`
- **AdMob App IDs**: `ca-app-pub-1402273671407316~4423045912` (Android), `ca-app-pub-1402273671407316~3361333342` (iOS)
- **EAS Project ID**: `2810d48c-4f58-443e-9026-4438bc039a7b`

## Proxied API Setup
A Python proxy was set up at `/root/mmk-rate-api.py` (systemd `mmk-rates-api` service on port 8899) that forwards requests to the MMP API with the key, exposing only safe endpoints to the frontend. Caddy reverse-proxies `/api/*` to `127.0.0.1:8899`.
