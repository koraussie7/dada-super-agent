# DuckDNS — Free Dynamic DNS

## Overview
DuckDNS provides free `yourname.duckdns.org` subdomains with API-based management. No browser OAuth setup needed after initial account creation.

## Account Setup (One-Time)
1. Go to https://duckdns.org
2. Sign in with Google/GitHub
3. Add a domain (e.g., `myproject`)
4. Copy the token from the dashboard

## API

### Update IP
```bash
curl -s "https://www.duckdns.org/update?domains=myproject&token=TOKEN"
```
Auto-detects your current IPv4 address. Returns `OK` on success.

### Set TXT Record (for DNSLink / verification)
```bash
curl -s "https://www.duckdns.org/update?domains=myproject&token=TOKEN&txt=dnslink=/ipfs/YOUR_CID"
```

### Update with Specific IP
```bash
curl -s "https://www.duckdns.org/update?domains=myproject&token=TOKEN&ip=1.2.3.4"
```

### Alternative URL Format
```bash
curl -s "https://www.duckdns.org/update/myproject/TOKEN"
```

## DNSLink for IPFS
Combine DuckDNS with Cloudflare IPFS Gateway:
```
TXT record: dnslink=/ipfs/QmYourCID
Access at: https://cloudflare-ipfs.com/ipns/myproject.duckdns.org
```

## Limitations
- Subdomain only (`yourname.duckdns.org`)
- No custom domain support (use Cloudflare for custom domains)
- Limited to basic A/AAAA/TXT records
