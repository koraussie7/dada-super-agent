---
name: mailgun-setup
description: Configure and manage Mailgun email service — API authentication, domain status checks, SMTP credential creation/reset, and sandbox vs custom domain management.
tags:
  - mailgun
  - smtp
  - email
  - transactional-email
triggers:
  - configure Mailgun SMTP
  - check Mailgun server/domain status
  - reset/create Mailgun SMTP password
  - set up Mailgun for sending email
  - Mailgun domain health check
---

# Mailgun Setup & Management

Configure Mailgun for transactional email sending via SMTP or API.

## Prerequisites

- Mailgun account
- **Mailgun API Key** — created from Dashboard → Settings → API Keys → Create key
  - New format: `abec71d6...-80ae0276-...` (hex-hex-hex with hyphens)
  - Old format: `key-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx`
  - ⚠️ Do NOT use a **Webhook Signing Key** (also hex string) — it will fail with "Invalid private key"

## 1. API Authentication

```bash
API_KEY="your-api-key-here"
# Test authentication
curl -s -u "api:$API_KEY" https://api.mailgun.net/v3/domains
```

Expected success: JSON with `total_count` and `items` array of domains.
Failure: `{"message": "Invalid private key"}`

## 2. Check Domain / Server Status

```bash
API_KEY="your-api-key-here"
DOMAIN=$(curl -s -u "api:$API_KEY" https://api.mailgun.net/v3/domains | jq -r '.items[0].name')

# Check domain details
curl -s -u "api:$API_KEY" "https://api.mailgun.net/v3/domains/$DOMAIN"

# Check stats (last 30 days)
curl -s -u "api:$API_KEY" \
  "https://api.mailgun.net/v3/$DOMAIN/stats/total?event=accepted&event=delivered&event=failed&duration=30d"
```

Key fields to inspect:
- `state`: `"active"` ✅ or `"disabled"` ❌
- `type`: `"sandbox"` (test, limited) or custom domain
- `is_disabled`: `false` = healthy
- `smtp_login`: if empty, SMTP credentials may not exist

## 3. Create / Reset SMTP Credentials

```bash
API_KEY="your-api-key-here"
DOMAIN="yourdomain.mailgun.org"
SMTP_LOGIN="postmaster@$DOMAIN"
SMTP_PASS="your-generated-password"

# Create SMTP credentials
curl -s -X POST -u "api:$API_KEY" \
  "https://api.mailgun.net/v3/domains/$DOMAIN/credentials" \
  -d "login=$SMTP_LOGIN" \
  -d "password=$SMTP_PASS"

# Verify existing credentials
curl -s -u "api:$API_KEY" \
  "https://api.mailgun.net/v3/domains/$DOMAIN/credentials"
```

### SMTP Connection Details

| Setting | Value |
|---------|-------|
| Server | `smtp.mailgun.org` |
| Port (TLS) | 587 |
| Port (SSL) | 465 |
| Username | `postmaster@yourdomain.mailgun.org` (or your SMTP login) |
| Password | The password you set |

## 4. Sandbox Domain Limitations

**Default domains** (`sandbox*.mailgun.org`) have restrictions:
- ✅ Testing and development
- ❌ Only send to **Authorized Recipients** (up to 5)
- ✅ Free tier includes sandbox

**To send to real recipients**, add a custom domain.

### Add Custom Domain via API

```bash
API_KEY="your-api-key-here"
DOMAIN="kbizhub.com"  # your actual domain

# Add domain — generates DNS records automatically
curl -s -X POST -u "api:$API_KEY" \
  "https://api.mailgun.net/v3/domains" \
  -d "name=$DOMAIN" \
  -d "smtp_password=YourSMTPPassword" \
  -d "wildcard=true" \
  -d "spam_action=tag"
```

Successful response includes `sending_dns_records` and `receiving_dns_records` arrays containing the DNS entries to configure.

### DNS Records Required for Custom Domain

Mailgun returns **4 DNS records** to add at your DNS provider:

| Purpose | Type | Name/Host | Value/Target |
|---------|------|-----------|-------------|
| Email Receiving | **MX** | `@` or `kbizhub.com` | `mxa.mailgun.org` (priority 10) |
| Email Receiving (backup) | **MX** | `@` or `kbizhub.com` | `mxb.mailgun.org` (priority 10) |
| Sender Policy (SPF) | **TXT** | `@` or `kbizhub.com` | `v=spf1 include:mailgun.org ~all` |
| Tracking Links | **CNAME** | `email` or `email.kbizhub.com` | `mailgun.org` |
| Email Signing (DKIM) | **TXT** | `krs._domainkey` or `krs._domainkey.kbizhub.com` | `k=rsa; p=...` (RSA public key) |

### Cloudflare DNS Integration

When managing DNS through **Cloudflare**:

1. Add each record in Cloudflare Dashboard → kbizhub.com → DNS
2. For MX records: disable the proxy (orange cloud → grey cloud) — MX records cannot proxy through Cloudflare
3. For CNAME: set name to `email`, target to `mailgun.org`, disable proxy

📎 See `references/cloudflare-dns-setup.md` for exact API commands and record specs.

**⚠️ Cloudflare API Token Pitfall**: A Cloudflare API token may show `#dns_records:read` and `#dns_records:edit` in zone-level permissions when queried, but still return `Authentication error` (code 10000) on actual DNS record operations. This means the token's API-level scope does NOT include DNS, even though the zone metadata suggests otherwise. For DNS record management, either:
   - Use a token explicitly created with **DNS:Edit** template (2 specific permissions: DNS Records:Read + DNS Records:Edit)
   - Use **Global API Key** instead
   - Log into Cloudflare Dashboard manually

### Verify Custom Domain

