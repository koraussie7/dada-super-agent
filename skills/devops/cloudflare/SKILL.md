---
name: cloudflare
description: Cloudflare DNS, SSL, caching, and CDN configuration — troubleshooting stale content, SSL mismatches, cache TTLs, API token usage, and origin configuration.
---

# Cloudflare

Diagnose and fix Cloudflare-related issues: stale cached pages, SSL handshake failures, DNS resolution problems, and API token management.

## When to Load

- User reports site showing old/blank content behind Cloudflare
- SSL/TLS errors, mixed content, or "too many redirects"
- DNS records not resolving as expected
- Need to purge cache, check zone settings, or use Cloudflare API

## MULTI-SERVER ARCHITECTURE: Always Verify Origin IP First

**CRITICAL PITFALL**: When you have multiple servers (e.g., dev server + production server), Cloudflare's DNS A/AAAA record points to a specific origin IP. If you're working on the wrong server, NO changes will be visible through Cloudflare.

### How to Verify

```bash
# 1. Check Cloudflare's trace to see your visitor IP matches
curl -s https://yourdomain.com/cdn-cgi/trace

# 2. Identify your current server's IP
curl -s ifconfig.me

# 3. Check all known server IPs in the infrastructure
# Common pattern: dev server (225) vs production (VPS3)

# 4. Test your changes directly (bypassing Cloudflare)
curl -s http://YOUR_SERVER_IP/page -H "Host: yourdomain.com"

# 5. Compare Cloudflare's response vs direct IP response
curl -s https://yourdomain.com/page | head -c 200
curl -s http://YOUR_SERVER_IP/page -H "Host: yourdomain.com" | head -c 200

# If they differ, Cloudflare is NOT hitting your server → check DNS origin
```

### Diagnosis Flow

```
User says "same as before" / "still broken"
  ↓
Check /cdn-cgi/trace → get visitor IP
  ↓
Compare with server IPs you know about
  ↓
Test directly via server:80 with Host header
  ↓
Test via Cloudflare
  ↓
DIFFERENT responses? → Check Cloudflare DNS A record origin IP
  ↓
You're fixing the WRONG SERVER → redirect DNS or fix the origin server
```

### What to Do When on Wrong Server

| Option | Method | Requirement |
|--------|--------|-------------|
| Update DNS A record | Cloudflare API | `#dns_records:edit` token permission |
| Copy files to origin | SSH/SCP | SSH access to origin server |
| Ask user to update DNS | Tell them exact A record change | User has Cloudflare dashboard access |

### Common Multi-Server Setups

- **VPS3 (15.204.211.233)** = Production origin (Cloudflare DNS points here)
- **225 Server (185.55.243.225)** = Dev/working server (no DNS pointing here)
- **110 Server (185.55.240.110)** = Database/microservices

## Debugging Strategy: Layer Elimination

When a user says "same" / "still broken" repeatedly, systematically eliminate layers:

1. **Cloudflare cache** → Purge everything + check `cf-cache-status` header
2. **Cloudflare SSL mode** → Match to origin capability (Flexible if no origin SSL)
3. **Browser cache TTL** → Check `browser_cache_ttl` setting (default 14400s = 4h)
4. **Dev Mode** → Temporarily bypass ALL Cloudflare cache (3 hours)
5. **Browser-side cache** → User clears site data, hard refresh, or incognito
6. **Intermediate proxies** → Remove nginx/etc. and serve directly from Caddy
7. **Origin content** → Verify with `curl` directly on origin, bypassing Cloudflare

Each layer can independently serve stale content. Fix top → bottom.

## User Communication During Debugging

- One-word responses ("same", "same as before") = **still broken, keep digging**
- "Delete/remove X" = decisive action preference, don't suggest workarounds
- "Think 10 times like openmythos" = wants deep root-cause analysis
- Show screenshots of YOUR browser to compare with what user sees
- After fixing, update user's browser test (clear cache → hard refresh)
- **"I am telling website structure not contents"** = User communicates in architecture/structure terms. When they show a site, it's about infrastructure layers (DNS → proxy → Caddy → nginx → files), not visible HTML content. Interpret all "same" / "still broken" feedback as structural misalignment first — check server topology, DNS origin IP, port routing, before assuming it's a cache/content issue.

## Common Pitfalls

