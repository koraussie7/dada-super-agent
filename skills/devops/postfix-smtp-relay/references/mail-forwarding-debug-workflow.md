# Mail Forwarding Debug Workflow

When a user says "test emails arrive but Airwallex/other external emails don't arrive", use this systematic workflow.

## 1. Verify Infrastructure

```bash
# DNS
dig MX yourdomain.com @1.1.1.1 +short
dig A mail.yourdomain.com @1.1.1.1 +short

# Port 25 accessible from outside
timeout 5 bash -c 'echo "EHLO test" | nc -w 3 YOUR_SERVER_IP 25'
# Expected: 220 hostname ESMTP

# Postfix listening
ss -tlnp | grep ":25 "

# Postfix running
postfix status

# Firewall
ufw status | grep 25
```

## 2. Test External SMTP (Full Simulation)

Use `nc` to simulate a real external email delivery:

```bash
# Full SMTP conversation
{
  echo "EHLO external-sender.com"
  sleep 0.5
  echo "MAIL FROM:<verify@external-service.com>"
  sleep 0.5
  echo "RCPT TO:<admin@yourdomain.com>"
  sleep 0.5
  echo "DATA"
  sleep 0.5
  echo "From: Service <verify@external-service.com>"
  echo "To: admin@yourdomain.com"
  echo "Subject: External Test"
  echo "Date: $(date -R)"
  echo ""
  echo "This simulates an external email arriving."
  echo "."
  sleep 0.5
  echo "QUIT"
} | nc -w 5 YOUR_SERVER_IP 25
```

Expected responses:
- `250 2.1.0 Ok` — MAIL FROM accepted ✅
- `250 2.1.5 Ok` — RCPT TO accepted ✅ (Postfix authorized the domain)
- `354 End data with <CR><LF>.<CR><LF>` — DATA accepted ✅
- `250 2.0.0 Ok: queued as XXXXXXXX` — Email queued ✅

## 3. Trace the Forwarding Chain

```bash
# Check mail queue
mailq

# Check delivery log
tail -20 /var/log/mail.log | grep -E "orig_to=|status=|relay="
```

Expected chain:
```
MAIL FROM → RCPT TO → Postfix accepts → virtual alias → local user
  → .forward → relayhost (Mailgun/etc) → Gmail MX → 250 Great success
```

## 4. Check Each Link in the Chain

### Virtual Alias
```bash
postconf virtual_alias_domains
cat /etc/postfix/virtual
```

### Local User + .forward
```bash
ls -la ~USER/.forward
cat ~USER/.forward
```

### Relay
```bash
postconf relayhost
postconf smtp_sasl_auth_enable
cat /etc/postfix/sasl_passwd
```

### Sender Canonical
```bash
cat /etc/postfix/sender_canonical
```

## 5. Verify Mailgun Delivery

```bash
MAILGUN_KEY="api-key-here"
curl -s --user "api:$MAILGUN_KEY" \
  "https://api.mailgun.net/v3/YOUR-DOMAIN/events?limit=3&recipient=user@gmail.com"
```

Look for:
- `event: "delivered"` + `code: 250` — delivered to Gmail ✅
- `event: "failed"` or `event: "rejected"` — delivery failed ❌

## 6. Common Root Causes

| Symptom | Root Cause | Fix |
|---------|------------|-----|
| `nc` test shows `250 Ok` but email doesn't arrive | Mailgun relay issue or Gmail spam-filtering | Check Mailgun events, check Gmail spam folder |
| `RCPT TO` returns `550 5.1.1 User unknown` | Domain not in `virtual_alias_domains` or no matching alias | Add domain to `virtual_alias_domains` and add alias |
| Postfix accepts, Mailgun shows `250 Great success`, user says not arriving | Gmail filtered to spam folder | User checks spam folder, marks as "Not spam" |
| Postfix queues but never sends | relayhost misconfigured or SASL auth failed | Check `postconf relayhost` and SASL passwords |
| External test works but real Airwallex/etc doesn't arrive | Email was sent BEFORE DNS/MX change | Ask sender to resend |
| Cloudflare MX still present alongside self-hosted MX | Email Routing not disabled | Disable Email Routing in Cloudflare dashboard |

## 7. Gmail Spam Investigation

If Mailgun log shows `250 Great success` but user says not arriving:

```bash
# The email IS in Gmail. User must check:
# 1. Spam folder (search: from:yourdomain.com)
# 2. Promotions tab
# 3. Search all mail: "yourdomain.com"
```

The user needs to **mark as "Not spam"** if found in spam. This trains Gmail's filter for future deliveries.
