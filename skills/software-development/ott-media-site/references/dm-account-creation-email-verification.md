# DM Account Creation via Email Verification

## Overview

Creating Dailymotion accounts at scale requires verified email addresses. Two email routing paths exist for this project:

| Domain | MX Target | How Verification Arrives |
|--------|-----------|------------------------|
| `@kbizhub.com` | Mailgun (mxa.mailgun.org) | Mailgun webhook → local files |
| `@ontvkorea.com` | Postfix (mail.ontvkorea.com) | Postfix forward → koraussie@gmail.com |

## Path A: @kbizhub.com (via Mailgun)

### Infrastructure
- **Domain**: kbizhub.com (custom, active, wildcard=true)
- **API base**: https://api.mailgun.net/v3
- **Auth**: Basic auth using SMTP password as API key  
  `--user "api:YOUR_SMTP_PASSWORD"`
- **MX records**: mxa.mailgun.org, mxb.mailgun.org

### Mailgun Route (already configured)
```
Expression: match_recipient(".*@kbizhub.com")
Action: forward("https://privseai.com/mailgun/webhook"), stop()
```

### Webhook Server
- **Script**: `/root/.hermes/hermes-agent/mailgun_webhook.py`
- **Process**: Runs on port 8088 via python3
- **Storage**: `/var/log/mailgun-emails/` (raw + parsed JSON)
- **Caddy route**: `privseai.com/mailgun/*` → `localhost:8088`

### Postfix (local backup)
- Also configured as catch-all for @kbizhub.com via Postfix virtual aliases
- Emails delivered to `/var/mail/root`
- DNS MX points to Mailgun, so external senders hit Mailgun first
- Postfix handles local-only delivery (outbound relay via smtp.mailgun.org:587)

### Workflow
1. Create account at dailymotion.com with `anything@kbizhub.com`
2. DM sends verification email to kbizhub address
3. Mailgun receives → forwards to webhook
4. Check for the verification code:
   ```
   python3 -c "import os,json; d='/var/log/mailgun-emails'; [print(json.load(open(f'{d}/{f}'))['subject']) for f in sorted(os.listdir(d)) if f.endswith('.json')]" 2>/dev/null | tail -5
   ```
5. Subject format: `281261 is your verification code` — first 6 digits are the code

### Troubleshooting
| Problem | Cause | Fix |
|---------|-------|-----|
| Email not arriving | Mailgun route not configured | Check `curl -s --user "api:$PW" https://api.mailgun.net/v3/routes` |
| Webhook not receiving | Caddy route missing or server down | Check `ss -tlnp \| grep 8088`; check Caddy config |
| "Unknown user" bounce | Postfix catching before Mailgun | DNS MX must point to Mailgun, not local |
| Mailgun 535 auth | SMTP password changed | Check `/etc/postfix/sasl_passwd` |

## Path B: @ontvkorea.com (via Postfix → Gmail)

### Infrastructure
- **MX record**: `10 mail.ontvkorea.com` (points to the 225 server)
- **Postfix virtual_alias**: `@ontvkorea.com koraussie@gmail.com`
- **Receiving**: Postfix receives → forwards all @ontvkorea.com mail to Gmail

### How It Works
```
Dailymotion → dm401@ontvkorea.com
    → Postfix on 225 server (MX target)
    → virtual_alias forward → koraussie@gmail.com
    → Check Gmail inbox for verification code
```

### Setup (already done)
```bash
# /etc/postfix/virtual contains:
@ontvkorea.com koraussie@gmail.com

# Postfix reloaded after change
postmap /etc/postfix/virtual
postfix reload
```

### Email Verification Retrieval
1. Create DM account with `dmNNN@ontvkorea.com`
2. Verification email arrives in **koraussie@gmail.com** inbox
3. Subject: `XXXXXX is your verification code`
4. Enter the 6-digit code on Dailymotion

## Playwright Signup Script

Located at `/root/ott-project/dm_signup.py`:
- Uses Playwright (Chromium headless) to automate Dailymotion signup
- Default: `dm401@ontvkorea.com` / `eric@0519`
- Handles consent iframes and both simple/full signup forms
- Takes screenshot on failure (`/tmp/dm_final.png`)

**⚠️ Dailymotion has aggressive bot detection.** The Playwright script may fail with CAPTCHA or "forgot password" redirect. Manual signup via regular browser is more reliable. If the script fails:
1. Try running again (fresh session)
2. If still failing, register manually at dailymotion.com/signup
3. Use the email routing path above to receive verification

## Known Accounts

| Email | DM Channel ID | Status |
|-------|--------------|--------|
| buldak747@gmail.com | x2zpwdc | Existing (35/day limit) |
| dm399@kbizhub.com | x54xeas | ✅ Verified, active |
| dm082@kbizhub.com | (none assigned) | ✅ Verified, active |
| dm401@ontvkorea.com | — | ❌ Needs creation + verification |

## OAuth Token Generation

After verification, generate a user token for API access:

```python
import requests
resp = requests.post("https://api.dailymotion.com/oauth/token", data={
    "client_id": "CLIENT_ID",
    "client_secret": "CLIENT_SECRET",
    "grant_type": "password",
    "username": "dmNNN@domain.com",
    "password": "password",
    "scope": "manage_videos",
})
token = resp.json()["access_token"]
```