### 1. Stale Page Despite Purge

**Scenario**: You change content on the origin, purge Cloudflare cache, but the user's browser still shows the old page.

**Root causes** (in order of likelihood):
1. **Browser cache TTL** — Cloudflare's `browser_cache_ttl` setting tells browsers how long to cache. Default is **14400 seconds (4 hours)**. The browser won't even request a fresh copy until the TTL expires. → Set to `0` via API or Dashboard.
2. **Local browser cache** — Even with correct headers, the user's browser may have a cached copy. → User must clear site data (`chrome://settings/siteData`) or hard refresh (`Ctrl+Shift+R`).
3. **Service Worker** — If the old site registered a SW, it can intercept requests and serve cached content. → Unregister via `chrome://serviceworker-internals/`.

**Fix sequence**:
```
1. Set browser_cache_ttl → 0
2. Purge everything
3. Enable Dev Mode (bypasses CF cache for 3 hours)
4. Tell user to clear browser cache / hard refresh
```

### 2. Domain Not Configured on Origin (525 Error)

**Symptom**: Cloudflare returns **525 SSL handshake error**. DNS resolves to Cloudflare IPs (188.114.x.x). Works when bypassing Cloudflare (gray cloud / direct server IP).

**Root cause**: The domain is proxied through Cloudflare (orange cloud) **but the origin web server (Caddy/Nginx) has no site block for this domain**. Cloudflare tries to forward HTTPS to the origin, the origin doesn't recognize the domain, and the connection fails → 525.

**Diagnosis flow**:

```bash
# Step 1: Confirm the domain is proxied through Cloudflare
dig DOMAIN.com +short
# → 188.114.x.x = proxied through Cloudflare

# Step 2: Check if the origin knows about this domain
curl -sI https://DOMAIN.com/ | head -5
# → HTTP/2 525 → origin handshake failed

# Step 3: Check directly on origin (bypass Cloudflare with IP)
curl -sI http://YOUR_SERVER_IP/ -H "Host: DOMAIN.com" | head -5
# → Connection refused / no response → domain not in Caddy
# → HTTP 200/301 → domain IS in Caddy but SSL issue

# Step 4: Search for domain in ALL Caddy config files
grep -rl "DOMAIN.com" /etc/caddy/ 2>/dev/null
# → Empty! Domain missing from active config
# → Found in .bak file! Config was disabled

# Step 5: If found in .bak → config was intentionally disabled?
# Restore it:
cp /etc/caddy/Caddyfile.SOMETHING.bak /etc/caddy/Caddyfile.SOMETHING

# Step 6: Add import to the main Caddyfile if needed
grep "import Caddyfile.SOMETHING" /etc/caddy/Caddyfile
# → If missing: add import line

# Step 7: Validate + reload
caddy validate --config /etc/caddy/Caddyfile
caddy reload --config /etc/caddy/Caddyfile

# Step 8: Verify
curl -sI https://DOMAIN.com/ | head -5
# → HTTP/2 200 ✅
```

**Key insight**: A domain can be fully configured in Cloudflare DNS **but missing from the origin web server**. Cloudflare's 525 is the symptom, not the root cause. Always check the origin Caddy config before blaming SSL mode.

**Common causes**:
- Config file was renamed to `.bak` and never restored
- `import` line was commented out in the main Caddyfile
- New subdomain was added to Cloudflare DNS but never added to Caddy
- Config refactoring left a domain block orphaned

**⚠️ `.bak` syntax trap**: When restoring from `.bak`, the file may contain orphaned directives from partially-commented site blocks (e.g., someone commented out `# domain.com {` but left `handle /path/* { ... }` uncommented). When `import`-ed, these directives sit outside any site block, producing `Error: parsed 'X' as a site address, but it is a known directive`. Always **extract only clean site blocks** from `.bak` files and `caddy validate` before reloading.

### 3. SSL Mode Mismatch

**Common setup**: Caddy/Nginx serving HTTP only, Cloudflare in `Full` SSL mode.

```
Cloudflare (HTTPS) → Origin:443 → ❌ No SSL cert for domain
```

**Fix**: Either:
- **Flexible** (easiest) — Cloudflare connects to origin over HTTP. Use when origin has no SSL cert for the domain.
- **Full (Strict)** — Requires valid SSL cert on origin. Use when origin has a proper cert and you want end-to-end encryption.

