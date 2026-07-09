# Mailgun API: SMTP Credential Management

> Use this when the user has a Mailgun API Key but needs SMTP credentials for Postfix. Avoids the browser 2FA login workflow entirely.

## Prerequisites

- **API Key**: From Mailgun dashboard → Settings → API Keys. Format: `key-xxxxxxxxxxxx`, 32-char hex, or UUID-like with hyphens (e.g., `abec71d6c4d0992d6a57bee70fd49b8e-80ae0276-dd178b80`).
- **Domain**: Your sending domain name (e.g., `mg.yourdomain.com` or `sandbox3ca4e34677cf48a7a8b4c0a7ceee14b6.mailgun.org`).

All API calls go to `https://api.mailgun.net/v3/` with basic auth using `api` as the username and the API key as the password.

## 1. List Existing SMTP Credentials

```bash
API_KEY="key-xxxxxxxxxxxx"
DOMAIN="mg.yourdomain.com"

curl -s "https://api.mailgun.net/v3/$DOMAIN/credentials" \
  --user "api:$API_KEY" | jq
```

**Response:**
```json
{
  "items": [
    {
      "login": "postmaster@mg.yourdomain.com",
      "created_at": "Mon, 1 Jan 2024 00:00:00 UTC",
      "size": 0
    }
  ],
  "total_count": 1
}
```

- The `login` field is the SMTP username (always an email format).
- The `size` field shows total email count sent with this credential (0 = never used).

## 2. Create New SMTP Credential + Password

Creates a new SMTP login with a custom password in one call:

```bash
curl -s -X POST "https://api.mailgun.net/v3/$DOMAIN/credentials" \
  --user "api:$API_KEY" \
  --data "login=postmaster@$DOMAIN" \
  --data "password=YOUR_STRONG_PASSWORD"
```

**Response:**
```json
{"message": "Created credentials: postmaster@mg.yourdomain.com"}
```

After this, you can use:
- **SMTP Login**: `postmaster@mg.yourdomain.com`
- **SMTP Password**: `YOUR_STRONG_PASSWORD`
- **SMTP Server**: `smtp.mailgun.org:587` with STARTTLS

## 3. Reset SMTP Password

If the existing password is lost or needs rotation:

```bash
# URL-encode the @ in the login: %40
LOGIN="postmaster%40mg.yourdomain.com"

curl -s -X PUT "https://api.mailgun.net/v3/$DOMAIN/credentials/$LOGIN" \
  --user "api:$API_KEY" \
  --data "password=NEW_STRONG_PASSWORD"
```

**Response:**
```json
{"message": "Password has been reset", "status": 200}
```

## 5. Add a Custom Domain to Mailgun

```bash
API_KEY="..."
DOMAIN="mg.yourdomain.com"
SMTP_PASS="YourStrongPassword1"

curl -s -X POST "https://api.mailgun.net/v3/domains" \
  --user "api:$API_KEY" \
  --data "name=$DOMAIN" \
  --data "smtp_password=$SMTP_PASS" \
  --data "wildcard=true" \
  --data "spam_action=tag"
```

**Response includes DNS records to configure:**
- **MX**: `mxa.mailgun.org` / `mxb.mailgun.org` (priority 10)
- **TXT (SPF)**: `v=spf1 include:mailgun.org ~all`
- **CNAME**: `email.yourdomain.com` → `mailgun.org`
- **TXT (DKIM)**: `krs._domainkey.yourdomain.com` → `k=rsa; p=...`

## 6. Verify Domain DNS Status

```bash
curl -s --user "api:$API_KEY" \
  "https://api.mailgun.net/v3/domains/$DOMAIN" | jq
```

Check `state` field: `unverified` → `active` after DNS propagation. Each DNS record has a `valid` field showing `unknown` → `true` once verified.

## 7. Check Account Stats

```bash
curl -s --user "api:$API_KEY" \
  "https://api.mailgun.net/v3/$DOMAIN/stats/total?event=accepted&event=delivered&event=failed&duration=30d"
```

```bash
LOGIN="postmaster%40mg.yourdomain.com"

curl -s -X DELETE "https://api.mailgun.net/v3/$DOMAIN/credentials/$LOGIN" \
  --user "api:$API_KEY"
```

**Response:**
```json
{"message": "Credentials have been deleted", "spec": "postmaster@mg.yourdomain.com"}
```

## Verification After API-based Setup

Once you've created/reset the SMTP credential via API, verify it works:

```bash
# 1. Install the saslpasswd2 tool for SMTP auth testing (if not present)
apt-get install -y libsasl2-bin 2>/dev/null || true

# 2. Test SMTP AUTH directly against Mailgun
echo -e "EHLO test\nAUTH LOGIN\n$(echo -n 'postmaster@mg.yourdomain.com' | base64)\n$(echo -n 'YOUR_STRONG_PASSWORD' | base64)" | \
  timeout 10 nc smtp.mailgun.org 587
```

Or set up Postfix with the new credentials (see the main SKILL.md) and send a test email.

## Common API Errors

| Error | Cause | Fix |
|-------|-------|-----|
| `401 Forbidden: Forbidden` | Wrong API key or wrong auth format | Check the API key format. Use `-u "api:$KEY"`, not bearer token. |
| `400: login is invalid` | Login format wrong (must be email) | Use `postmaster@domain.com` format, not just `postmaster` |
| `400: password is too short` | Password too weak | Use 8+ chars with mixed case + numbers |
| `404 Not Found: Domain not found` | Wrong domain name | Check domain name. For sandbox, use full name like `sandboxXXXX.mailgun.org` |
| `500: Rate limit exceeded` | Too many API calls | Wait 60 seconds and retry |

## Relation to Other Credentials

```
┌─────────────────────────────────────────────────────┐
│              Mailgun Account                          │
│  ┌─────────────────────┐  ┌───────────────────────┐  │
│  │   API Key            │  │   SMTP Credentials     │  │
│  │   (one per account)  │  │   (per sending domain) │  │
│  │                      │  │                        │  │
│  │  Settings → API Keys │  │  Sending → Domains     │  │
│  │  Starts with "key-"  │  │  → [domain] → SMTP     │  │
│  └─────────────────────┘  └───────────────────────┘  │
│         │                           │                 │
│         ▼                           ▼                 │
│  REST API control            SMTP AUTH for            │
│  (HTTP calls)                sending email            │
│                             (Postfix, etc.)           │
└─────────────────────────────────────────────────────┘
```
