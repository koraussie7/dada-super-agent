---
name: postfix-smtp-relay
description: Postfix mail server — outbound SMTP relay (Mailgun/SendGrid/Gmail SMTP) AND/OR inbound mail server with Dovecot IMAP, direct-to-Gmail forwarding, and self-hosted mailbox hosting.
tags: [postfix, smtp, mailgun, email, relay, sasl, dovecot, imap, mail-server]
---

# Postfix Mail Server

Two modes depending on the user's need:

1. **Outbound SMTP Relay** — relay outgoing email through an external provider (Mailgun, SendGrid, Gmail SMTP, etc.) for transactional email (notifications, password resets, contact forms).
2. **Inbound Mail Server** — receive email for your own domain, store locally (Dovecot IMAP), and/or forward to Gmail. Covers: Postfix virtual domains, Dovecot IMAP, direct-to-Gmail forwarding, SPF/DKIM configuration, and migration from Cloudflare Email Routing.

## When to Load

- User says "add mail server", "install postfix", "set up email sending"
- Application needs to send transactional emails (notifications, password resets, alerts)
- User provides Mailgun/SendGrid/Gmail SMTP credentials
- User asks for contact form email delivery
- **Inbound**: User says "set up mail server for my domain", "receive email at my domain", "build a mail server", "install dovecot"
- **Forwarding**: User wants "forward [domain] email to Gmail" via self-hosted Postfix (not Cloudflare Email Routing)
- **Discovery/Audit**: User says "there's a mail server running" or "check mail on server X" — investigate an existing Postfix+Dovecot installation without documentation

## Mail Server Discovery & Audit

When the user reports a mail server is running on a server (or you find ports 25/143/993 open), trace the full configuration systematically. Use this pattern:

### 1. Confirm the stack

```bash
# Quick port scan from local
timeout 10 nc -zv <IP> 993 2>&1   # IMAPS
timeout 10 nc -zv <IP> 143 2>&1   # IMAP
timeout 10 nc -zv <IP> 25 2>&1    # SMTP

# SSH to the server and check
ssh -p <port> user@<IP>

# Check what's listening on mail ports
ss -tlnp | grep -E ':25|:143|:465|:587|:993'

# Check if Postfix/Dovecot are on the host OR in Docker
docker ps --format '{{.Names}} {{.Image}} {{.Status}}'
```

### 2. Read Postfix config

```bash
# Main config
cat /etc/postfix/main.cf

# Key fields to check:
#   myhostname / mydomain     — sending identity
#   relayhost                 — outbound relay target (empty = direct delivery)
#   smtp_sasl_auth_enable     — is relay authenticated?
#   sender_canonical_maps     — envelope sender rewrite
#   virtual_alias_domains     — inbound domains handled locally
#   virtual_alias_maps        — email forwarding rules
#   smtp_sasl_password_maps   — relay credentials
#   mynetworks                — allowed relay clients

# SASL credentials (relay auth)
sudo cat /etc/postfix/sasl_passwd

# Sender canonical (envelope rewrite)
sudo cat /etc/postfix/sender_canonical

# Virtual aliases (local delivery / forwarding)
sudo cat /etc/postfix/virtual
```

### 3. Read Dovecot config

```bash
# Main config
cat /etc/dovecot/dovecot.conf

# Auth mechanism
cat /etc/dovecot/conf.d/10-auth.conf | grep -v '^#' | grep -v '^$'

# Check auth backend: PAM (system users) vs SQL vs passwd-file
# PAM = auth-system.conf.ext (uses system user credentials for IMAP)
# This means IMAP login = SSH system user + password

# Mail location format
cat /etc/dovecot/conf.d/10-mail.conf | grep -v '^#' | grep -v '^$'
# mbox: ~/mail:INBOX=/var/mail/%u  → /var/mail/<username>
# Maildir: ~/Maildir               → /home/<user>/Maildir/

# Available auth configs
ls /etc/dovecot/conf.d/
```

### 4. Test IMAP Login

```bash
# Plain text login (for debugging)
echo -e "a1 LOGIN <username> <password>\na2 LIST \"\" \"*\"\na3 LOGOUT" | nc -w 3 <IP> 143

# IMAPS (TLS)
echo -e "a1 LOGIN <username> <password>\na2 LIST \"\" \"*\"\na3 LOGOUT" | openssl s_client -connect <IP>:993 -quiet 2>/dev/null

# Check for messages
echo -e "a1 LOGIN <user> <pass>\na2 EXAMINE INBOX\na3 LOGOUT" | openssl s_client -connect <IP>:993 -quiet 2>/dev/null
# → "0 EXISTS" means empty mailbox
```

