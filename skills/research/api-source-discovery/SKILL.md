---
name: api-source-discovery
description: >-
  Discover and extract API endpoints, data sources, Firebase configs, and
  hardcoded values from compiled applications (Android APK, iOS IPA, JS
  bundles, Hermes bytecode, web SPAs). Multi-layered approach: surface
  search → URL pattern guessing → APK extraction → bytecode analysis →
  endpoint probing.
triggers:
  - 'where does this data come from'
  - 'find the API endpoint for [app]'
  - 'extract the API key from [apk|ipa|bundle]'
  - 'what API does [app] use'
  - 'reverse engineer [app] API'
  - 'decompile [apk] to find server URLs'
  - 'find data source for [value]'
  - 'which API returns [value]'
  - 'source of [number|rate|price] in [app]'
---

# API Source Discovery

Systematic approach to discover API endpoints, keys, and data sources from compiled mobile apps and web applications.

## Workflow

### Phase 1: Surface Reconnaissance
Before decompiling anything, exhaust low-hanging fruit:

1. **Web Search**: Search for `"<app_name>" API` or `"<package_name>" firebase` or `"<developer_email>" api`
2. **GitHub Search**: Search for `"<app_name>" google-services.json` or `"<package>" firebase` or `site:github.com "<package_name>"`
3. **Google Play / App Store**: Install page
   - Extract `package_name` from Play Store URL (`?id=com.example.app`)
   - Check app description, privacy policy for data source hints
   - Screenshots may reveal API URLs / rate values
4. **Developer Accounts**: Search developer name, email, GitHub username for other projects

### Phase 2: URL / Firebase Guessing

```bash
# Firebase Realtime DB patterns
for url in \
  "https://{project}.firebaseio.com/.json?shallow=true"; do
  curl -s -o /dev/null -w "HTTP %{http_code}" "$url"
done

# Common project IDs based on:
# - package name (com.example.app → example-app)
# - developer name (hein99 → hein99-mmp)
# - app name (myanmar-market-price)
# - key terms (mmp, mmprates, mmp-premium)
```

**Common subdomains to probe:**
- `api.{domain}`
- `{app}-api.herokuapp.com` / `.onrender.com` / `.railway.app`
- `{app}.vercel.app`
- `{project}.firebaseio.com`
- `{project}.cloudfunctions.net`
- `{app}.fly.dev`
- `{app}.cyclic.app`
- `{project}.supabase.co`

### Phase 3: APK Download

APK download sites are almost all behind Cloudflare. Strategies to bypass:

1. **Try `apk.house` — leads to `dlapk*.apk.house` CDN** (confirmed working)
   - Click through to download page → inspect HTML for base64 `b=` parameter
   - Decode: `echo "<base64>" | base64 -d` → reveals direct CDN URL
2. Try `apks.software` / `apk.house` (same network, no Cloudflare)
3. Avoid APKPure, APKCombo, APKMirror, APKBog — all behind Cloudflare challenges
4. For APKS format (Android App Bundle): download as ZIP, contains split APKs

```bash
# Direct CDN download pattern (apk.house):
# 1. Find <a href="go/?file_id=X&split_id=Y&b=BASE64"> in HTML
# 2. Decode BASE64 → CDN URL
# 3. Download with curl
curl -L -A "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36" \
  -o app.zip "https://dlapk{NNN}.apk.house/storage/{path}/split/{id}/APP.zip?params"
```

### Phase 4: APK Extraction & String Search

```bash
# APK is a ZIP — extract
unzip -l app.apk                    # List contents
unzip app.apk -d /tmp/apk_out       # Extract

# Search for API endpoints (most productive)
strings app.apk | grep -oP 'https?://[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}(/[a-zA-Z0-9./_-]*)?' | \
  grep -v 'google\|facebook\|android\|github\|w3\.org\|schemas\|cdn\|jquery\|gstatic\|font' | \
  sort -u

# Search for specific values
strings app.apk | grep -i "4330\|4200\|4300"

# Search for Firebase / API config
strings app.apk | grep -i "firebase\|firebaseio\|googleapis\|heroku\|onrender"
```

### Phase 5: Hermes Bytecode Handling

React Native apps using Hermes engine compile JS to `.hbc` bytecode. `strings` works but misses obfuscated/encoded values.

**Detection:**
```bash
file assets/index.android.bundle
# → "Hermes JavaScript bytecode, version XX"
```

**Options for analysis:**
1. `strings -n 6 bundle.hbc | grep ...` — partial but still catches route names, error messages, API paths
2. Use `hbdeopt` (Hermes Bytecode Decompiler) for deep analysis
3. Focus on what `strings` DOES reveal — API paths, route names, endpoints are usually readable

### Phase 6: API Probing

Once endpoints are discovered, probe them:

```bash
# Test connection (if available)
curl -s "https://api.example.com/v1/test-connection"

# Check if auth is required
curl -s "https://api.example.com/v1/currencies/latest-rates"
# → {"error":"Access denied. No API key provided."} = auth required

# Common auth methods to try:
# - x-api-key header
# - Authorization: Bearer
# - apiKey query parameter
```

## File Discovery Patterns

Look for these files in extracted APKs:

| File | What it reveals |
|------|----------------|
| `assets/index.android.bundle` | JS bundle (Hermes bytecode or plain JS) |
| `res/values/strings.xml` | String resources, API URLs |
| `AndroidManifest.xml` | Permissions, API URLs (binary — use `strings`) |
| `google-services.json` | Firebase project ID, API keys |
| `*.properties` | Config values |

## Key Patterns to Search

When probing a new app, search for these patterns in extracted files:

- **Domains**: `getmmp.link`, `condition-teller`, `api.`, `-api.`
- **Endpoints**: `/v1/`, `/v2/`, `/latest-rates`, `/test-connection`, `/server-condition`
- **Route paths**: `/(tabs)/currency/`, `/(tabs)/gold/`, `/(tabs)/petrol/`
- **App version**: `app-versions/current`, `app-versions/latest`
- **Auth**: `x-api-key`, `Authorization`, `Bearer`, `token`
- **Firebase**: `.firebaseio.com`, `.cloudfunctions.net`

## Pitfalls

- **Hermes bytecode**: `strings` gives incomplete results — encoded/obfuscated values won't appear
- **Cloudflare on APK sites**: Most download sites use Cloudflare challenges. The `apk.house` / `apks.software` network works without Cloudflare
- **APKS format**: Android App Bundle downloads as ZIP with split APKs inside — extract the base APK, not the config split APKs
- **React Native string concatenation**: API URLs may be built from parts at runtime, making static search miss them
- **Rate limiting**: Probing APIs aggressively may get your IP blocked
- **Dynamic API keys**: Some apps fetch keys at runtime from a key server — these can't be extracted from the APK

## Verification

When you find a candidate API:
1. Test with `curl -sI` for HTTP status
2. Test connection endpoint if available
3. Document what auth is needed (none / key / bearer)
4. Probe known endpoints (`/v1/currencies`, `/v1/rates`, `/health`, `/status`)
