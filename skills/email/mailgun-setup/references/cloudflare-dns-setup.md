# Cloudflare DNS Setup for Mailgun

Add these DNS records to Cloudflare when setting up a Mailgun custom domain.

## Records to Add

Navigate to Cloudflare Dashboard → your-domain → DNS → Add Record.

| Type | Name | Value | Proxy Status | Notes |
|------|------|-------|-------------|-------|
| MX | `@` or your-domain | `mxa.mailgun.org` (priority 10) | DNS only (grey) | Must not proxy |
| MX | `@` or your-domain | `mxb.mailgun.org` (priority 10) | DNS only (grey) | Must not proxy |
| TXT | `@` or your-domain | `v=spf1 include:mailgun.org ~all` | DNS only (grey) | SPF record |
| CNAME | `email` | `mailgun.org` | DNS only (grey) | Tracking links |
| TXT | `krs._domainkey` | `k=rsa; p=...` | DNS only (grey) | DKIM key |

⚠️ **All Mailgun DNS records must have Proxy Status set to "DNS only" (grey cloud)**. Proxying through Cloudflare will break email delivery.

## Getting the Exact Domain Key (DKIM Value)

The DKIM TXT value is unique per domain. After adding a domain via Mailgun API:
```
POST /v3/domains
```
the response includes `sending_dns_records` array. Find the TXT record with `k=rsa` in its value — that's the DKIM record.

## DNS Propagation Verification

After adding DNS records via Cloudflare API, verify propagation before checking Mailgun:

```bash
# MX records
dig MX kbizhub.com +short
# → 10 mxa.mailgun.org.
# → 10 mxb.mailgun.org.

# SPF TXT record
dig TXT kbizhub.com +short
# → "v=spf1 include:mailgun.org ~all"

# CNAME (use nslookup if dig returns empty — some resolvers handle CNAME differently)
nslookup -type=CNAME email.kbizhub.com 2>/dev/null | grep "canonical name"
# → email.kbizhub.com canonical name = mailgun.org.

# DKIM TXT record (value is very long)
dig TXT krs._domainkey.kbizhub.com +short
# → "k=rsa; p=MIGfMA0GCSqGSIb3DQEBAQUAA4GNADCBiQKBgQCvCKe1...IDAQAB"

# Comprehensive check via Mailgun API
curl -s -u "api:$MAILGUN_KEY" \
  "https://api.mailgun.net/v3/domains/DOMAIN" | \
  python3 -c "import json,sys; d=json.load(sys.stdin); print(f'State: {d[\"domain\"][\"state\"]}'); [print(f'  {r[\"record_type\"]}: valid={r[\"valid\"]}') for r in d.get('sending_dns_records',[])+d.get('receiving_dns_records',[])]"
# → State: unverified (DNS propagation pending, typically 5-30 min)
```

⚠️ If `dig` returns empty for CNAME, `nslookup -type=CNAME` is more reliable since some DNS resolvers treat CNAME aliasing differently than raw record lookups.

## Cloudflare API Token Requirements

To manage DNS records programmatically, the API token must be created with the **DNS:Edit template** which includes exactly:
- `Zone:Read`
- `DNS Records:Read`
- `DNS Records:Edit`

A token that shows `#dns_records:edit` in zone metadata permissions may still fail with `Authentication error` (code 10000) on DNS API calls if the token's scope doesn't explicitly include DNS. Create the token with the DNS template, not the general Zone:Edit template.

## API Commands

```bash
# Get zone ID for your domain
curl -s -H "Authorization: Bearer $CF_TOKEN" \
  "https://api.cloudflare.com/client/v4/zones?name=kbizhub.com"

# Add MX record
curl -s -X POST "https://api.cloudflare.com/client/v4/zones/$ZONE_ID/dns_records" \
  -H "Authorization: Bearer $CF_TOKEN" \
  -H "Content-Type: application/json" \
  --data '{"type":"MX","name":"kbizhub.com","content":"mxa.mailgun.org","priority":10,"ttl":120}'

# Add TXT record (SPF)
curl -s -X POST "https://api.cloudflare.com/client/v4/zones/$ZONE_ID/dns_records" \
  -H "Authorization: Bearer $CF_TOKEN" \
  -H "Content-Type: application/json" \
  --data '{"type":"TXT","name":"kbizhub.com","content":"v=spf1 include:mailgun.org ~all","ttl":120}'

# Add CNAME record (tracking)
curl -s -X POST "https://api.cloudflare.com/client/v4/zones/$ZONE_ID/dns_records" \
  -H "Authorization: Bearer $CF_TOKEN" \
  -H "Content-Type: application/json" \
  --data '{"type":"CNAME","name":"email.kbizhub.com","content":"mailgun.org","ttl":120}'

# Add TXT record (DKIM)
curl -s -X POST "https://api.cloudflare.com/client/v4/zones/$ZONE_ID/dns_records" \
  -H "Authorization: Bearer $CF_TOKEN" \
  -H "Content-Type: application/json" \
  --data '{"type":"TXT","name":"krs._domainkey.kbizhub.com","content":"k=rsa; p=...","ttl":120}'
```
