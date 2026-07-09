---
name: self-hosted-mail-server
description: Set up Postfix + Dovecot for a domain behind Cloudflare — virtual domains, IMAP, DNS records, Gmail forwarding, SPF/DKIM configuration, and Mailgun webhook capture.
---

# Self-Hosted Mail Server

Set up a Postfix + Dovecot mail server on Linux for receiving email at a custom domain managed by Cloudflare.

## When to Load

- User wants to receive email at a custom domain (@yourdomain.com)
- Need to bypass Cloudflare Email Routing limitations
- DM verification / account activation emails need to be captured
- Need IMAP access to a mailbox on the server

## Prerequisites

- Ubuntu/Debian server with root access
- Domain on Cloudflare (DNS managed via API token with `#dns_records:edit` + `#zone:edit`, OR manual dashboard access)
- Ports 25, 143, 587, 993 reachable from internet (check with `ufw` or `iptables`)
- Server IP with clean reputation (not blacklisted)
- For Gmail delivery: an SMTP relay (Mailgun, SendGrid) OR proper PTR/rDNS set by hosting provider

### OVH VPS Specifics

OVH US servers (15.204.x.x range) use **SSH on port 2222** instead of 22:
```bash
ssh -p 2222 ubuntu@YOUR_IP
```

The default hostname is auto-generated (e.g., `vps-6fc99282.vps.ovh.us`). Set it:
```bash
sudo hostnamectl set-hostname mail.yourdomain.com
sudo postconf -e "myhostname = mail.yourdomain.com"
```

PTR record is pre-set by OVH to the default hostname. To change PTR:
- OVH Control Panel → Server → Network → Reverse DNS
- Set to `mail.yourdomain.com`

## Step-by-Step Setup

### 1. Install Packages

```bash
apt-get update
apt-get install -y postfix dovecot-imapd dovecot-pop3d
```

### 2. Create Mailbox User

```bash
# Create system user for receiving mail
useradd -m -s /bin/bash dm082
passwd -l dm082  # Lock password, mail still works

# Create mbox file (NOT directory!)
touch /var/mail/dm082
chown dm082:mail /var/mail/dm082
chmod 660 /var/mail/dm082
```

### 3. Configure Postfix

```bash
# Set up virtual alias domain + catch-all forward
postconf -e "virtual_alias_domains = yourdomain.com"
echo "@yourdomain.com dm082" > /etc/postfix/virtual
postmap /etc/postfix/virtual

# For forwarding to external email (e.g., Gmail):
echo "@yourdomain.com user@gmail.com" > /etc/postfix/virtual
postmap /etc/postfix/virtual

# For local delivery (Dovecot mailbox):
postconf -e "relayhost ="
echo "@yourdomain.com dm082" > /etc/postfix/virtual
postmap /etc/postfix/virtual

# For forwarding to Gmail WITHOUT external relay (direct SMTP):
# ⚠️ Requires PTR record on YOUR_SERVER_IP pointing to your domain
postconf -e "relayhost ="
echo "@yourdomain.com user@gmail.com" > /etc/postfix/virtual
postmap /etc/postfix/virtual
postconf -e "sender_canonical_maps = regexp:/etc/postfix/sender_canonical"
echo "/.+/    dm082@yourdomain.com" > /etc/postfix/sender_canonical
postmap /etc/postfix/sender_canonical

# For forwarding to Gmail VIA Mailgun relay (bypasses PTR requirement):
apt-get install -y libsasl2-modules
echo "[smtp.mailgun.org]:587 postmaster@mg.yourdomain.com:MAILGUN_PASSWORD" > /etc/postfix/sasl_passwd
chmod 600 /etc/postfix/sasl_passwd
postmap /etc/postfix/sasl_passwd
postconf -e "relayhost = [smtp.mailgun.org]:587"
postconf -e "smtp_sasl_auth_enable = yes"
postconf -e "smtp_sasl_password_maps = hash:/etc/postfix/sasl_passwd"
postconf -e "smtp_sasl_security_options = noanonymous"    # CRITICAL: prevents "no mechanism available"
postconf -e "smtp_tls_security_level = encrypt"
postconf -e "smtp_tls_CAfile = /etc/ssl/certs/ca-certificates.crt"
postconf -e "sender_canonical_maps = regexp:/etc/postfix/sender_canonical"
echo '/.+/    postmaster@mg.yourdomain.com' > /etc/postfix/sender_canonical
postmap /etc/postfix/sender_canonical

postfix reload
```

### 4. Configure Dovecot

```bash
# Set mail location to mbox format
sed -i 's|#mail_location = |mail_location = mbox:~:INBOX=/var/mail/%u|' \
  /etc/dovecot/conf.d/10-mail.conf

systemctl restart dovecot
```

### 5. Set IMAP Password

```bash
echo "dm082:password123" | chpasswd
```

### 6. Open Firewall Ports

```bash
ufw allow 25/tcp comment 'SMTP'
ufw allow 143/tcp comment 'IMAP'
ufw allow 587/tcp comment 'SMTP Submission'
ufw allow 993/tcp comment 'IMAPS'
```