### ⚠️ DANGER: Redirect Loop with Flexible SSL + Caddy

**Symptom**: Browser gets `308` redirect to the SAME URL (infinite loop). `cf-cache-status: DYNAMIC` in response headers.

**Root cause chain**:
```
Client → HTTPS → Cloudflare (Flexible SSL)
  → Cloudflare connects to origin via HTTP (port 80)
    → Caddy receives HTTP request → returns 308 HTTPS redirect
      → Cloudflare follows redirect → back to itself → LOOP!
```

**Fix**: Set Cloudflare SSL to **Full (strict)** instead of Flexible:
```bash
curl -s -X PATCH "https://api.cloudflare.com/client/v4/zones/$ZONE_ID/settings/ssl" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  --data '{"value":"full"}' | jq '.success'
```

Or if origin cannot serve HTTPS, disable Caddy's auto-HTTPS redirect by removing the `tls` directive from the site block (Caddy only auto-redirects if TLS is configured).

**Verification**: Access origin directly, bypassing Cloudflare:
```bash
curl -skI https://localhost/ -H "Host: yourdomain.com"
# Should return 200, not 308
```

**Command**:
```bash
curl -s -X PATCH "https://api.cloudflare.com/client/v4/zones/{ZONE_ID}/settings/ssl" \
  -H "Authorization: Bearer {TOKEN}" \
  -H "Content-Type: application/json" \
  --data '{"value":"flexible"}'
```

### 3. API Token Permissions

- **Zone listing** (`GET /zones`) works with `#zone:read`
- **Zone settings** (`GET /zones/{id}/settings/*`) works with `#zone:edit`
- **DNS records** sometimes need **specific zone resource** permissions — a token that lists zones may fail on DNS record access.
- Always test a token with `GET /zones` first to verify it's alive and see which zones it can access.

#### Token Active (10000) but 0 Zones

**Symptom**: `GET /user/tokens/verify` returns `success: true` with `code: 10000`, but `GET /zones` returns an empty `result: []`.

**Root cause**: The token has the correct permission templates (e.g., `#zone:read`, `#zone:edit`) but was **not granted access to any specific zone resource** when created. The Cloudflare token creation wizard requires selecting specific zones under "Zone Resources" — if this step is skipped or set to "All zones from an account that has no zones", the token authenticates successfully but has nothing to operate on.

**Fix**: Recreate the token and explicitly select the target zone(s) under "Zone Resources":
```
Zone Resources → Include → Specific zone → kbizlink.com
```
(Or use "All zones" if the account has only one zone and the user wants blanket access.)

**Diagnosis flow**:
```bash
# Step 1: Verify token is alive (NOT "invalid")
curl -s -X GET "https://api.cloudflare.com/client/v4/user/tokens/verify" \
  -H "Authorization: Bearer $TOKEN"
# → success: true, code: 10000 → token is valid

# Step 2: List accessible zones
curl -s -X GET "https://api.cloudflare.com/client/v4/zones" \
  -H "Authorization: Bearer $TOKEN"
# → result: [] → no zone access

# → Tell user: "Token is valid but has no zone access. Recreate it and select specific zone(s) under Zone Resources."
```

**Pitfall**: Do NOT confuse this with "Invalid API Token" (code 1000) or "Invalid access token" (code 9109). Those are actual auth failures — the token itself is wrong or malformed. 0 zones with 10000 means the token works but has no scope.

### 3.5 Global API Key vs API Token — Two Authentication Methods

Cloudflare has **two separate credential types** that are NOT interchangeable:

| Feature | API Token | Global API Key |
|---------|-----------|---------------|
| **Format** | Starts with `cfut_...` (e.g. `cfut_SDtQ7UX5...`) | 35-char hex string (e.g. `10d7111494aceb3c68313467cb09edda7650e`) |
| **Permissions** | Scoped (DNS:Edit only, Zone:Read only, etc.) | **Unrestricted** — full access to ALL Cloudflare APIs |
| **Email Routing API** | ❌ Does NOT work — even `#dns_records:edit` lacks Email Routing scope | ✅ Required — only Global API Key can manage Email Routing |
| **DNS Records** | ✅ If created with `DNS:Edit` template | ✅ Always works |
| **Cache Purge** | ✅ If created with `#zone:edit` permission | ✅ Always works |
| **Safety** | ✅ Limited scope (best practice) | ⚠️ Master key — treat like root password |
| **Regeneration** | Can create/revoke any number of tokens | Only one key per account, must regenerate |

