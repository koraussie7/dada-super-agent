---
name: apk-analysis
description: Analyze Android APKs to extract API endpoints, credentials, and data sources — especially React Native/Expo apps with Hermes bytecode. Covers APK acquisition, structure exploration, bytecode decompilation (DEX + Hermes), and credential extraction.
triggers:
  - APK download and analysis
  - Hermes bytecode decompilation
  - React Native API extraction
  - find API endpoint from app
  - extract API key from mobile app
  - reverse engineer Android app
---

# APK Analysis — API Extraction Pipeline

Use when the user wants to find API endpoints, API keys, or data sources inside an Android app (APK). This skill covers the full pipeline from APK acquisition to credential extraction.

## 1. APK Acquisition

### Package name
Get from Google Play URL: `https://play.google.com/store/apps/details?id=<package_name>`

### Download APK
APK download sites are heavily Cloudflare-protected. Try these strategies, in order:

1. **apk.house** — works best. Navigate to `https://apk.house/<app-name>`, click "Download free", extract the base64 download URL from page source: `grep -oP 'b=[A-Za-z0-9+/=]+' page.html | head -1 | cut -d= -f2- | base64 -d`, then download the decoded URL with curl.
2. **apks.software** — same pattern as apk.house (identical site network).
3. **apkbog.com** — click download, accept consent popup first, then click again.
4. **APKPure/APKCombo/APKSupport** — Cloudflare-protected, avoid.

If the file is `.apks` (Android App Bundle), it's a ZIP containing split APKs. Extract with `unzip`, then decompile the base APK inside.

## 2. APK Structure Exploration

```bash
unzip -l app.apk | head -30                    # List contents
unzip -o app.apk -d /tmp/apk_content/          # Extract
file /tmp/apk_content/assets/index.android.bundle  # → "Hermes JavaScript bytecode, version X"
```

Key files:
- `assets/index.android.bundle` — Hermes bytecode (React Native/Expo app)
- `assets/app.config` — Expo JSON config (app name, version, plugin IDs)
- `classes.dex` / `classes2.dex` — Java/Kotlin bytecode
- `res/values/strings.xml` — string resources

## 3. Quick String Search (first pass)

```bash
strings app.apk | grep -i "firebaseio\|\.link\|api\.\|heroku\|render\|apiKey\|https://[a-z]" | sort -u
```

This often reveals API domains, Firebase URLs, and key patterns. For React Native apps, the Hermes bytecode won't show readable strings for API keys — decompilation is needed.

## 4. Hermes Bytecode Decompilation

### Install hermes-dec
```bash
git clone --depth 1 https://github.com/P1sec/hermes-dec.git
cd hermes-dec && pip install --break-system-packages -e .
```

### Decompile
```bash
hbc-decompiler assets/index.android.bundle /tmp/decompiled.js
# Outputs 100K-500K lines of JS code
```

### Search for credentials
```bash
grep -n "baseURL\|x-api-key\|apiKey\|bearer\|token" /tmp/decompiled.js | head -10
```

The API key is assigned to `x-api-key` header like:
```javascript
r5 = '4f0b...';    // ← the literal API key
r4['x-api-key'] = r5;
```

The `baseURL` is found nearby:
```javascript
r4 = 'https://data-provider.example.com/v1';
r1['baseURL'] = r4;
```

Read context with: `sed -n 'LINENUM-10,LINENUM+10p' /tmp/decompiled.js`

## 5. DEX Decompilation (jadx)

```bash
# One-time install
curl -sL "https://github.com/skylot/jadx/releases/download/v1.5.1/jadx-1.5.1.zip" -o jadx.zip
unzip -qo jadx.zip -d /opt/jadx && chmod +x /opt/jadx/bin/jadx

# Decompile (takes 30-90s for typical APK)
/opt/jadx/bin/jadx -d /tmp/jadx_output app.apk

# Search
grep -r "apiKey\|API_KEY\|x-api-key\|getmmp\|token" /tmp/jadx_output/ --include="*.java" -l
```

Note: jadx is useful for finding Google Ads IDs, Firebase project IDs, and build config, but the actual API credentials for React Native apps are in Hermes bytecode — not Java.

## 6. Building a Proxy API Server

```python
import json, urllib.request, ssl, http.server

API_BASE = "https://data-provider.getmmp.link/v1"
API_KEY="extr...ndef fetch_data():
    ctx = ssl._create_unverified_context()
    req = urllib.request.Request(
        f"{API_BASE}/currencies/latest-rates?isVisible=true",
        headers={"x-api-key": API_KEY, "User-Agent": "Proxy/1.0"}
    )
    with urllib.request.urlopen(req, context=ctx, timeout=15) as resp:
        return json.loads(resp.read())
```

Run as systemd service behind Caddy reverse_proxy.

## 7. Verification

```bash
curl -s -H "x-api-key: <key>" "https://<domain>/v1/test-connection"
# → {"message":"Connection is OK!"}
```

## Pitfalls

- **Hermes bytecode version**: `hermes-dec` works with v96. Newer bytecode may need updated versions of the tool.
- **APKS ≠ APK**: An `.apks` file is a ZIP containing split APKs. Handle accordingly.
- **Cloudflare on APK sites**: apkpure.com, apkcombo.com, apk.support are blocked by Cloudflare. Use apk.house or apks.software instead.
- **API keys in Hermes not `strings`-visible**: They're bytecode-encoded. Only full decompilation reveals them.
- **jadx is slow**: For large APKs (14K+ classes), it takes 60-120s. Use it strategically — string search first, decompile only if needed.
- **Domains may differ**: The app may use `condition-teller.`, `data-provider.`, or other subdomains for different API functions. Test all found domains.
