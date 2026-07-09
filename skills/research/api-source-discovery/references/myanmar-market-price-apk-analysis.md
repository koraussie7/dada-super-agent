# MMP APK Analysis — Reference Case

## App
- **Name**: Myanmar Market Price (MMP)
- **Package**: `com.david_khant.MyanmarMarketPrice`
- **Developer**: Hein Htet Aung / hein99 (hein99 on GitHub)
- **Email**: myanmarmarketprice@gmail.com
- **Website**: https://myanmarmarketprice.com (hosted on Amazon S3 + CloudFront)
- **Version analyzed**: 3.0.1 (APK download: 56.9 MB APKS bundle → 41.1 MB base APK)

## Discovery Path

1. **User stated** 4,330 MMK/USD is the "실질중간값" from the MMP app
2. **Generated leads**: searched web, GitHub, Firebase URLs, common hosting providers
3. **APK download**: `apk.house` → found base64 `b=` parameter → decoded to CDN URL → downloaded with curl
4. **APK extraction**: ZIP format → extracted `MMP-3.0.1.apk`
5. **String search**: found `condition-teller.getmmp.link` + multiple API endpoints
6. **Hermes detection**: JS bundle is Hermes bytecode v96 (not plain text)

## API Server

```
Base: https://condition-teller.getmmp.link/v1
Test:  https://condition-teller.getmmp.link/v1/test-connection → {"message":"Connection is OK!"}
```

### Endpoints Found

| Endpoint | Purpose | Auth |
|----------|---------|:----:|
| `/test-connection` | Server health check | None |
| `/currencies/latest-rates?isVisible=true` | Currency exchange rates | API Key |
| `/myanmar-gold/latest-rates?isVisible=true` | Gold prices | API Key |
| `/myanmar-gold/rates?myanmarGoldId=` | Gold by ID | API Key |
| `/petrol/latest-rates?region_id=` | Fuel prices | API Key |
| `/server-condition` | Server status | API Key |
| `/app-versions/current?platform=` | App version check | API Key |
| `/app-versions/latest?platform=` | Latest version | API Key |
| `/app-versions/current-and-latest?platform=` | Version comparison | API Key |

### Auth
```
curl -s "https://condition-teller.getmmp.link/v1/currencies/latest-rates?isVisible=true"
→ {"error":"Access denied. No API key provided."}
```

API key is embedded in Hermes bytecode (not extractable via `strings` alone).

## App Architecture
- **Framework**: React Native + Expo
- **Engine**: Hermes (bytecode v96)
- **Navigation**: Expo Router with tabs (currency, gold, petrol, converter)
- **Tabs**: `/(tabs)/currency/`, `/(tabs)/gold/`, `/(tabs)/petrol/`, `/(tabs)/converter/`
- **Ads**: Google AdMob (test units detected)
- **State**: `goldConverter`, `CurrencyListHistory`, `WatchList`
- **Features**: Manage Watch List, custom tab bar, curve-bottom tab bar
- **YouTube**: @MyanmarMarketPrice

## 4330 Value
- **Not hardcoded** in the APK (not found in any string search)
- **Comes from API** — the `/v1/currencies/latest-rates` endpoint (requires API key)
- Value changes as the API updates rates
