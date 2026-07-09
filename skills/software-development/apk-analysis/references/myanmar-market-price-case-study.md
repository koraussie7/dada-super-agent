# MMP (Myanmar Market Price) — APK Analysis Case Study

## App Details
- **Package**: `com.david_khant.MyanmarMarketPrice`
- **Google Play**: `https://play.google.com/store/apps/details?id=com.david_khant.MyanmarMarketPrice`
- **Developer**: Hein Htet Aung (hein99 on GitHub)
- **GitHub (private)**: `hein99/mmp-premium-v1` — backend server
- **Website**: `https://myanmarmarketprice.com` (static HTML landing page)
- **APK version**: 3.0.1 (Hermes bytecode v96)
- **Framework**: React Native Expo

## API Structure

### Base URL
```
https://data-provider.getmmp.link/v1
```

### Authentication
Header: `x-api-key: 4f0b...`

### Endpoints discovered

| Endpoint | Purpose | Auth |
|----------|---------|:----:|
| `GET /v1/test-connection` | Health check | No |
| `GET /v1/currencies/latest-rates?isVisible=true` | All currency rates | Yes |
| `GET /v1/myanmar-gold/latest-rates?isVisible=true` | Gold prices | Yes |
| `GET /v1/myanmar-gold/rates?myanmarGoldId=` | Gold by ID | Yes |
| `GET /v1/petrol/latest-rates?region_id=` | Fuel prices | Yes |
| `GET /v1/server-condition` | Server status | Yes |
| `GET /v1/app-versions/current?platform=` | Version check | Yes |
| `GET /v1/app-versions/latest?platform=` | Latest version | Yes |

### Currency Data Format
```json
{
  "latestRates": [{
    "id": 1,
    "currencyId": 1,
    "currencyRateHistoryId": 29717,
    "buyRate": "4280",
    "buyRateChange": "0",
    "sellRate": "4380",
    "sellRateChange": "0",
    "updatedAt": "2026-07-07T02:39:34.906Z",
    "currency": {
      "code": "USD",
      "name": "United States Dollar",
      "symbol": "$",
      "isVisible": true
    }
  }]
}
```

### Key Finding
4,330 MMK/USD = (buyRate 4,280 + sellRate 4,380) / 2 = mid-rate

## Alternative API Base
`condition-teller.getmmp.link/v1` also responds but `data-provider.getmmp.link/v1` is the actual one used in the app.

## App Build Config
From `assets/app.config`:
- Expo SDK managed workflow
- Shows AdMob ads (ca-app-pub-1402273671407316~4423045912)
- YouTube channel: @MyanmarMarketPrice
