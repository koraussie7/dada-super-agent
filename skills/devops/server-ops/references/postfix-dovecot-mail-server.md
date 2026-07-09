# Postfix + Dovecot Mail Server Setup

Set up a self-hosted email server with Postfix (SMTP) and Dovecot (IMAP) for a custom domain, with Cloudflare DNS.

## Quick Install (Ubuntu/Debian)

```bash
# Install packages
apt-get update && apt-get install -y postfix dovecot-imapd dovecot-pop3d

# During Postfix install, select "Internet Site" and enter your primary domain
```

## Postfix Configuration

### Virtual Domain (receive mail for a domain)

```bash
# 1. Create a local system user for mail
useradd -m -s /bin/bash dm082
passwd -l dm082                            # lock login password
echo "dm082:mypassword" | chpasswd          # set IMAP password

# 2. Configure virtual alias domain
postconf -e "virtual_alias_domains = yourdomain.com"
echo "@yourdomain.com dm082" > /etc/postfix/virtual
postmap /etc/postfix/virtual               # build hash map
postfix reload

# 3. Verify mailbox file exists (mbox format)
touch /var/mail/dm082
chown dm082:mail /var/mail/dm082
chmod 660 /var/mail/dm082
# ⚠️ /var/mail/dm082 must be a FILE, not a directory!
# If it's a directory, Postfix logs: "cannot open file: Is a directory"
```

### Check current config
```bash
postconf -n | grep -E 'virtual|mydestination|mydomain|myhostname|inet_interfaces'
```

### Test local delivery
```bash
echo "test body" | mail -s "Test" dm082@yourdomain.com
# Check /var/log/mail.log for delivery status
# Expected: "status=sent (delivered to mailbox)"
```

## Dovecot Configuration

### Mail location (mbox format)
```bash
# /etc/dovecot/conf.d/10-mail.conf
mail_location = mbox:~:INBOX=/var/mail/%u
```

### Set user password for IMAP login
```bash
echo "dm082:password" | chpasswd
```

### Verify IMAP works
```bash
echo "a1 LOGIN dm082 password" | nc -w 3 localhost 143
# Expected: "a1 OK [CAPABILITY ...] Logged in"

# Read test email via IMAP
echo -e "a1 LOGIN dm082 password\na2 SELECT INBOX\na3 FETCH 1:* (FLAGS BODY[HEADER.FIELDS (SUBJECT FROM)])\na4 LOGOUT" | nc -w 3 localhost 143
```

### SSL
Dovecot auto-generates a self-signed cert at `/etc/ssl/certs/ssl-cert-snakeoil.pem` on install. For IMAPS (port 993) this works but clients will show a cert warning. For production, use Let's Encrypt.

## Cloudflare DNS Setup

### Disable Cloudflare Email Routing first
```bash
# Email Routing MX records conflict with self-hosted MX
curl -s -X POST "https://api.cloudflare.com/client/v4/zones/$ZONE_ID/email/routing/disable" \
  -H "Authorization: Bearer $CF_TOKEN"
```

### Add DNS records via Cloudflare API
```bash
ZONE_ID="your-zone-id"
CF_TOKEN="cfat_..."

# 1. A record for mail subdomain (unproxied — mail needs direct IP access)
curl -s -X POST "https://api.cloudflare.com/client/v4/zones/$ZONE_ID/dns_records" \
  -H "Authorization: Bearer $CF_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"type":"A","name":"mail","content":"YOUR_SERVER_IP","proxied":false,"ttl":3600}'

# 2. MX record pointing to mail subdomain
curl -s -X POST "https://api.cloudflare.com/client/v4/zones/$ZONE_ID/dns_records" \
  -H "Authorization: Bearer $CF_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"type":"MX","name":"yourdomain.com","content":"mail.yourdomain.com","priority":10,"ttl":3600}'

# 3. SPF record (authorize this mail server)
curl -s -X POST "https://api.cloudflare.com/client/v4/zones/$ZONE_ID/dns_records" \
  -H "Authorization: Bearer $CF_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"type":"TXT","name":"yourdomain.com","content":"v=spf1 mx ~all","ttl":3600}'
```

### ⚠️ Critical: MX records MUST be unproxied (grey cloud)
Cloudflare proxy (orange cloud) only works for HTTP(S). Mail uses SMTP (port 25) which Cloudflare does NOT proxy. The A record for `mail.yourdomain.com` must have `proxied: false`.

## Firewall

```bash
ufw allow 25/tcp  comment 'SMTP'
ufw allow 143/tcp comment 'IMAP'
ufw allow 587/tcp comment 'SMTP Submission'
ufw allow 993/tcp comment 'IMAPS'
```

## Verification Checklist

- [ ] `host -t mx yourdomain.com` — returns `10 mail.yourdomain.com.`
- [ ] `host mail.yourdomain.com` — returns server IP
- [ ] Port 25 reachable from outside: `timeout 5 bash -c 'echo > /dev/tcp/IP/25'`
- [ ] Port 143 reachable from outside: `timeout 5 bash -c 'echo > /dev/tcp/IP/143'`
- [ ] IMAP login works: `echo "a1 LOGIN user pass" | nc -w 3 IP 143` → "Logged in"
- [ ] External email delivery: send from gmail/yahoo to user@yourdomain.com, check `mail -u dm082`

## Known Pitfalls

### Port 25 pre-occupied
Check if Postfix/exim/sendmail already runs:
```bash
ss -tlnp | grep :25
```
If another MTA is running, decide whether to stop/remove it or configure it instead.

### /var/mail/USER must be a FILE
Postfix mbox format requires the mailbox to be a regular file, not a directory. Fix: `rm -rf /var/mail/dm082 && touch /var/mail/dm082 && chown dm082:mail /var/mail/dm082`.

### ISP blocks port 25
Many residential/cloud providers block outbound port 25 (spam prevention). Inbound may also be blocked. Test with: `timeout 5 bash -c 'echo > /dev/tcp/YOUR_IP/25'` from outside. If blocked, you need a relay service (Mailgun, SendGrid) or a different hosting provider.

### SPF/DKIM/DMARC
Without SPF, external mail servers may reject or spam-flag emails from your domain. The minimal SPF record is `v=spf1 mx ~all`. For DKIM, generate a keypair and add a DKIM TXT record.