**Where to find them:**
- **API Token**: Dashboard → My Profile → API Tokens → Create Token (or use existing)
- **Global API Key**: Dashboard → My Profile → API Tokens (scroll down to "Global API Key" section) → View/Regenerate

#### Auth Rescue: Global API Key with Unknown Email

**Scenario:** User gives you a Global API Key (35-char hex like `10d7111494aceb3c68313467cb09edda7650e`) but you don't know which email is the X-Auth-Email. All email guesses return `{"code": 9103, "message": "Unknown X-Auth-Key or X-Auth-Email"}`.

**Systematic email discovery:**

1. **Check .env files** — Grep for `CLOUDFLARE_EMAIL`, `X-Auth-Email`, `cf_email` in `~/.hermes/.env`, /root/.env, project .env files. Cloudflare emails are often NOT the same as DM or Mailgun emails — they are the account-registration email.
2. **Check past sessions** — `session_search(query="cloudflare email|X-Auth-Email|cf.*email")` to find any session where the user mentioned or used their Cloudflare email.
3. **Check Mailgun config** — If Mailgun is configured, its login email is often the same as Cloudflare's. Check mailgun.env or ~/.mailgun/ files.
4. **Bulk email test** — Iterate candidate list (user's known emails from memory: buldak747@gmail.com, admin@kbizhub.com, root@kbizhub.com, danang@..., yangon_life@...) and report HTTP status. 403 = key exists but wrong scope; 9103 = wrong email/key pair. 429 on root@kbizhub.com is a rate-limit hit, not validation — wait 30s and retry.
5. **Ask the user** — If all systematic discovery fails, ask for the email. They may have a dedicated Cloudflare-registration email not used elsewhere.

**Pitfalls:**
- ⚠️ 403 ≠ 9103. 403 = the email is correct but the key lacks permission for that endpoint. 9103 = email and key don't match — try different email.
- ⚠️ Root@domain often gets 429 when tried repeatedly — could be correct email but rate-limited. Wait 30s.
- ⚠️ Global API Key is tied to the registration email, NOT to any domain-specific email.
- ⚠️ If user sent the key via Telegram, check the gateway log for the original message — it may contain context like "my email is X, key is Y": `grep "cloudflare api" ~/.hermes/logs/gateway.log`

**Rule of thumb:**
- **Daily operations** (DNS edits, cache purge, zone settings) → Use scoped API Token(s)
- **Cloudflare Email Routing** → Must use **Global API Key**
- **High-risk operations** (account settings, plan changes) → Global API Key only
- **Automation scripts** → API Token (scoped to minimum needed permissions)

### 4. Cache Purge × DNS Edit Token Split (Critical)

**A single Cloudflare API token rarely has both DNS edit AND cache purge permissions.** You may need two separate tokens:

| Permission | Token scope | Example usage |
|-----------|-------------|---------------|
| DNS records edit | `#dns_records:edit` | Add/modify MX, SPF, DKIM records |
| Cache purge | `#zone:edit` resource `*` | `purge_cache` API — wipes CDN cache |
| Zone read | `#zone:read` | Can list zones, read settings but NOT purge or edit DNS |

**Real-world pattern:**
- **DNS token** (`cfut_SDtQ7...`): `#dns_records:edit` — works for DNS operations but returns `Authentication error` (code 10000) on `purge_cache`
- **Zone token** (`cfut_Zz5Q...`): `#zone:read` + `#zone:edit` — works for cache purge but fails on DNS record edits

```bash
# Test DNS edit token → cache purge (WILL FAIL)
curl -s -X POST "https://api.cloudflare.com/client/v4/zones/$ZONE_ID/purge_cache" \
  -H "Authorization: Bearer $DNS_ONLY_TOKEN" \
  -H "Content-Type: application/json" \
  --data '{"purge_everything":true}' | jq '.success'
# → false, error: Authentication error (code 10000)

# Test zone-level token → cache purge (WILL WORK)
curl -s -X POST "https://api.cloudflare.com/client/v4/zones/$ZONE_ID/purge_cache" \
  -H "Authorization: Bearer $ZONE_TOKEN" \
  -H "Content-Type: application/json" \
  --data '{"purge_everything":true}' | jq '.success'
# → true
```

**Diagnosis:** If `purge_cache` fails with code 10000 but the token verifies as active (via `GET /user/tokens/verify`), the token simply lacks `#zone:edit` permission. Try a different token that has broader scope — often a "zone read" token has cache purge capability.

**Recommendation:** Store BOTH tokens and try the zone-level one for cache operations, the DNS one for record operations.

### 4. 301 Redirect Cached by Cloudflare

When origin returns a 301 (e.g., `/` → `/payment/`), Cloudflare follows the redirect internally and serves the *result* as a 200. The browser never sees the 301. This is normal behavior — as long as the final content is correct, it works fine.

## API Cheatsheet

```bash
TOKEN="cfut_..."
ZONE_ID="..."  # 32-char hex

# List all zones
curl -s -X GET "https://api.cloudflare.com/client/v4/zones" \
  -H "Authorization: Bearer $TOKEN" | jq '.result[] | {name, id, status}'

# Get SSL mode
curl -s -X GET "https://api.cloudflare.com/client/v4/zones/$ZONE_ID/settings/ssl" \
  -H "Authorization: Bearer $TOKEN" | jq '.result.value'

# Set SSL mode
curl -s -X PATCH "https://api.cloudflare.com/client/v4/zones/$ZONE_ID/settings/ssl" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  --data '{"value":"flexible"}' | jq '.success'

# Get browser cache TTL
curl -s -X GET "https://api.cloudflare.com/client/v4/zones/$ZONE_ID/settings/browser_cache_ttl" \
  -H "Authorization: Bearer $TOKEN" | jq '.result.value'

# Set browser cache TTL to 0 (no browser cache)
curl -s -X PATCH "https://api.cloudflare.com/client/v4/zones/$ZONE_ID/settings/browser_cache_ttl" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  --data '{"value":0}' | jq '.success'

# Enable Dev Mode (bypasses cache for 3 hours)
curl -s -X PATCH "https://api.cloudflare.com/client/v4/zones/$ZONE_ID/settings/development_mode" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  --data '{"value":"on"}' | jq '.success'

# Purge everything
curl -s -X POST "https://api.cloudflare.com/client/v4/zones/$ZONE_ID/purge_cache" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  --data '{"purge_everything":true}' | jq '.success'
```

## Korean Domain Blocking Bypass Strategy

Korean ISPs (KT, SK Broadband, LG U+) frequently block domains serving streaming/media content. Cloudflare provides effective countermeasures.

### How Korean ISPs Block
- **DNS blocking** — ISP DNS servers return wrong IP for blocked domains
- **SNI blocking** — ISP inspects TLS handshake SNI field and drops connection
- **IP blocking** — ISP blocks known server IPs

### Why Cloudflare Works

| Blocking Method | Cloudflare Countermeasure |
|---|--|
| DNS blocking | Use DoH (DNS-over-HTTPS) or change to non-ISP DNS (Cloudflare 1.1.1.1) |
| SNI blocking | Cloudflare edge IPs are shared by millions of domains — blocking `188.114.96.0/20` would break half the internet in Korea |
| IP blocking | Origin IP is hidden behind Cloudflare proxy — only Cloudflare IPs are visible |

### Multi-Layer Strategy

```
Priority 1: Cloudflare Proxy (orange cloud ON)
    https://yourdomain.com → hides real IP

Priority 2: Alternate domain / different TLD
    https://yourdomain.net → Cloudflare proxy
    https://yourdomain.org → Cloudflare proxy

Priority 3: Direct server IP (last resort)
    https://SERVER_IP (Caddy handles SSL)
```

### Setup Checklist

- [ ] Cloudflare proxy ON (orange cloud on A/AAAA records)
- [ ] SSL/TLS set to **Full (strict)** — avoids redirect loop with Caddy
- [ ] Origin server has valid SSL cert (Let's Encrypt via Caddy auto-TLS)
- [ ] Multiple domains pointing to same origin server via Caddy vhosts
- [ ] All CNAME/NS records also proxied through Cloudflare

### 5. Email Routing Destination Must Be Verified Before Rules

**Symptom**: Creating a catch-all rule fails with: `"Destination address is not verified"` (code 2054).

**Root cause**: Cloudflare sends a verification email to the destination address. The rule creation API enforces verification — you CANNOT create rules until the user clicks the link.

**Fix**: 
1. Add destination → Cloudflare sends verification email
2. User checks inbox (and spam folder) → clicks verification link
3. Only then create forwarding rules

#### ⚠️ Verification Email Does Not Arrive

**Symptom**: The destination email address was added via dashboard, but no verification email from Cloudflare arrives in the inbox or spam folder.

**Common causes and fixes:**
- **Gmail delayed delivery** — wait a few minutes and check again
- **In spam folder** — search for "Cloudflare" or "verification" in Gmail
- **Email never sent** — go to Dashboard → Email → Email Routing → hover over the destination → click **Resend verification**

**Fallback plan if verification persistently fails:**  
If the user cannot receive the Cloudflare verification email after multiple resend attempts and spam-folder checks, abandon Cloudflare Email Routing and switch to **self-hosted Postfix MX**:

**⚠️ Record order matters:** Add the A record FIRST, then the MX record, because MX value references the A record's hostname.

1. **Disable** Cloudflare Email Routing (Dashboard → Email → Disable) — this removes their MX records automatically  
2. **Add A record** for mail subdomain:  
   ```
   Type: A, Name: mail, Value: YOUR_SERVER_IP, Proxy: DNS only (gray cloud)
   ```  
3. **Add MX record** referencing the mail subdomain:  
   ```
   Type: MX, Name: @, Value: mail.yourdomain.com, Priority: 10, Proxy: DNS only
   ```  
4. Configure Postfix to accept the domain — see the `postfix-smtp-relay` skill's "Forwarding Chain" section.

### 6. Email Routing: Default "Drop" Rule Cannot Be Deleted

After enabling Email Routing, Cloudflare auto-creates a disabled catch-all rule with `action: "drop"`. This rule is immutable — both DELETE and PUT return `"Invalid rule operation"` (code 2020).

**Fix**: Create a NEW rule alongside it with `priority: 1`. The default drop rule has `priority: 2147483647` so it's always last.

### 7. Email Routing MX Must Be on Root `@`, Not a Subdomain

**Symptom**: You configure MX records pointing to Cloudflare Email Routing (`route1.mx.cloudflare.net`), but email sent to `user@yourdomain.com` never arrives. The MX record was created on a subdomain like `mail.yourdomain.com` or `kbizmail.yourdomain.com`.

**Root cause**: MX records only control delivery for the exact domain they are configured on. `mail.yourdomain.com MX route1.mx.cloudflare.net` handles email for `user@mail.yourdomain.com` — NOT for `user@yourdomain.com`. To receive email at `@yourdomain.com`, the MX record must be on the **root/apex domain** (`@` or `yourdomain.com`).

**Fix options**:
1. **Enable Cloudflare Email Routing** — This is the simplest fix. Go to Dashboard → Email → Email Routing → Enable. Cloudflare **automatically** creates three MX records on the root domain (`route1/2/3.mx.cloudflare.net`) and handles all email forwarding internally.
2. **Self-hosted MX** — If not using Email Routing, set MX to your own server on the root domain: `yourdomain.com MX mail.yourdomain.com` (where `mail.yourdomain.com A YOUR_SERVER_IP`).

**Pitfall**: Do NOT delete or replace Cloudflare's auto-created root MX records after enabling Email Routing — they are managed automatically. Adding a separate subdomain MX (e.g., `mail.yourdomain.com`) in addition to root MX records will NOT cause problems but will also NOT help for root-domain email delivery.

### 8. Email Routing Matcher Type is "all", Not "email"

The correct matcher for catch-all forwarding is:
```json
{"type": "all"}
```
NOT:
```json
{"type": "email", "field": "to", "values": ["*@domain.com"]}
```
The wrong format returns: `"must be a supported matcher type"` (code 2007).

## ActivityPub / Fediverse Federation (Mastodon, PeerTube, Pixelfed)

**CRITICAL: Cloudflare proxy (orange cloud) breaks ActivityPub federation.**

ActivityPub uses **HTTP Signatures** for server-to-server authentication. Each request includes a signature header computed over the body + headers. When Cloudflare proxies the domain (`proxied: true`), it terminates TLS, modifies headers (adds `cf-*` headers, may transform Accept headers), and re-encrypts — this invalidates the signature.

### Symptoms of Broken Federation

- Other Fediverse servers cannot follow your users
- Searches for `user@yourdomain.com` from remote servers time out or return empty
- `/.well-known/webfinger` returns 404 without `Accept: application/jrd+json` header (returns 200 with it)
- PeerTube NodeInfo points to IP address instead of domain (if hostname was configured during proxy phase)
- ActivityPub actor endpoint returns 403 for unauthenticated requests — **this is NORMAL**, not a bug; valid federation requests include HTTP Signatures and get 200

### Fix: DNS-only (Gray Cloud)

```bash
# Via Cloudflare API
ZONE_ID="your-zone-id"
RECORD_ID=$(curl -s -H "Authorization: Bearer $CF_TOKEN" \
  "https://api.cloudflare.com/client/v4/zones/$ZONE_ID/dns_records?type=A&name=yourdomain.com" \
  | python3 -c "import json,sys; print(json.load(sys.stdin)['result'][0]['id'])")

curl -s -X PATCH \
  -H "Authorization: Bearer $CF_TOKEN" \
  -H "Content-Type: application/json" \
  "https://api.cloudflare.com/client/v4/zones/$ZONE_ID/dns_records/$RECORD_ID" \
  -d '{"type":"A","name":"yourdomain.com","content":"SERVER_IP","ttl":120,"proxied":false}'
```

### After Switching to DNS-only

- Caddy/Nginx handles TLS directly via Let's Encrypt (no Cloudflare SSL termination)
- ActivityPub HTTP Signatures work (body reaches origin unmodified)
- WebFinger returns proper actor URLs
- **Outbound federation also works** — you can resolve remote users

### PeerTube-Specific Pitfall: Stale Database URLs

If PeerTube was started with the wrong hostname (IP address) while behind Cloudflare, the actor URLs are stored in the database. After switching to DNS-only, WebFinger may still return old IP-address URLs. Fix: update the database:

```bash
docker exec peertube-postgres-1 psql -U peertube -d peertube -c "
UPDATE actor SET \"url\" = REPLACE(\"url\", 'https://OLD_IP:9000', 'https://yourdomain.com');
UPDATE actor SET \"inboxUrl\" = REPLACE(\"inboxUrl\", 'https://OLD_IP:9000', 'https://yourdomain.com');
UPDATE actor SET \"outboxUrl\" = REPLACE(\"outboxUrl\", 'https://OLD_IP:9000', 'https://yourdomain.com');
UPDATE actor SET \"sharedInboxUrl\" = REPLACE(\"sharedInboxUrl\", 'https://OLD_IP:9000', 'https://yourdomain.com');
UPDATE actor SET \"followersUrl\" = REPLACE(\"followersUrl\", 'https://OLD_IP:9000', 'https://yourdomain.com');
UPDATE actor SET \"followingUrl\" = REPLACE(\"followingUrl\", 'https://OLD_IP:9000', 'https://yourdomain.com');
"
```

### Verification Commands

```bash
# Check federation readiness
curl -s "https://yourdomain.com/.well-known/webfinger?resource=acct:user@yourdomain.com" \
  -H "Accept: application/jrd+json" | python3 -m json.tool

curl -s "https://yourdomain.com/.well-known/nodeinfo" | python3 -m json.tool

# Check if Cloudflare is still proxying (if IP is 188.114.x.x, it IS proxied)
dig +short yourdomain.com @8.8.8.8

# Test ActivityPub actor (should return 403 or 200, never 404)
curl -s -o /dev/null -w "HTTP %{http_code}" "https://yourdomain.com/accounts/root" \
  -H "Accept: application/activity+json"
```

### Verification Checklist

- [ ] DNS resolves to REAL server IP (not 188.114.x.x or 104.x.x.x)
- [ ] WebFinger returns 200 with correct domain in `subject` and `aliases`
- [ ] NodeInfo returns 200
- [ ] Instance API returns 200
- [ ] HTTPS certificate is valid (Let's Encrypt directly, not Cloudflare origin cert)
- [ ] Database has correct domain URLs (not IP-based)
- [ ] Outbound federation works (can resolve users on other servers)
- [ ] Caddy `tls admin@domain.com` works (no tls internal needed)

### Related Skills

For Mastodon-specific federation configuration, see `server-ops` skill's "Mastodon Federation (Cloudflare Proxy Issue)" section.

## Multi-Zone Cache Purge — Purging the Wrong Zone Has No Effect

**Symptom:** `purge_cache` with `purge_everything:true` returns `success:true`, but the target domain still shows old content. `cf-cache-status: HIT` persists with stale content-length.

**Root cause:** The Cloudflare account has multiple zones (multiple domains). You purged the WRONG zone. The API call succeeded on the wrong domain, leaving the target domain's cache untouched.

**Diagnosis and fix:**

```bash
# 1. List ALL zones in the account — find the correct zone for your domain
curl -s -X GET "https://api.cloudflare.com/client/v4/zones" \
  -H "Authorization: Bearer $TOKEN" | jq '.result[] | {name, id}'

# 2. Verify current cache status
curl -sI https://yourdomain.com/file | grep -i "cf-cache\|content-length"
# HIT + wrong content-length = stale cache

# 3. Purge the CORRECT zone
curl -s -X POST "https://api.cloudflare.com/client/v4/zones/CORRECT_ZONE_ID/purge_cache" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"purge_everything":true}' | jq '.success'

# 4. Verify
curl -sI https://yourdomain.com/file | grep cf-cache-status
# → "MISS" ✅
```

**Common multi-zone accounts:** This user manages `privseai.com`, `ontvkorea.com`, `kbizhub.com`, `muhantube.com`, `kbizlink.com`, `bestbuy747.com`, `joovideo.cfd` under the same account. Always list zones first and confirm the zone name matches the domain being updated.

## DNS API Management (Absorbed from cloudflare-dns)

The `cloudflare-dns` skill has been absorbed here. Its DNS record CRUD operations, Email Routing setup, Mailgun DNS records, and free DNS alternatives (DuckDNS) are now available as reference files:

- `references/free-dns.md` — DuckDNS free DNS service, DNSLink for IPFS
- `references/cloudflare-email-routing.md` — Cloudflare Email Routing (free email forwarding) setup
- `references/python-dns-api-workaround.md` — Python urllib DNS API when bash tokens have special characters (`!`, `#`, `$`)

Key patterns from the absorbed content:

### DNS Record CRUD

```bash
# List records
curl -s -H "Authorization: Bearer $TOKEN" \
  "https://api.cloudflare.com/client/v4/zones/$ZONE_ID/dns_records?per_page=50"

# Create record (POST)
curl -s -X POST "https://api.cloudflare.com/client/v4/zones/$ZONE_ID/dns_records" \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"type":"A","name":"sub","content":"1.2.3.4","proxied":true,"ttl":1}'

# Update: prefer PUT; if code 10405, use DELETE + CREATE
```

### Token Split: DNS vs Cache Purge

A single token rarely has both `#dns_records:edit` AND `#zone:edit` (cache purge). Store both:
- **DNS token** → DNS operations (may fail on cache purge with code 10000)
- **Zone token** → cache purge, SSL settings (may fail on DNS edits)

### Email Routing vs Mailgun

| Feature | Cloudflare Email Routing (free) | Mailgun |
|---------|--------------------------------|---------|
| Inbound | Forward to personal inbox | Webhook processing |
| Cost | Free | Paid |
| API token requirement | `email_routing:edit` (not in DNS tokens) | `mailgun` API key |

## User Preferences (this user)

- Prefers **short, direct responses** — no long explanations unless asked
- Prefers **Caddy over Nginx** for static file serving — "delete nginx" decisive action
- "Fix it now" mentality — provide API commands, not just advice
- Korean language preferred
- One-word "same" = still broken, keep investigating
- Expects deep reasoning style ("think 10 times like openmythos") for tough problems
- **Manages Cloudflare DNS via dashboard, not API** — No API tokens stored on the server. When DNS changes are needed (A records, MX records, Email Routing), the user adds them manually in the Cloudflare dashboard. Provide exact record specifications (type, name, value, proxy setting) rather than asking for API tokens.
- **Email Routing setup via dashboard** — The user prefers to enable Email Routing and manage forwarding rules through the Cloudflare Dashboard rather than the API. If API token is provided but lacks zone scope, suggest dashboard setup immediately instead of multiple token iterations.