### 7. Add DNS Records via Cloudflare API

**CRITICAL: The A record for `mail.yourdomain.com` MUST be DNS-only (gray cloud, `proxied: false`).** Cloudflare only proxies HTTP/S (ports 80/443). If proxied, SMTP on port 25 won't reach your server.

MX records are always DNS-only in Cloudflare — they cannot be proxied.

```bash
ZONE_ID="your-zone-id"
TOKEN="cfat_your-token"

# MX record pointing to mail subdomain
curl -s -X POST "https://api.cloudflare.com/client/v4/zones/$ZONE_ID/dns_records" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"type":"MX","name":"yourdomain.com","content":"mail.yourdomain.com","priority":10,"ttl":3600}'

# A record for mail subdomain
curl -s -X POST "https://api.cloudflare.com/client/v4/zones/$ZONE_ID/dns_records" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"type":"A","name":"mail","content":"YOUR_SERVER_IP","proxied":false,"ttl":3600}'

# SPF record
curl -s -X POST "https://api.cloudflare.com/client/v4/zones/$ZONE_ID/dns_records" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"type":"TXT","name":"yourdomain.com","content":"v=spf1 mx ~all","ttl":3600}'

# For forwarding from @otherdomain.com, add server IP to that domain's SPF:
# "v=spf1 include:mailgun.org ip4:YOUR_SERVER_IP ~all"
```

### 8. Disable Cloudflare Email Routing (if previously enabled)

```bash
curl -s -X POST "https://api.cloudflare.com/client/v4/zones/$ZONE_ID/email/routing/disable" \
  -H "Authorization: Bearer $TOKEN"
```

## Gmail Forwarding with SPF Fix

When forwarding to Gmail, the sender domain's SPF must authorize your server IP. Otherwise Gmail rejects with:

```
550-5.7.26 Gmail requires all senders to authenticate with either SPF or DKIM.
SPF [senderdomain] with ip: [YOUR_IP] = did not pass
```

**Fix**: Add `ip4:YOUR_SERVER_IP` to the sender domain's SPF record.

```bash
# Update existing SPF to include your server
curl -s -X PUT "https://api.cloudflare.com/client/v4/zones/$ZONE_ID/dns_records/$SPF_RECORD_ID" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"type":"TXT","name":"senderdomain.com","content":"v=spf1 include:mailgun.org ip4:YOUR_SERVER_IP ~all","ttl":3600}'
```

Also set `sender_canonical_maps` to rewrite the envelope sender to a @yourdomain.com address that passes SPF (since MX record authorizes your server).

## Testing

### Basic internal test
```bash
echo "Test $(date)" | mail -s "Mail Server Test" dm082@yourdomain.com
tail -10 /var/log/mail.log | grep 'to=<\|status='
```

### External SMTP simulation (from another server)
```bash
python3 -c "
import smtplib
from email.message import EmailMessage
msg = EmailMessage()
msg['From'] = 'tester@external.com'
msg['To'] = 'dm082@yourdomain.com'
msg['Subject'] = 'External test'
msg.set_content('Test from external sender')
with smtplib.SMTP('YOUR_SERVER_IP', 25, timeout=10) as s:
    s.ehlo('external.com')
    s.send_message(msg)
    print('Sent OK')
"
```

Check the log on the mail server:
```bash
tail -5 /var/log/mail.log | grep -E 'to=<\|status='
```

Expect: `status=sent (250 Great success)` if forwarded via relay, or `delivered to mailbox` if local delivery.

### Check DNS propagation
```bash
dig MX yourdomain.com @8.8.8.8 +short           # Should show mail.yourdomain.com
dig A mail.yourdomain.com @8.8.8.8 +short        # Should show YOUR_SERVER_IP (not Cloudflare IP)
```

# Test IMAP
echo -e "a1 LOGIN dm082 password\na2 SELECT INBOX\na3 FETCH 1:* (FLAGS BODY[HEADER.FIELDS (SUBJECT FROM)])\na4 LOGOUT" | nc -w 3 localhost 143