### 5. Check Mailboxes & Delivery

```bash
# Local mbox files
ls -la /var/mail/
# 0 bytes = no mail received

# Check Postfix log for delivery history
sudo tail -30 /var/log/mail.log
# Look for: status=sent, status=bounced, status=deferred

# Check DNS MX records for domain
dig mx <domain> +short
# If MX points to Mailgun (mxa.mailgun.org / mxb.mailgun.org) AND
# Postfix also has mailgun as relayhost → outbound-only relay setup
# The server never receives inbound mail for the domain
```

### 6. Determine Mode (Outbound vs Inbound)

Check these signals to classify the existing setup:

| Signal | Outbound-Only | Inbound Mail Server |
|--------|---------------|-------------------|
| `relayhost` | Set to Mailgun/SendGrid/etc. | Empty or local relay |
| `virtual_alias_domains` | Absent or forwards to Gmail | Maps to local user |
| `/var/mail/*` | 0-byte files (empty) | Contains mail |
| DNS MX record | Points to Mailgun | Points to server IP |
| Sender canonical | Present (rewrites to relay domain) | Absent or local domain |
| Docker postfix (PeerTube bundle) | Separate container, empty relay | N/A |

### 7. Capture Credentials

Add to memory:
```
VPS3 mail server:
  Postfix hostname: mail.kbizlink.com
  Domain: kbizlink.com
  Relay: Mailgun (postmaster@kbizhub.com / pass)
  Dovecot auth: PAM (system users)
  IMAP user: ubuntu / system-pass
  Sender canonical: /.+/ → postmaster@kbizhub.com
  Virtual alias: admin@kbizlink.com → user@gmail.com
```

## Inbound Mail Server (Self-Hosted + Dovecot IMAP)

Set up Postfix to receive email for your own domain, store in local mailboxes, and optionally forward to Gmail. Works with Cloudflare DNS.

### Quick Setup

```bash
# 1. Install Dovecot (IMAP server)
apt-get install -y dovecot-imapd dovecot-pop3d

# 2. Create a system user for mail
useradd -m -s /bin/bash dm082
# Set password for IMAP login:
echo "dm082:STRONG_PASSWORD" | chpasswd

# 3. Configure Postfix virtual domain
postconf -e "virtual_alias_domains = yourdomain.com"
echo "@yourdomain.com dm082" > /etc/postfix/virtual
postmap /etc/postfix/virtual
postfix reload

# 4. Set up Dovecot to read system mailboxes
sed -i 's|#mail_location = |mail_location = mbox:~:INBOX=/var/mail/%u|' /etc/dovecot/conf.d/10-mail.conf
systemctl restart dovecot

# 5. Open firewall ports
ufw allow 25/tcp comment 'SMTP'
ufw allow 143/tcp comment 'IMAP'
ufw allow 587/tcp comment 'SMTP Submission'
ufw allow 993/tcp comment 'IMAPS'

# 6. DNS: Set MX record to your server (via Cloudflare API or dashboard)
# MX: yourdomain.com → mail.yourdomain.com (priority 10)
# A:  mail.yourdomain.com → YOUR_SERVER_IP
# TXT: yourdomain.com → "v=spf1 mx ~all"
```

### Forwarding to Gmail (direct delivery, no relay)

After inbound Postfix is set up, you can forward all received email to a Gmail inbox:

```bash
# 7. Rewrite catch-all to Gmail instead of local delivery
echo "@yourdomain.com user@gmail.com" > /etc/postfix/virtual
postmap /etc/postfix/virtual

# 8. CRITICAL: Remove any relayhost (otherwise Postfix tries to relay through Mailgun/etc)
postconf -e "relayhost ="
postconf -e "smtp_sasl_auth_enable = no"
postfix reload
```

#### Hybrid Pattern: Cloudflare Email Routing for Inbound + Postfix for Outbound

When Cloudflare Email Routing handles inbound email (forwarding `@domain.com` → Gmail), Postfix only needs to handle **outbound** (relaying emails from applications/servers). In this setup:

