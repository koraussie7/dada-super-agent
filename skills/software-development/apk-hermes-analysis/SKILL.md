---
title: APK Hermes Analysis
name: apk-hermes-analysis
description: Extract API keys, endpoints, and secrets from React Native APKs compiled with Hermes bytecode. Covers APK acquisition, decompilation with jadx, Hermes bytecode decompilation (v96+), and key extraction from decompiled JS.
trigger_types:
  - apk
  - hermes
  - react-native
  - bytecode
  - mobile-app
  - reverse-engineering
category: software-development
---

# APK Hermes Analysis — Extract API Keys from React Native Apps

Systematic workflow for reverse-engineering a React Native APK that uses Hermes bytecode (`.hbc`) to extract hardcoded API endpoints, API keys, tokens, and other configuration secrets.

> **Use case**: A mobile app has server-side data (exchange rates, prices, etc.) behind an API. You need the endpoint URL and API key to access it programmatically from your own service.

## Prerequisites

- `jadx` — Java/Android decompiler (`/opt/jadx/bin/jadx`)
- `hermes-dec` — Python Hermes bytecode decompiler (`pip install hermes-dec`)
- `unzip`, `curl`, `strings`

## Workflow

### 1. Acquire the APK

APK download sites are almost all behind Cloudflare. Strategy:

| Site | Cloudflare | Strategy |
|------|:----------:|----------|
| `apk.house` | ❌ | **Best option** — no CF. Extract download URL from page source |
| `apks.software` | ❌ | Mirror of apk.house |
| `apkbog.com` | ✅ | Use browser or bypass |
| `apkpure.com` | ✅ | Use browser or bypass |

**Preferred method**: Use `apk.house` or `apks.software` (same network, no Cloudflare):

1. Visit `https://apk.house/<app-name>` in browser  
2. Click the app listing → download page loads  
3. The page source contains a base64-encoded download URL:  
   `apk.house/go/?file_id=...&split_id=...&b=<base64>`  
4. Decode the `b` parameter: `echo "<base64>" | base64 -d`  
   → yields a direct download URL like `https://dlapk1101.apk.house/storage/.../MMP.zip`  
5. Download directly: `curl -L -A "Mozilla/5.0 ..." -o app.apks "<url>"`

### 2. Extract APK Contents

```bash
# If APKS bundle (split APK zip)
unzip app.apks -d apk_extracted/
find apk_extracted/ -name "*.apk" -type f

# Unzip the main APK
unzip -o main.apk -d apk_content/
```

Key files to find:
- `assets/index.android.bundle` — **Hermes bytecode** (the JS bundle)
- `classes*.dex` — Java/Kotlin bytecode

### 3. Check for Hermes Bytecode

```bash
file assets/index.android.bundle
# → "Hermes JavaScript bytecode, version 96"
```

### 4. Decompile Java Code with jadx

```bash
# Install jadx (pre-built binary)
cd /opt
wget https://github.com/skylot/jadx/releases/download/v1.5.1/jadx-1.5.1.zip
unzip jadx-1.5.1.zip -d jadx && chmod +x jadx/bin/jadx

# Decompile full APK (14,000+ classes typical)
/opt/jadx/bin/jadx -d /tmp/jadx_output /tmp/apk.apk

# Search for API-related strings
grep -r "apiKey\|x-api-key\|baseURL" /tmp/jadx_output/ --include="*.java"
```

> Note: For React Native apps, the API key is rarely in Java code — it's in Hermes bytecode. But jadx finds AdMob IDs, Firebase configs, and other embedded values.

### 5. Check App Config (Expo Apps)

```bash
cat apk_content/assets/app.config
```

Contains: app name/version, Expo plugins, AdMob App IDs (`ca-app-pub-...`), EAS project ID.  
The API key is NOT here — it's compiled into the Hermes bytecode from `.env` variables.

### 6. Decompile Hermes Bytecode

#### 6a. Install hermes-dec

```bash
git clone --depth 1 https://github.com/P1sec/hermes-dec.git
cd hermes-dec && pip install -e . --break-system-packages
```

Three CLI tools: `hbc-file-parser`, `hbc-disassembler`, `hbc-decompiler`.

#### 6b. Decompile to JavaScript

```bash
hbc-decompiler assets/index.android.bundle /tmp/decompiled.js
```

Produces a **very large file** (300k–600k lines) of decompiled JS in switch-statement control-flow graph form.

#### 6c. Search for API Endpoints and Keys

```bash
# Find API base URLs
grep -n "https\?://[a-zA-Z0-9.-]*\.[a-zA-Z]\{2,\}/v[0-9]" /tmp/decompiled.js | head -20

# Find API key header setup
grep -n "x-api-key\|apiKey\|Authorization\|Bearer" /tmp/decompiled.js | head -20
```

**Key pattern** in decompiled output:
```
Line XXX:  r4 = 'https://data-provider.example.com/v1';   # API base URL
Line YYY:  r1['baseURL'] = r4;                               # Set axios baseURL
Line ZZZ:  r5 = 'abc123def456...';                           # API KEY (the line before header)
Line WWW:  r4['x-api-key'] = r5;                              # Set header
Line VVV:  r1['headers'] = r4;
```

Read 10–20 lines before/after the `x-api-key` match in context to find the actual key value.

### 7. Test the Extracted API

```bash
curl -s -H "x-api-key: <extracted-key>" "<api-url>/test-connection"
curl -s -H "x-api-key: <extracted-key>" "<api-url>/v1/currencies/latest-rates"
```

### 8. Proxy the API (Production)

Never expose the extracted API key client-side. Create a backend proxy:

```python
# Simple Python proxy server pattern
API_BASE = "https://api.example.com/v1"
API_KEY = "extracted..."
# Forward requests silently with the key attached
```

## Pitfalls

- **Hermes bytecode version**: `hermes-dec` supports v96 (current standard). Newer versions may fail — check the project for updates.
- **Cloudflare on APK sites**: Almost all APK mirrors use Cloudflare. `apk.house` / `apks.software` is the only reliable non-CF source found; download speeds may be slow.
- **APKS vs APK**: Modern Android App Bundles are split APK ZIPs. Extract the base APK from the bundle first.
- **Huge decompiled output**: A 2.3 MB Hermes bundle → ~460k lines JS. Always use `grep` with specific patterns; never read the full file.
- **Obfuscated keys**: Some apps use string concatenation or character encoding. Search for `charCodeAt`, `split`, `join`, base64 patterns if key isn't found as plaintext.
- **No hardcoded key**: If the app uses OAuth2 or user-authenticated tokens, the key isn't in the APK. You'd need to proxy actual device traffic.

## Related

- For Flutter apps: use `blutter` or `reFlutter` instead
- Extracted API keys may have rate limits tied to the app — use responsibly