# Verify DNS
host -t mx yourdomain.com
host mail.yourdomain.com
```

## IMAP Client Connection

| Setting | Value |
|---------|-------|
| Server | mail.yourdomain.com |
| Port | 143 (STARTTLS) or 993 (IMAPS) |
| Username | dm082 |
| Password | as set via `chpasswd` |

## Pitfalls

### Port 25 already in use
Postfix may already be installed. Check with `ss -tlnp | grep :25`. Do NOT install a second MTA — reconfigure the existing one.

### /var/mail/user must be a FILE, not directory
Postfix's local delivery agent uses mbox format by default. If you created a directory (`mkdir /var/mail/dm082`), delivery fails with `cannot open file: Is a directory`. Fix:
```bash
rm -rf /var/mail/dm082
touch /var/mail/dm082 && chown dm082:mail /var/mail/dm082 && chmod 660 /var/mail/dm082
```

### Mailgun relayhost interferes with forwarding
If Postfix has `relayhost = [smtp.mailgun.org]:587`, outgoing mail (including forwards) goes through Mailgun's SASL auth, which fails if credentials are bad.
**Fix**: Clear the relayhost: `postconf -e "relayhost ="`

### Gmail rejects forwarded mail with SPF fail
See "Gmail Forwarding with SPF Fix" above. The envelope sender domain must authorize your server IP.

### Cloudflare Email Routing must be disabled before switching to custom MX
If previously enabled, the old MX records (route1/2/3.mx.cloudflare.net) may linger. Disable via API, then add your own MX.

### DNS propagation delay after MX change
After changing MX records (or enabling Email Routing), external senders like Gmail or Airwallex may still use cached DNS for up to 24-48 hours. Test by sending from a different email provider (Naver, Daum, Yahoo) to confirm the server receives mail.

### Mailgun relay SASL "no mechanism available"
Postfix needs `libsasl2-modules` installed AND `smtp_sasl_security_options = noanonymous` to authenticate to Mailgun. Without both, Postfix refuses to use PLAIN/LOGIN mechanisms and fails with `SASL authentication failed: no mechanism available`.

### Stale Mailgun credentials after password reset
When resetting the Mailgun SMTP password via API, update `/etc/postfix/sasl_passwd` immediately and run `postmap /etc/postfix/sasl_passwd; postfix reload`.

### Host Postfix + Docker Postfix Coexistence (PeerTube Pattern)

When a Docker Compose app (like PeerTube) bundles its own Postfix container (`mwader/postfix-relay`), it runs **alongside** a host Postfix on the same server. They coexist without port conflict because:

| Component | Port | Config | Purpose |
|-----------|------|--------|---------|
| Host Postfix | 25 (all interfaces) | `/etc/postfix/main.cf` | Outbound relay via Mailgun SASL, virtual alias forwarding |
| Docker Postfix | (container-internal only) | `/etc/postfix/main.cf` inside container | App-internal mail relay for PeerTube notifications |

The Docker Postfix uses `mynetworks_style = host` (trusts Docker host) and binds NO host ports — it's only reachable from other containers on the Docker network. The host Postfix handles all external SMTP (port 25).

**Diagnostic commands:**
```bash
# Who owns port 25?
sudo ss -tlnp | grep ':25'
# → "smtpd" PID from host Postfix master process

# Is Docker Postfix listening on any port?
docker port peertube-postfix-1
# → (empty — no host port mapping)

# Check which process holds port 25
sudo ss -tlnp | grep ':25' | grep -oP 'pid=\K\d+'
# → Verify it's the host's smtpd, not Docker's
```

**Key insight:** The Docker Postfix's `relayhost` config is typically empty (it delivers directly), while the host Postfix uses Mailgun. Outgoing emails from the Docker Postfix go directly to the recipient's MX server with the container's hostname, which may cause deliverability issues. For reliable delivery, either:
- Configure the Docker Postfix to relay through the host Postfix (set `relayhost = [127.0.0.1]:25` in Docker Postfix)
- Or configure host Postfix to relay Docker Postfix emails through Mailgun (they already share the same sender_canonical rewrite if Docker Postfix uses the host's `/etc/postfix/sender_canonical`)

## Capturing Verification Codes from Mailgun Webhook

When using Mailgun for a domain (e.g., kbizhub.com), incoming verification emails are captured by the Mailgun webhook. The webhook stores emails as JSON files:

```bash
# List captured emails
ls -lt /var/log/mailgun-emails/*.json

# Extract verification codes from DM (Dailymotion) emails
python3 -c "
import json, glob, re
for f in sorted(glob.glob('/var/log/mailgun-emails/*.json')):
    with open(f) as fh:
        d = json.load(fh)
    subj = d.get('subject', '')
    body = d.get('body-plain', '')
    codes = re.findall(r'\b(\d{6})\b', subj + ' ' + body)
    if codes:
        print(f'Code: {codes[0]} — {subj}')
"
```

The webhook runs as: `python3 /root/.hermes/hermes-agent/mailgun_webhook.py 8088`

## Changing Dailymotion Account Email via API

To change a Dailymotion account's email (e.g., for activation verification):

```bash
# Get token
DM_TOKEN=$(curl -s -X POST "https://api.dailymotion.com/oauth/token" \
  -d "client_id=DM_CLIENT_ID" \
  -d "client_secret=DM_CLIENT_SECRET" \
  -d "grant_type=password" \
  -d "username=current@email.com" \
  -d "password=password" \
  -d "scope=manage_videos email" | python3 -c "import json,sys; print(json.load(sys.stdin).get('access_token',''))")

# Change email (may send verification to new address)
curl -s -X POST "https://api.dailymotion.com/me" \
  -H "Authorization: Bearer $DM_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"email":"new@yourdomain.com"}'

# Verify change
curl -s -H "Authorization: Bearer $DM_TOKEN" \
  "https://api.dailymotion.com/me?fields=id,username,email,status"
```

Note: Email verification may not be automatically triggered via API. The user may need to log in to the Dailymotion website to trigger a verification resend.
