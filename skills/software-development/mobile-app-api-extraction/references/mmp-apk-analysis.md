# MMP APK Reverse Engineering Walkthrough

This reference documents the specific technique used to extract the Myanmar Market Price (MMP) app API key from Hermes bytecode v96.

## APK Source

- Package: `com.david_khant.MyanmarMarketPrice`
- Version: 3.0.1 (latest on Google Play)
- Size: 56.9 MB (APKS bundle: MMP-3.0.1.apk + config splits)
- Engine: Hermes v96 (React Native Expo)

## Download Strategy

APK download sites (APKPure, APKCombo, APKBog) are behind Cloudflare. The working approach:

1. Visit `apk.house/myanmar-market-price` in browser
2. Click through to the download page
3. Extract the base64-encoded `b=` parameter from the page source HTML
4. Decode it: `echo "base64..." | base64 -d` → reveals a direct CDN URL like:
   `https://dlapk1101.apk.house/storage/19/016/417/1016417/split/356949/MMP.zip?s=...&e=...`
5. Download with curl using proper User-Agent and Referer headers

## Hermes Bytecode Structure

```
index.android.bundle (2.3 MB)
  → Hermes JavaScript bytecode, version 96
  → Header: Magic 0x03BC1FC6, Version 521733057
  → String table embedded in bytecode (not separately indexed)
  → Decompiled output: 457,311 lines of JS
```

## hermes-dec Toolchain

Tools installed at `/usr/local/bin/`:
- `hbc-file-parser` — parse bytecode header/metadata
- `hbc-disassembler` — show bytecode instructions with string references
- `hbc-decompiler` — decompile to JS (the main tool)

Basic usage:
```bash
hbc-decompiler assets/index.android.bundle /tmp/decompiled.js
```

## API Extraction Result

Found at lines ~381178-381182 of decompiled JS:

```javascript
r4 = 'https://data-provider.getmmp.link/v1';        // Base URL
r1['baseURL'] = r4;                                    // Set on axios config
r5 = '4f0b16e7b657302dfd92f3578cd263ae0c3fbc771d0eeca1b0143c8f26243ee9';  // API Key
r4['x-api-key'] = r5;                                  // Set as header
r1['headers'] = r4;                                    // Attach headers to config
```

## API Endpoints Discovered

| Endpoint | Description | Auth |
|----------|-------------|:----:|
| `/v1/test-connection` | Health check | No |
| `/v1/currencies/latest-rates?isVisible=true` | Exchange rates (38 currencies) | API Key |
| `/v1/myanmar-gold/latest-rates?isVisible=true` | Gold prices | API Key |
| `/v1/petrol/latest-rates?region_id=` | Fuel prices | API Key |
| `/v1/server-condition` | Server status | API Key |
| `/v1/app-versions/current?platform=` | Version check | API Key |

## The 4330 Mid-Rate

The 4,330 MMK/USD mid-rate is calculated from the API's buy/sell rates:

```
USD buy:  4,280 MMK
USD sell: 4,380 MMK
mid-rate: (4,280 + 4,380) / 2 = 4,330 MMK ✅
```

This is the **real mid-rate (실질중간값)** from the MMP app's official data provider.

## Notes

- The `app.config` file (Expo config) contained no API keys — only EAS project ID
- AndroidManifest.xml contained no API-related metadata
- The API key is stored ONLY in the Hermes bytecode JS bundle
- No native (Java/Kotlin) code references the data-provider API
- The server is hosted on a custom domain (`getmmp.link`), not Firebase
