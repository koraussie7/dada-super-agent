---
name: mobile-app-api-extraction
description: Reverse-engineer Android APKs to find API endpoints, API keys, auth tokens, and backend URLs. Covers DEX (jadx) and Hermes bytecode (hermes-dec) decompilation, APK download strategies, and key extraction.
---

# Mobile App API Extraction

Reverse-engineer Android APKs to discover hidden API endpoints, API keys, auth tokens, Firebase configs, and backend service URLs. Covers the full pipeline from APK acquisition to secret extraction.

## Trigger Conditions

- User asks where an app gets its data from (API source)
- Need to find API keys, tokens, or backend URLs from a mobile app
- User wants to integrate with an app's private/undocumented API
- "이 앱의 API 주소를 찾아줘" / "Find the API endpoint from this app"
- "앱에 있는 정보야 방법을 찾아봐" — data lives inside the app, need to extract it

## Strategy

The app's binary is the **source of truth**. Don't guess endpoints — extract them from the compiled code. Two layers to decompile:

1. **DEX bytecode** (Java/Kotlin native code) — use `jadx`
2. **Hermes bytecode** (React Native/Expo JS bundles) — use `hermes-dec`

## Pipeline

### 1. APK Acquisition

Get the APK from download sites. Many use Cloudflare — use browser (handles challenges) or find non-Cloudflare mirrors:

```bash
# Direct download with curl when you have a real CDN URL
curl -L -A "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36" \
  -o /tmp/app.apk -e "https://referer.site" "https://direct-download-url"
```

**Mirrors to try** (rotate if blocked): APKPure, APKCombo, APKBog, apks.software, apk.house

**Browser fallback**: Navigate to the download page, click through, extract the final CDN URL from the page source (look for base64-encoded `b=` parameters in links).

### 2. APK Extraction

```bash
# APK is a ZIP. For .apks bundles, extract the base APK first:
unzip -o /tmp/app.apks "base.apk" -d /tmp/apk_out/
```

### 3. DEX Decompilation with jadx

```bash
# Install
curl -sL "https://github.com/skylot/jadx/releases/download/v1.5.1/jadx-1.5.1.zip" -o /tmp/jadx.zip
unzip -qo /tmp/jadx.zip -d /opt/jadx && chmod +x /opt/jadx/bin/jadx

# Decompile
/opt/jadx/bin/jadx -d /tmp/jadx_output /tmp/app.apk

# Search for URLs and keys
grep -r "https\?://" /tmp/jadx_output/ --include="*.java" | grep -v "google\|android\|w3" | sort -u
grep -r "apiKey\|API_KEY\|x-api-key\|authorization\|bearer\|getmmp" /tmp/jadx_output/ --include="*.java"
```

**Note**: jadx is slow on large APKs (14,000+ classes). Target searches to the app's own package namespace.

### 4. Hermes Bytecode Decompilation

React Native/Expo apps bundle JS as Hermes bytecode (`.hbc` or `assets/index.android.bundle`). Check with `file`:

```bash
# Install hermes-dec
git clone --depth 1 https://github.com/P1sec/hermes-dec.git /tmp/hermes-dec
cd /tmp/hermes-dec && pip install --break-system-packages -e .

# Decompile
hbc-decompiler assets/index.android.bundle /tmp/decompiled.js
```

### 5. API Key Extraction

In decompiled JS, search for the pattern where `baseURL` is assigned and `x-api-key` header follows:

```bash
grep -n "baseURL\|x-api-key\|apiKey\|api_key" /tmp/decompiled.js | head -20
```

The key usually appears as a literal string on the line near the header assignment:

```javascript
r4 = 'https://data-provider.getmmp.link/v1';   // baseURL
r5 = '4f0b16e7...secret';                       // THE API KEY
r4['x-api-key'] = r5;                           // header assignment
```

**Other search targets**: Firebase Realtime DB URLs (`*.firebaseio.com`), Expo app config (`assets/app.config`), hardcoded tokens, UUID patterns.

### 6. Verification

```bash
curl -s -H "x-api-key: <KEY>" "https://api-server.com/v1/test-connection"
curl -s -H "x-api-key: <KEY>" "https://api-server.com/v1/currencies/latest-rates?isVisible=true"
```

## Pitfalls

- **Cloudflare on APK sites** — browser needed; curl + basic headers won't bypass
- **Hermes version mismatch** — `hermes-dec` supports v96+; older/newer may need different tools
- **Obfuscated keys** — some apps encode keys (base64, XOR, split vars). Search for decode/decrypt near the API call
- **API key expiry** — verify immediately; keys may rotate
- **jadx is slow** — expect 2+ minutes for large APKs
- **Check file type first** — plain JS bundles need no decompiler; Hermes does

## Verification

- [ ] Connection test returns 200 (not "Access denied")
- [ ] Can fetch real data (not 403/401)
- [ ] Data matches what the app displays
