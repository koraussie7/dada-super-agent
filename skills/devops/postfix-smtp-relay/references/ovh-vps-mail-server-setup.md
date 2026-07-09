# OVH VPS Mail Server Setup — Full Chain

Complete setup of Postfix + Dovecot + Mailgun relay on an OVH VPS (15.204.211.233) for domain email forwarding.

## Architecture

```
External sender → DNS MX → OVH VPS:25 (Postfix)
  → virtual alias admin@domain.com → local user kbizmail
    → .forward → koraussie@gmail.com
      → Mailgun SMTP relay → Gmail ✅
```

## DNS Configuration (Cloudflare Dashboard)

**Order matters:** Add the A record FIRST, then MX.

### 1. A Record (mail subdomain)
```
Type: A
Name: mail
Value: 15.204.211.233   (or your OVH VPS IP)
Proxy: DNS only (gray cloud)
```

### 2. MX Record (root domain)
```
Type: MX
Name: @
Value: mail.yourdomain.com
Priority: 10
Proxy: DNS only
```

### 3. SPF TXT Record
```
Type: TXT
Name: @
Value: v=spf1 ip4:15.204.211.233 include:mailgun.org ~all
```

> If you also use **Cloudflare Email Routing**, disable it first (Dashboard → Email → Disable) — otherwise its auto-managed MX records conflict with your custom MX.

## OVH PTR (rDNS) Configuration

OVH auto-assigns a PTR like `vps-6fc99282.vps.ovh.us`. This causes two problems:
1. Postfix logs show `warning: hostname vps-6fc99282.vps.ovh.us does not resolve to address 15.204.211.233`
2. Some mail servers reject or delay delivery due to PTR/hostname mismatch

**Fix via OVH Control Panel:**
1. Log in to [ovh.com](https://ovh.com)
2. Go to **Bare Metal Cloud → VPS → your VPS → Network → Reverse DNS**
3. Set PTR to: `mail.yourdomain.com`

## Postfix Installation

```bash
# Install
DEBIAN_FRONTEND=noninteractive apt-get install -y postfix dovecot-core dovecot-imapd mailutils libsasl2-modules

# If dpkg was interrupted:
dpkg --configure -a
```

## Postfix Configuration

### Domain & Hostname
```bash
postconf -e "myhostname = mail.yourdomain.com"
postconf -e "mydomain = yourdomain.com"
postconf -e "myorigin = \$mydomain"
```

### Inbound (accept email for your domain)
```bash
postconf -e "virtual_alias_domains = yourdomain.com"
echo "admin@yourdomain.com koraussie@gmail.com" > /etc/postfix/virtual
postmap /etc/postfix/virtual
```

Or with local user + `.forward` chain:
```bash
useradd -m -s /bin/bash kbizmail
echo "admin@yourdomain.com kbizmail" >> /etc/postfix/virtual
postmap /etc/postfix/virtual
echo "koraussie@gmail.com" > /home/kbizmail/.forward
chown kbizmail:kbizmail /home/kbizmail/.forward
chmod 644 /home/kbizmail/.forward
```

### Outbound (Mailgun relay)
```bash
echo "[smtp.mailgun.org]:587 postmaster@yourmailgundomain.com:SMTP_PASSWORD" > /etc/postfix/sasl_passwd
chmod 600 /etc/postfix/sasl_passwd
postmap /etc/postfix/sasl_passwd

postconf -e "relayhost = [smtp.mailgun.org]:587"
postconf -e "smtp_sasl_auth_enable = yes"
postconf -e "smtp_sasl_password_maps = hash:/etc/postfix/sasl_passwd"
postconf -e "smtp_sasl_security_options = noanonymous"
postconf -e "smtp_tls_security_level = encrypt"
postconf -e "smtp_tls_CAfile = /etc/ssl/certs/ca-certificates.crt"

# sender_canonical — rewrite envelope sender to relay-authorized domain
cat > /etc/postfix/sender_canonical << 'EOF'
/.+/    postmaster@yourmailgundomain.com
EOF
postmap /etc/postfix/sender_canonical
postconf -e "sender_canonical_maps = regexp:/etc/postfix/sender_canonical"
```

### ⚠️ SASL Authentication: "no mechanism available"

On a fresh Ubuntu 24.04 install, Mailgun SASL auth may fail with:
```
SASL authentication failed; cannot authenticate to server smtp.mailgun.org: no mechanism available
```

**Fix:** Ensure both `libsasl2-modules` is installed AND `smtp_sasl_security_options` is set:
```bash
apt-get install -y libsasl2-modules
postconf -e "smtp_sasl_security_options = noanonymous"
postfix reload
```

### Firewall
```bash
ufw allow 25/tcp comment 'SMTP'
ufw allow 143/tcp comment 'IMAP'
ufw allow 993/tcp comment 'IMAPS'
ufw allow 587/tcp comment 'Submission'
```

### Reload
```bash
postfix reload
```

## Verification

### External SMTP test (simulate an external sender)
```bash
echo -e "EHLO test.com\nMAIL FROM:<verify@external.com>\nRCPT TO:<admin@yourdomain.com>\nDATA\nFrom: Test <verify@external.com>\nTo: admin@yourdomain.com\nSubject: External Test\n\nTest body\n.\nQUIT" | nc -w 5 YOUR_SERVER_IP 25
```
Expected:
```
220 mail.yourdomain.com ESMTP
250 2.1.0 Ok
250 2.1.5 Ok
354 End data with <CR><LF>.<CR><LF>
250 2.0.0 Ok: queued as XXXXXX
```

### Check mail log
```bash
tail -f /var/log/mail.log
```
Look for:
- `status=sent (250 2.0.0 OK ... gsmtp)` → ✅ Delivered to Gmail
- `status=bounced (550-5.7.26 ... did not pass SPF)` → ❌ SPF missing
- `SASL authentication failed` → ❌ Mailgun credentials or SASL modules

## Gmail Deliverability Issues

### Symptom: Test emails arrive but real external emails don't
If Postfix and Mailgun relay work for test emails but emails from a specific sender (e.g., Airwallex) never arrive:

- **The sender may have sent before your MX change** — emails were delivered to the old MX (Cloudflare/other) and silently dropped. Ask the sender to resend.
- **The sender uses DMARC** — this is fine as long as they send FROM their own servers. Your Postfix just receives and forwards; DMARC is checked on the original sender's domain, not yours.
- **SPF for your domain must include your server IP** — otherwise Gmail rejects forwarded emails with `SPF [yourdomain.com] with ip: [YOUR_IP] = did not pass`

### SPF Debugging
When Gmail says `SPF [domain] with ip: [IP] = did not pass`, the domain in brackets is the **envelope sender domain** (set by `sender_canonical` or `myorigin`), not the recipient domain:
- If `myorigin = yourdomain.com` → add `ip4:YOUR_IP` to yourdomain.com's SPF
- If sender_canonical rewrites to `postmaster@mailgunrelay.com` → mailgunrelay.com's SPF must include `include:mailgun.org`
