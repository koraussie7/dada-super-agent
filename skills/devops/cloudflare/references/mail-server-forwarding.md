# Self-Hosted Mail Server with Postfix + Mailgun Forwarding

Set up a Postfix mail server on a VPS to receive mail for a domain and forward to an external inbox (Gmail) via Mailgun SMTP relay.

## When to Use

- Cloudflare Email Routing verification fails (no confirmation email arrives)
- Need SMTP relay to deliver forwarded mail to Gmail (avoids PTR/DMARC issues)
- Full control over mail handling

## Prerequisites

- Ubuntu 24.04 VPS with port 25 open
- Domain with Cloudflare DNS access
- Mailgun account with custom domain (e.g., `kbizhub.com`)

---

## 1. Install Mail Server

```bash
apt-get update
apt-get install -y postfix dovecot-core dovecot-imapd mailutils libsasl2-modules
```

## 2. Configure Postfix

```bash
postconf -e 'myhostname = mail.yourdomain.com'
postconf -e 'mydomain = yourdomain.com'
postconf -e 'myorigin = $mydomain'
postconf -e 'inet_interfaces = all'
postconf -e 'mynetworks = 127.0.0.0/8'
postconf -e "virtual_alias_domains = yourdomain.com"
postconf -e "virtual_alias_maps = hash:/etc/postfix/virtual"
```

## 3. Set Up Forwarding Alias

```bash
echo 'admin@yourdomain.com target@gmail.com' >> /etc/postfix/virtual
postmap /etc/postfix/virtual
postfix reload
```

## 4. Configure Mailgun SMTP Relay

Mailgun handles outbound delivery so forwarded mail arrives in Gmail (handles PTR, DKIM, SPF).

```bash
# Mailgun SMTP credentials
echo '[smtp.mailgun.org]:587 postmaster@mailgun-domain.com:SMTP_PASSWORD' > /etc/postfix/sasl_passwd
chmod 600 /etc/postfix/sasl_passwd
postmap /etc/postfix/sasl_passwd

postconf -e 'relayhost = [smtp.mailgun.org]:587'
postconf -e 'smtp_sasl_auth_enable = yes'
postconf -e 'smtp_sasl_password_maps = hash:/etc/postfix/sasl_passwd'
postconf -e 'smtp_sasl_security_options = noanonymous'
postconf -e 'smtp_tls_security_level = encrypt'
postconf -e 'smtp_tls_CAfile = /etc/ssl/certs/ca-certificates.crt'
```

### Critical: SASL Mechanism

Postfix needs `libsasl2-modules` installed AND `smtp_sasl_security_options = noanonymous` set for Mailgun's PLAIN auth to work. Without `noanonymous`, Postfix cannot negotiate the PLAIN mechanism and SASL auth fails with "no mechanism available".

### Sender Canonical Map

Mailgun only sends from domains in your Mailgun account. Rewrite the envelope sender:

```bash
echo '/.+/    postmaster@mailgun-domain.com' > /etc/postfix/sender_canonical
postmap /etc/postfix/sender_canonical
postconf -e 'sender_canonical_maps = regexp:/etc/postfix/sender_canonical'
```

## 5. Firewall

```bash
ufw allow 25/tcp comment 'SMTP'
ufw allow 143/tcp comment 'IMAP'
ufw allow 993/tcp comment 'IMAPS'
ufw allow 587/tcp comment 'Submission'
ufw reload
```

## 6. Cloudflare DNS Records

Configure in Cloudflare Dashboard (DNS-only / gray cloud for all mail records):

### A Record (mail subdomain — add FIRST)
```
Type: A
Name: mail
Value: YOUR_VPS_IP
Proxy: DNS only (gray cloud)
```

### MX Record (add SECOND — references the A record)
```
Type: MX
Name: @
Value: mail.yourdomain.com
Priority: 10
Proxy: DNS only (gray cloud)
```

### SPF Record (TXT — required by Gmail)
```
Type: TXT
Name: @
Value: v=spf1 ip4:YOUR_VPS_IP include:mailgun.org ~all
```

**⚠️ Record order matters:** Create the A record FIRST, then the MX record. The MX value references `mail.yourdomain.com` which must resolve.

## 7. rDNS / PTR Record

Many mail servers reject or delay mail when the receiving server has no PTR record. **Must be set by the hosting provider:**

```
IP: YOUR_VPS_IP
PTR: mail.yourdomain.com
```

How to set by provider: OVH→Horizon dashboard→Instances→Reverse DNS. Hetzner→Robot. Others→support ticket.

## 8. Test

```bash
# Verify port 25 is accessible
echo "EHLO test" | nc -w 3 YOUR_VPS_IP 25

# Send test email via Mailgun relay
echo "Test body" | sudo mail -s "Test Subject" admin@yourdomain.com

# Check logs
tail -f /var/log/mail.log

# Check Mailgun events
MAILGUN_KEY="..."
curl -s --user "api:$MAILGUN_KEY" \
  "https://api.mailgun.net/v3/MAILDOMAIN/events?limit=5&recipient=target@gmail.com"
```

---

## Troubleshooting

### Gmail Rejects with SPF Fail
Add VPS IP to SPF: `v=spf1 ip4:VPS_IP include:mailgun.org ~all`

### Gmail Rejects with DMARC Fail (550-5.7.26)
Only happens when spoofing another domain's From header in test emails. Not an issue with real emails.

### SASL Auth Failed — "no mechanism available"
Install `libsasl2-modules` and set `smtp_sasl_security_options = noanonymous`.

### Gmail Rejects 550-5.7.25 (No PTR)
Use Mailgun relay to bypass. Set PTR with hosting provider for long-term fix.

### External senders can't deliver
Check port 25 open, MX resolves, Postfix accepts `RCPT TO`, firewall, ISP not blocking port 25.
