---
name: apk-reverse-engineering
category: software-development
description: Analyze Android APK/APKS files — download, extract, decompile, find API endpoints, API keys, and backend URLs. Covers React Native (Hermes bytecode) and native Android apps.
triggers:
  - Find API endpoint / backend URL from an Android app
  - Extract API key from an APK
  - Reverse-engineer app's data source
  - Download APK from third-party mirrors
  - Decompile Hermes bytecode or DEX files
---

# APK Reverse Engineering

## Getting the APK

### APK Download Sources (working without Cloudflare bypass)

| Source | Format | Notes |
|--------|--------|-------|
| `apk.house` | APK / APKS | Download URL in base64 `b=` param from HTML. Decode with `base64 -d`. |
| `apks.software` | APK / APKS | Same network as apk.house. Download URL in `data-src="/ajax/box.php?type=dwn"`. |
| `apkbog.com` | APK | Sometimes works. Has consent banner overlay. |
| `myanmar-market-price.apks.software` | APKS | Specific mirror for MMP app. |

### Download Strategy

1. Navigate to the download page in browser (these sites have aggressive ad scripts — browser tool handles them better than curl)
2. Accept consent banners if present
3. Click the "Download" / "Start Download" button
4. Use browser console to find the actual download URL:
   ```javascript
   document.querySelector('a[href*=".apk"]')?.href
   ```
5. Or extract from HTML: search for base64 `b=` parameter and decode it
6. Once you have the direct URL, download with curl (much faster than browser):
   ```bash
   curl -L -o app.apk "https://dlapk*.apk.house/storage/.../app.zip"
   ```

### APK is Usually a ZIP

Standard `.apk` files are ZIP archives. Unzip directly:
```bash
unzip -l app.apk
unzip -o app.apk "classes*.dex" -d /tmp/dex/
```

### APKS (Android App Bundle)

APKS = ZIP of split APKs. Extract and then work with the base `.apk`:
```bash
unzip app.zip -d extracted/
# Find the base APK (largest):
find extracted/ -name "*.apk" -type f
# Usually named MMP-<version>.apk or base.apk
```

## Extracting Information

### Step 1: Quick strings scan on the raw APK
```bash
strings app.apk | grep -i "firebase\|api\|\.com\|\.io\|heroku\|onrender\|vercel\|railway" | sort -u | head -50
```

### Step 2: Extract DEX (Java/Kotlin) classes
```bash
unzip -o app.apk "classes*.dex" -d /tmp/dex/
strings /tmp/dex/classes.dex | grep -i "api_key\|apikey\|api-key\|token\|secret\|endpoint\|baseUrl" | sort -u | head -30
```

### Step 3: Extract resources
```bash
find extracted/ -name "*.xml" -type f | head -20
# Check AndroidManifest.xml for metadata, permissions, API keys
```

### Step 4: Find and examine the JS bundle (React Native apps)

Hermes engine (pre-compiled bytecode):
- File: `assets/index.android.bundle`
- Magic bytes: `c61f bc03` ⇒ Hermes bytecode
- Identified by `file` command: "Hermes JavaScript bytecode, version X"
- `strings` still extracts SOME readable strings but not all
- Key data (endpoints, API URLs) IS extractable — try `strings -n 6`
- API keys in Hermes v96 are **NOT** easily extractable with `strings`

Plain JS bundle:
- File: `assets/index.android.bundle` (starts with `__d` or `require`)
- Readable directly with `cat` or `grep`

### Common patterns to search

API endpoints:
```bash
strings bundle | grep -oP 'https?://[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}(/[a-zA-Z0-9./_-]*)?' | sort -u
```

API keys (React Native/Expo apps):
```bash
strings bundle | grep -E "^[a-zA-Z0-9+/=]{20,}$" | head -20
# Also search in DEX for hardcoded config strings
```

## Known Limits

- **Hermes bytecode v96**: Compiled JavaScript. `strings` works partially (React Native error messages, function names, some string constants). API keys may be encoded/obfuscated and require a full Hermes decompiler (`hbdeopt`, `hbc-decompiler`, `hbc2js`).
- **Cloudflare**: Most APK mirror sites (APKPure, APKCombo, APKMirror, APKSupport) are behind Cloudflare and block programmatic access without residential proxies.
- **Firebase Realtime Database**: App may use Firebase but database URLs return 404 unless you know the exact project ID.

### Step 5: Hermes Bytecode Decompilation (Full JS Recovery)

When `strings` on the bytecode doesn't reveal API keys (common with Hermes v96+):

**Install `hermes-dec` (proven working with v96):**
```bash
git clone --depth 1 https://github.com/P1sec/hermes-dec.git
cd hermes-dec
pip install --break-system-packages -e .
```

**Install `jadx` (Java decompiler for DEX files):**
```bash
curl -sL "https://github.com/skylot/jadx/releases/download/v1.5.1/jadx-1.5.1.zip" -o jadx.zip
unzip -q jadx.zip -d /opt/jadx
chmod +x /opt/jadx/bin/jadx
```

**Decompile the bytecode to JavaScript:**
```bash
hbc-decompiler assets/index.android.bundle decompiled.js
```

**Extract API endpoints and keys from decompiled JS:**
```bash
# Find API base URLs
grep -n "baseURL\|baseUrl" decompiled.js | grep -v "node_modules\|font" | head -20

# Find API keys
grep -n "x-api-key\|apiKey\|API_KEY" decompiled.js | head -20

# The decompiled output uses numbered registers (r0, r1, r2...)
# Look for this pattern:
#   r4 = 'https://api.server.com/v1';          ← API base URL
#   r1['baseURL'] = r4;
#   r5 = 'abcdef1234567890...';                 ← API KEY (hex string)
#   r4 = {};
#   r4['x-api-key'] = r5;
#   r1['headers'] = r4;

# Read 5 lines before/after the x-api-key match to get the actual key value
# e.g. read_file(path='decompiled.js', offset=N-3, limit=8)
```

**Decompile Java/DEX with jadx:**
```bash
jadx -d /tmp/jadx_output app.apk
grep -r "apiKey\|api_key\|token\|secret\|baseUrl" /tmp/jadx_output/ --include="*.java" -l 2>/dev/null
```

## Step 6: Test discovered API endpoints

```bash
# Test connectivity
curl -s "https://discovered-api.example.com/v1/test-connection"

# With API key:
curl -s -H "x-api-key: THE_KEY" "https://discovered-api.example.com/v1/endpoint"

# Try alternative header names if x-api-key doesn't work:
curl -s -H "Authorization: Bearer THE_KEY" ...
curl -s -H "api_key: THE_KEY" ...
```

## Pitfalls

- **APK download sites** use aggressive bot detection and ad overlays. Browser tool works better than curl for the initial page.
- **APKS vs APK**: Always check if the download is an APKS bundle (ZIP containing split APKs) — extract and use the base .apk.
- **Hermes bytecode version matters**: Different versions have different string table layouts. v96 works with `P1sec/hermes-dec`.
- **Obfuscated keys**: May be split across variables, XOR-encoded, or derived at runtime. Search for concatenation patterns.
- **jadx is slow** on large APKs (14K+ classes). Target specific file patterns rather than waiting for full decompilation.
- **Strings alone won't extract Hermes bytecode data**: A proper decompiler (`hermes-dec`) is required for complete string recovery.
- **Check both DEX and JS**: API keys can live in either layer.