```bash
# Check domain state
curl -s -u "api:$API_KEY" "https://api.mailgun.net/v3/domains/$DOMAIN" | jq '.domain.state'
# → "unverified" (DNS not configured) or "active" (verified)

# Trigger re-verification after DNS records are added
curl -s -u "api:$API_KEY" -X PUT "https://api.mailgun.net/v3/domains/$DOMAIN/verify"
```

## Pitfalls

- **2FA code timeout**: Mailgun email-based 2FA codes expire very quickly (~1-2 min). Browser automation (email → password → code) is too slow — codes will keep expiring. **Always use API keys** for automated management instead. If you don't have an API key, ask the user to create one from Dashboard → Settings → API Keys → Create key.
- **Webhook Signing Key vs API Key**: Both are hex strings but are NOT interchangeable. Webhook Signing Key starts with `pubkey-` or is a bare hex string. API Key is created explicitly under Settings → API Keys.
- **API key format**: Modern Mailgun API keys may NOT have the old `key-` prefix. The format is three hex strings joined by hyphens: `{32hex}-{8hex}-{8hex}`. Try both formats if one fails.
- **SMTP password visibility**: Once created via API, the password is not retrievable from the API — only the login is shown. Save it securely or reset if lost.
- **Sandbox sending**: Even with valid SMTP credentials, a sandbox domain will reject emails to non-authorized recipients.

## 5. Incoming Email Routes (Receiving)

To receive email at your domain (e.g. `anything@kbizhub.com`), Mailgun needs **routes** that tell it where to forward incoming messages.

### Create a Catch-All Route

**Method A: curl (watch shell quoting carefully)**
```bash
API_KEY="your-api-key-here"

# ⚠️ Expression uses double quotes inside — wrap curl -d in single quotes
curl -s -X POST -u "api:$API_KEY" \
  "https://api.mailgun.net/v3/routes" \
  -d "priority=0" \
  -d 'description=Catch all incoming' \
  -d 'expression=match_recipient(".*@kbizhub.com")' \
  -d 'action=forward("https://yourserver.com/webhook")' \
  -d 'action=stop()'
```

**Method B: Python requests (more reliable, avoids shell quoting issues)**
```python
import requests

api_key = "your-api-key-here"
auth = ("api", api_key)

data = {
    "priority": 0,
    "description": "Catch all incoming",
    "expression": 'match_recipient(".*@kbizhub.com")',
    "action": [
        'forward("https://yourserver.com/webhook")',
        'stop()'
    ]
}

resp = requests.post("https://api.mailgun.net/v3/routes", auth=auth, data=data)
print(resp.json())
```

**Critical details:**
- `priority` must be an **integer** (not string) — curl `-d "priority=0"` works because curl sends it as string but the API casts it
- `action` must be a **list** (multiple `-d action=` params in curl, or Python list)
- In Python: `requests.post(url, data=data)` sends as form-urlencoded correctly when `data` is a dict with list values

**⚠️ Route expression syntax (critical):**
- Use `match_recipient("...")` with **double quotes** inside the parentheses
- Single quotes inside the expression cause `"invalid syntax"` errors
- Pattern is a regex: `".*@kbizhub.com"` matches everything at the domain
- `catch_all()` and `catch_all` are **NOT valid** expressions
- `forward(url)` also requires double quotes inside the parentheses
- Always end with `stop()` to prevent further route processing
- **Shell quoting**: wrap the `-d` argument in **single quotes** (`'...'`) when the expression contains double quotes, to avoid bash interpretation conflicts

### List Existing Routes

```bash
curl -s -u "api:$API_KEY" "https://api.mailgun.net/v3/routes" | jq
```

### Delete a Route

```bash
curl -s -X DELETE -u "api:$API_KEY" "https://api.mailgun.net/v3/routes/ROUTE_ID"
```

### Forwarding Actions

| Action | Description | Example (shell-safe) |
|--------|-------------|---------------------|
| `forward(url)` | HTTP POST to URL with email content | `'action=forward("https://myserver.com/mailgun")'` |
| `forward(email)` | Forward to another email | `'action=forward("admin@kbizhub.com")'` |
| `store()` | Store (requires Mailgun plan with storage) | `'action=store()'` |
| `stop()` | Stop processing further routes | `'action=stop()'` |

> **Note**: Both the route `expression` and `forward()` action require **double quotes** inside the parentheses. Use single quotes for the shell `-d` argument to avoid quoting conflicts.

### SMTP Password as API Key

If you lose the API key, the SMTP password from Postfix config can often authenticate the Mailgun API:

```bash
# SMTP password in /etc/postfix/sasl_passwd format:
# [smtp.mailgun.org]:587 postmaster@domain:SMTP_PASSWORD
# Use the SMTP_PASSWORD as the API key:
curl -s -u "api:SMTP_PASSWORD" https://api.mailgun.net/v3/domains
```

This is a fallback — always prefer the proper API key from Mailgun Dashboard.

## Verification

- `references/inbound-webhook-server.md` — Python webhook server for receiving forwarded emails, with Caddy reverse proxy setup and DM verification email watcher script.

```bash
# 1. Test API auth
curl -s -u "api:$API_KEY" https://api.mailgun.net/v3/domains | jq '.items[] | {name: .name, state: .state, type: .type}'

# 2. Check SMTP credentials exist
curl -s -u "api:$API_KEY" "https://api.mailgun.net/v3/domains/$DOMAIN/credentials" | jq

# 3. Send a test email (requires authorized recipients for sandbox)
curl -s -X POST -u "api:$API_KEY" \
  "https://api.mailgun.net/v3/$DOMAIN/messages" \
  -d from="postmaster@$DOMAIN" \
  -d to="recipient@example.com" \
  -d subject="Test from Mailgun" \
  -d text="If you receive this, Mailgun is working!"
```