- **No MX records point to your server** — Cloudflare's MX (`route1.mx.cloudflare.net`) handles inbound
- **Postfix remains for outbound** — `postfix` running with Mailgun/SendGrid/gateway relay OR direct sending
- **No virtual alias needed** in Postfix for that domain (Cloudflare handles the forwarding)
- **Outbound SPF must still be correct** — your server's IP needs authorization in the domain's SPF record for outbound emails to pass Gmail/Outlook checks

Postfix `virtual_alias_domains` can still include the domain for older setups, but if Cloudflare Email Routing is active, Postfix will never receive inbound mail for it — the MX records route directly to Cloudflare.

#### ⚠️ Critical: SPF fix for Gmail delivery

Gmail **requires** SPF/DKIM authentication. When Postfix forwards directly to Gmail, the envelope sender domain (Postfix's `myorigin`) must authorize the server IP. Two fixes:

**Fix A** (if server IP is not in SPF): Add server IP to the domain's SPF record:
```
v=spf1 include:mailgun.org ip4:YOUR_SERVER_IP ~all
```

**Fix B** (rewrite sender to a domain where SPF passes):
```bash
postconf -e "sender_canonical_maps = regexp:/etc/postfix/sender_canonical"
echo "/.+/    mailbox@yourdomain.com" > /etc/postfix/sender_canonical
postmap /etc/postfix/sender_canonical
```

#### ⚠️ Which domain's SPF to fix?

When Gmail says `SPF [privseai] with ip: [YOUR_IP] = did not pass`, the domain in brackets is the **envelope sender domain** (Postfix's `myorigin`), NOT the recipient domain or the virtual domain. This is the critical insight:

- If `myorigin = kbizhub.com` but you're forwarding `@yourdomain.com` → Gmail, Gmail checks SPF for **kbizhub.com**
- Fix A: Add `ip4:YOUR_IP` to **kbizhub.com**'s SPF record (not yourdomain.com's SPF)
- Fix B (sender_canonical): Rewrites the envelope sender to `mailbox@yourdomain.com`, so Gmail checks **yourdomain.com**'s SPF instead

To check current `myorigin`:
```bash
postconf myorigin
```

#### ⚠️ Stale relayhost from previous Mailgun setup

If Postfix was previously configured with Mailgun as an outbound relay, the `relayhost` and `smtp_sasl_auth_enable` settings persist even after you think you've switched to direct delivery. You MUST explicitly clear them:

```bash
postconf -e "relayhost ="
postconf -e "smtp_sasl_auth_enable = no"
postfix reload
```

Without this, Postfix continues trying to relay through Mailgun even for local virtual-domain forwarding. The log will show `deferred (SASL authentication failed; ...535 Authentication failed)` instead of direct delivery to Gmail's MX server.

**Test delivery:**
```bash
echo "Test forward" | mail -s "Forward Test" mailbox@yourdomain.com
# Check /var/log/mail.log for:
#   status=sent (250 2.0.0 OK ... gsmtp)  ← ✅ Delivered to Gmail
#   status=bounced (550-5.7.26 ... did not pass SPF) ← ❌ SPF issue
```

### Migration from Cloudflare Email Routing

If Cloudflare Email Routing was previously enabled:

```bash
# 1. Disable Email Routing (removes their MX records)
curl -s -X POST "https://api.cloudflare.com/client/v4/zones/$ZONE_ID/email/routing/disable" \
  -H "Authorization: Bearer $TOKEN"

# 2. Add your own MX + A records via Cloudflare DNS API
# See DNS section below

# 3. Verify MX resolution
host -t mx yourdomain.com
# → yourdomain.com mail is handled by 10 mail.yourdomain.com.
```

### IMAP Access

- **Host**: `mail.yourdomain.com` (or server IP)
- **Port**: 143 (STARTTLS) or 993 (IMAPS)
- **Username**: `dm082` (system username, not full email)
- **Password**: The one set via `chpasswd`
- **Server check**: `echo "a1 LOGIN dm082 password" | nc -w 3 localhost 143`

#### Forwarding Chain: Postfix Virtual → Local User → `.forward` → Relay

When forwarding email for a domain to Gmail, a reliable pattern is to chain virtual alias → local system user → `.forward` file → SMTP relay:

```bash
# 1. Create a dedicated system user for mail
useradd -m -s /bin/bash kbizmail

# 2. Set up virtual alias to deliver to local user
echo "admin@yourdomain.com kbizmail" >> /etc/postfix/virtual
postconf -e "virtual_alias_domains = ontvkorea.com yourdomain.com"
postmap /etc/postfix/virtual

# 3. Create .forward file to Gmail
echo "user@gmail.com" > /home/kbizmail/.forward
chown kbizmail:kbizmail /home/kbizmail/.forward
chmod 644 /home/kbizmail/.forward

# 4. Configure SMTP relay for outbound (Mailgun, etc.)
echo "[smtp.mailgun.org]:587 postmaster@yourrelaydomain.com:SMTP_PASS" > /etc/postfix/sasl_passwd
postconf -e "relayhost = [smtp.mailgun.org]:587"
postconf -e "smtp_sasl_auth_enable = yes"
postconf -e "smtp_sasl_password_maps = hash:/etc/postfix/sasl_passwd"

# 5. sender_canonical — rewrite envelope sender to relay-authorized domain
cat > /etc/postfix/sender_canonical << 'EOF'
/.+/    postmaster@yourrelaydomain.com
EOF
postmap /etc/postfix/sender_canonical
postconf -e "sender_canonical_maps = regexp:/etc/postfix/sender_canonical"

postfix reload
```

**Flow:**
```
admin@yourdomain.com → Postfix → virtual alias → kbizmail
  → .forward → user@gmail.com → Mailgun relay → Gmail
```

**Important:** sender_canonical rewrites only the **envelope sender** (Return-Path), not the `From:` header in the message body. Gmail sees the original `From:` header but checks SPF against the envelope sender domain. The rewrite domain must be authorized in SPF for the relay provider.

**Mail sent from this server** (via `mail` command or web app) gets rewritten to `postmaster@yourrelaydomain.com` by the sender_canonical regex `/.+/`. If you need to preserve the original sender for specific use cases, use a more specific regex.

**⚠️ `mail` command sends as current system user:** When testing with `echo "test" | mail -s "Subject" -a "From: admin@yourdomain.com" admin@yourdomain.com`, the `From:` header in the message body shows `root <postmaster@relaydomain.com>` because the envelope sender is rewritten by `sender_canonical` BUT the `mail` command still sets the system user's name as the display name. The Gmail recipient sees `root <postmaster@...>` — which looks like a system notification, not a proper forwarded email. Where possible, use `echo | mail -a "From: Admin <admin@yourdomain.com>"` to control the display name, or write a Python script that sets both envelope and header From properly.

#### Mailgun Custom Domain Limit

The Mailgun free tier allows only **1 custom domain** per account. When you hit:
```
Domain yourdomain.com can't be created. Domains limit of 1 has been exceeded for the account
```
you cannot add a second domain. Either:
- **Use the existing custom domain for relaying** — configure Postfix to relay through the existing domain's SMTP credentials, using `sender_canonical` to rewrite the envelope sender
- **Use Cloudflare Email Routing** as an alternative for inbound forwarding (free, no domain limit, but requires destination verification via email link)
- **Upgrade Mailgun tier** to increase the domain limit

#### Gmail Delivery with sender_canonical: Where the Email Actually Goes

When Postfix forwards via Mailgun relay with `sender_canonical` rewriting to `postmaster@relaydomain.com`:
- Mailgun logs show `status=sent (250 Great success)` — Mailgun successfully delivered to Gmail's MX
- The email arrives in **Gmail's spam folder** if:
  - The `From:` header and envelope sender domain mismatch
  - The sending domain (`relaydomain.com`) has low reputation
  - DKIM/SPF/DMARC are incomplete for the relay domain
- Fix: check Gmail spam folder, mark as "Not spam" to train the filter, and ensure complete DNS setup (DKIM, SPF, DMARC) for the relay domain

## Pitfalls (Inbound)

- **Port 25 already in use** by another Postfix instance → check with `ss -tlnp | grep :25`. Just configure the existing Postfix.
- **`/var/mail/USER` must be a FILE not a directory** → Postfix writes mbox format. `rm -rf /var/mail/USER && touch /var/mail/USER && chown USER:mail /var/mail/USER`
- **`.forward` file missing after cleanup** → When the local user's `.forward` file is deleted (e.g., during service reconfiguration or Mailgun removal), Postfix delivers to the local mailbox but never forwards. Check: `ls -la ~USER/.forward`. If missing, recreate: `echo "target@gmail.com" > ~USER/.forward && chown USER:USER ~USER/.forward && chmod 644 ~USER/.forward`.
- **Gmail rejects with "SPF did not pass"** → two causes: (a) Postfix still configured with a relayhost (check `postconf relayhost`), or (b) the envelope sender domain lacks SPF authorization for your IP. Fix: remove relayhost + add `ip4:YOUR_IP` to SPF.
- **Virtual alias test returns nothing** → use `postmap -s hash:/etc/postfix/virtual` to see the compiled map content.
- **Cloudflare Email Routing default "drop" rule cannot be deleted** → always create a NEW rule (with `priority: 1`) alongside it.

## Prerequisites

- Ubuntu/Debian server
- Port 25 checked: some VPS providers (OVH, DigitalOcean, AWS) block it. Verify: `timeout 5 bash -c 'echo "EHLO test" | nc -w 3 aspmx.l.google.com 25'`
- SMTP provider account with credentials:
  - **Mailgun**: SMTP login (email format like `postmaster@mg.yourdomain.com`) + SMTP password
  - **SendGrid**: `apikey` as username + API key as password
  - **Gmail**: full email + app password (requires 2FA + app-specific password)

## Installation

```bash
# Install Postfix + SASL support
DEBIAN_FRONTEND=noninteractive apt-get install -y postfix mailutils libsasl2-modules

# If dpkg was interrupted during previous install attempts:
dpkg --configure -a
```

## Provider SMTP Settings

| Provider | Server | Port | TLS | Username Format |
|----------|--------|------|-----|----------------|
| Mailgun | `smtp.mailgun.org` | 587 | STARTTLS | `postmaster@mg.yourdomain.com` (email format) |
| SendGrid | `smtp.sendgrid.net` | 587 | STARTTLS | `apikey` (literal string) |
| Gmail | `smtp.gmail.com` | 587 | STARTTLS | Full email (`user@gmail.com`) |
| AWS SES | `email-smtp.region.amazonaws.com` | 587 | STARTTLS | SMTP username from SES console |

## Configuration

### 1. Configure Postfix Main

```bash
# Set these via postconf:
postconf -e "myhostname = yourdomain.com"
postconf -e "mydomain = yourdomain.com"
postconf -e "myorigin = \$mydomain"
postconf -e "relayhost = [smtp.mailgun.org]:587"
postconf -e "smtp_sasl_auth_enable = yes"
postconf -e "smtp_sasl_security_options = noanonymous"
postconf -e "smtp_tls_security_level = encrypt"
postconf -e "smtp_tls_CAfile = /etc/ssl/certs/ca-certificates.crt"
postconf -e "mynetworks = 127.0.0.0/8"
postconf -e "inet_interfaces = all"
postconf -e "inet_protocols = ipv4"
```

### 2. Set SMTP Credentials

```bash
# WARNING: SMTP login MUST be an email address for Mailgun
# Hex-only strings like "24bda9c7-50ce399c" will fail with "Username not valid email address"
echo "[smtp.mailgun.org]:587 postmaster@sandboxXXXX.mailgun.org:YOUR_SMTP_PASSWORD" > /etc/postfix/sasl_passwd
chmod 600 /etc/postfix/sasl_passwd
postmap /etc/postfix/sasl_passwd

# Tell Postfix to use this map
postconf -e "smtp_sasl_password_maps = hash:/etc/postfix/sasl_passwd"
```

### 3. Firewall

```bash
# Allow SMTP outbound (port 25 may already be open for outbound)
ufw allow 25/tcp comment 'SMTP'
# Also open submission port if receiving mail:
ufw allow 587/tcp comment 'SMTP Submission'
```

### 4. Start Postfix

```bash
# Start the daemon
postfix start

# Or via systemd
systemctl start postfix

# After config changes, reload without stopping:
postfix reload

# Check status
postfix status
# Or: systemctl status postfix
```

## Docker Container Integration (Postfix as Host SMTP)

When Postfix runs on the **host** but application containers (Mastodon, Nextcloud, etc.) need to send email, the container connects to the host's Postfix.

### Step 1: Enable Submission Port (587)

```bash
# Uncomment submission service in /etc/postfix/master.cf
sed -i 's/^#submission inet/submission inet/' /etc/postfix/master.cf
sed -i 's/^#  -o syslog_name=postfix\/submission/  -o syslog_name=postfix\/submission/' /etc/postfix/master.cf
```

### Step 2: Add Docker Networks to mynetworks

Containers connect from Docker bridge IPs, not localhost:

```bash
postconf -e "mynetworks = 127.0.0.0/8, 172.25.0.0/16, 172.24.0.0/16"
postfix reload
```

### Step 3: Configure Application to Use Host Postfix

Inside the container, `localhost` refers to the container itself. Use the **Docker gateway IP** instead:

```bash
# Mastodon .env.production example
SMTP_SERVER=172.25.0.1    # Docker gateway IP, not localhost
SMTP_PORT=587
SMTP_FROM_ADDRESS=noreply@yourdomain.com
SMTP_AUTH_METHOD=none
```

### Step 4: Verify

```bash
docker exec <container> bin/rails runner -e production "
ActionMailer::Base.mail(from: 'noreply@domain.com', to: 'test@gmail.com', subject: 'Test', body: 'test').deliver_now
puts 'SUCCESS'
"
# Check /var/log/mail.log for status=sent (250 2.0.0 OK)
```

**⚠️ Pitfall — "Relay access denied":** Container IP not in Postfix's `mynetworks`. Add Docker subnets.

**⚠️ Pitfall — "Connection refused" on localhost:587:** From inside a container, `localhost` is the container's loopback. Use the Docker gateway IP (e.g. `172.25.0.1`).

## Direct Sending (No Relay)

Deliver directly to recipient MX servers without an external SMTP relay.

```bash
postconf -e "relayhost ="
postconf -e "smtp_sasl_auth_enable = no"
postfix reload
```

### DNS Requirements

Direct sending needs proper DNS for the sending domain:

| Record | Type | Value |
|--------|------|-------|
| `domain.com` | MX | `mail.domain.com` |
| `domain.com` | TXT | `v=spf1 mx ~all` |

Add via Cloudflare API (see `cloudflare` skill). Without SPF, Gmail/Outlook reject or spam-filter direct mail.

### When to Use

- Low volume (< 100/day) + clean server IP → ✅ Works
- Server IP unknown/blocked → ❌ Use SMTP relay (Mailgun/SendGrid)
- Production user-facing emails → ❌ Use SMTP relay

### Check Delivery

```bash
# /var/log/mail.log:
# status=sent (250 2.0.0 OK ... gsmtp)  ✅
# status=bounced (SPF did not pass)      ❌ Fix SPF
# status=deferred (Connection timed out) ❌ Port 25 blocked
```

## Mail Forwarding Debugging

When forwarded mail is not arriving at the destination (e.g., Gmail), use a systematic approach:
1. Verify DNS (MX + A records for mail subdomain)
2. Test external SMTP acceptance with `nc` simulation
3. Trace the full Postfix forwarding chain (virtual alias → local user → `.forward` → relay)
4. Check Mailgun/SMTP provider delivery logs
5. Ask user to check Gmail spam folder

See `references/mail-forwarding-debug-workflow.md` for a complete step-by-step debugging workflow with exact commands.

## Verification

### Send Test Email

```bash
echo "Test email from $(hostname) - $(date)" | \
  mail -s "Test: Postfix SMTP Relay" \
  -r "postmaster@yourdomain.com" \
  your-email@gmail.com
```

### Check Mail Log

```bash
tail -20 /var/log/mail.log
```

### Interpret Log Output

```
status=sent (250 OK)                        → ✅ Delivered successfully
status=deferred (SASL authentication failed) → ❌ Bad credentials
status=deferred (Username not valid email)  → ❌ SMTP login is not in email format
status=deferred (Connection timed out)      → ❌ Port 587 blocked or provider unreachable
```

## Troubleshooting

### "535 Authentication failed"

- **Mailgun**: The SMTP password is different from the API key. The API key starts with `key-` or is a hex string. The SMTP password is set per-domain in Mailgun dashboard → Sending → Domains → [domain] → SMTP Credentials.
- **Gmail**: Must use an **app password** (not regular password). Requires 2FA enabled on the account.
- **Common mistake**: Using the API key as the SMTP password. These are different credentials.

#### Diagnosing Mailgun 535 Auth Failure — Sandbox vs Custom Domain

**Scenario**: Postfix is configured for Mailgun relay but keeps getting `535 Authentication failed`. The sasl_passwd has valid-looking sandbox credentials (e.g., `postmaster@sandbox3ca4e34677cf48a7a8b4c0a7ceee14b6.mailgun.org`), yet auth fails.

**Root cause**: The sandbox domain's SMTP credentials can't relay to arbitrary external recipients. The user may have a **custom domain** (e.g., `kbizhub.com`) in their Mailgun account that should be used instead, but Postfix still points to the sandbox.

**Diagnostic chain:**

```bash
# 0. Verify Postfix is actually sending vs doing local delivery
# If kbizlink.com is in virtual_alias_domains, Postfix resolves the alias
# BEFORE consulting the relay. Check:
postconf virtual_alias_domains
# If the domain is listed, Postfix expands the alias and delivers directly
# to Gmail/recipient MX, NOT through the Mailgun relay at all.
# The 535 error would only apply if there's NO virtual alias match.

# 1. Check which Mailgun credentials Postfix is using
cat /etc/postfix/sasl_passwd

# 2. Check what domains exist in the Mailgun account via API
API_KEY="your-mailgun-api-key"
curl -s -u "api:$API_KEY" "https://api.mailgun.net/v3/domains" | \
  jq '.items[] | {name, state, type}'
# → Look for a custom domain (type: "custom") — that's the one to use

# 3. Get the SMTP login for the custom domain
curl -s -u "api:$API_KEY" \
  "https://api.mailgun.net/v3/domains/kbizhub.com/credentials"
# → Returns login like "postmaster@kbizhub.com"

# 4. Reset the SMTP password for that login (API doesn't expose existing password)
curl -s -X PUT -u "api:$API_KEY" \
  "https://api.mailgun.net/v3/domains/kbizhub.com/credentials/postmaster%40kbizhub.com" \
  -d "password=NewStrongPassword123!"
# → {"message": "Password changed"}

# 5. Update Postfix sasl_passwd with the custom domain credentials
echo "[smtp.mailgun.org]:587 postmaster@kbizhub.com:NewStrongPassword123!" \
  > /etc/postfix/sasl_passwd
chmod 600 /etc/postfix/sasl_passwd
postmap /etc/postfix/sasl_passwd
postfix reload

# 6. Verify the relay works
echo "Test Mailgun relay" | mail -s "Relay Test" test@gmail.com
tail -5 /var/log/mail.log
# → Should show: status=sent (250 Great success)
```

**Key insight**: The sandbox credential string is syntactically valid but functionally restricted. Always check if the account has a custom domain before debugging the password itself. See the `mailgun-setup` skill and `references/mailgun-api-smtp-credentials.md` for full Mailgun API credential management.

### "501 Username used for auth is not valid email address"

The Mailgun SMTP login must be an **email address** format (e.g., `postmaster@mg.domain.com`). Hex-only strings or `apikey` literal won't work. Verify in Mailgun dashboard:
- **Correct**: `postmaster@sandbox3ca4e34677cf48a7a8b4c0a7ceee14b6.mailgun.org`
- **Wrong**: `24bda9c7-50ce399c` (hex SMTP login without @domain)

### Postfix "fatal: unable to create missing queue directories"

Postfix was installed but not properly configured. Fix:

```bash
dpkg --configure -a
DEBIAN_FRONTEND=noninteractive apt-get install --reinstall -y postfix
```

### Postfix fails with "unknown user name value: postfix"

The `postfix` system user doesn't exist. Create it:

```bash
useradd -r -s /bin/false postfix
groupadd -r postdrop
```

## Provider-Specific: Mailgun

### Getting SMTP Credentials

1. Log in to [app.mailgun.com](https://app.mailgun.com)
2. Go to **Sending** → **Domains**
3. Click your sending domain (or sandbox domain)
4. Under **SMTP Credentials**, find:
   - **SMTP Login**: `postmaster@sandboxXXXX.mailgun.org`
   - **Default Password**: Click to reveal, or **Reset Password** to create a new one
5. **API Key** (from Settings → API Keys) is NOT the SMTP password

#### ⚠️ Pitfall: Mailgun 2FA timing

Mailgun requires a **time-based 2FA code** (sent to email) during login. This code expires in **~1-2 minutes**. If you're using browser automation to log into Mailgun, the multi-step process (navigate → click login → type email → type password → wait for 2FA prompt → type code) is too slow — by the time you reach the 2FA input, the user-provided code has already expired.

**Avoid browser login for credential retrieval when possible.** See the API-based alternative below.

### Getting SMTP Credentials via API (Recommended for Automation)

If the user has their **Mailgun API Key** (from Settings → API Keys), you can create/reset SMTP credentials entirely via the API — no browser login needed. See `references/mailgun-api-smtp-credentials.md` for full endpoint details.

**Quick start:**

```bash
# Required: Mailgun API key + domain name
API_KEY="abec71d6c4d0992d6a57bee70fd49b8e-80ae0276-dd178b80"  # From Settings → API Keys
DOMAIN="mg.yourdomain.com"     # Your sending domain (e.g., sandboxXXXX.mailgun.org)

# Create a new SMTP credential + password in one call
curl -s -X POST "https://api.mailgun.net/v3/$DOMAIN/credentials" \
  --user "api:$API_KEY" \
  --data "login=postmaster@$DOMAIN" \
  --data "password=STRONG_PASSWORD_HERE"
# → Returns: {"message":"Created credentials: postmaster@domain"}

# List existing SMTP credentials
curl -s "https://api.mailgun.net/v3/$DOMAIN/credentials" \
  --user "api:$API_KEY"
# → Returns: {"items":[{"login":"postmaster@domain","created_at":"..."}]}

# Reset password for an existing credential
curl -s -X PUT "https://api.mailgun.net/v3/$DOMAIN/credentials/postmaster%40$DOMAIN" \
  --user "api:$API_KEY" \
  --data "password=NEW_STRONG_PASSWORD"
# → Returns: {"message":"Password has been reset", "status":200}
```

> **Note:** `%40` is the URL-encoded `@` in the login email. The API endpoint requires the login to be URL-encoded in the path.

**API Key formats accepted by Mailgun:**
| Format | Example |
|--------|---------|
| `key-` prefix + hex | `key-abcdef0123456789abcdef0123456789` |
| Pure hex (32 chars) | `abec71d6c4d0992d6a57bee70fd49b8e` |
| UUID-like with hyphens | `abec71d6c4d0992d6a57bee70fd49b8e-80ae0276-dd178b80` |

Auth is always `-u "api:VALUE"` regardless of format — don't add or remove the `key-` prefix manually.

This approach avoids browser 2FA entirely and works in automation.

### Adding a Custom Domain to Mailgun via API

If the user needs to move from a sandbox domain to a custom domain:

```bash
API_KEY="..."  # From Settings → API Keys
DOMAIN="mg.yourdomain.com"

# Add a custom domain
curl -s -X POST "https://api.mailgun.net/v3/domains" \
  --user "api:$API_KEY" \
  --data "name=$DOMAIN" \
  --data "smtp_password=STRONG_PASSWORD" \
  --data "wildcard=true" \
  --data "spam_action=tag"
# → Returns DNS records to configure (MX, TXT/SPF, CNAME, TXT/DKIM)

# Check domain verification status
curl -s --user "api:$API_KEY" \
  "https://api.mailgun.net/v3/domains/$DOMAIN"
# → state: "unverified" → "active" after DNS propagation (5-30+ min)
```

The response includes `sending_dns_records` and `receiving_dns_records` that must be configured at your DNS provider. After adding them, Mailgun auto-verifies within minutes to hours.

### Mailgun Sandbox Limitations

- Sandbox domains can only send to **authorized recipients** (5 max)
- Add authorized recipients in Mailgun dashboard → Sending → Domains → [sandbox domain] → Authorized Recipients
- For production, add a custom domain and verify it (add MX, TXT, and CNAME records)

### Mailgun API vs SMTP

| Credential | Purpose | Format |
|-----------|---------|--------|
| API Key | REST API calls (send via HTTP) | `key-xxxxxxxxxxxx` or hex string |
| SMTP Login | SMTP authentication | Email format only |
| SMTP Password | SMTP authentication | String (different from API key) |

## Pitfalls

- **dpkg interrupted**: If a previous Postfix install attempt was interrupted, always run `dpkg --configure -a` first
- **Mailgun sandbox domain**: Check authorized recipients before testing — sandbox domains reject unauthorized recipients
- **Postfix `status=deferred` doesn't mean failed forever**: Postfix retries deferred messages. Check the reason in the log line
- **Double authentication at Cloudflare/Relay layer**: Mailgun authenticates via SMTP AUTH. Cloudflare proxy doesn't affect SMTP traffic
- **The `smtp_tls_security_level = encrypt` option requires STARTTLS**: If the relay host doesn't support STARTTLS, mail will be deferred with a TLS error
