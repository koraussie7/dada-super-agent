# IPFS Censorship-Resistant Gateway (Caddy + Cloudflare + DNSLink)

## Architecture

```
사용자 → https://DOMAIN/ipfs/CID
             ↓
         Cloudflare Proxy ☁️  ← ISP sees "normal Cloudflare traffic"
             ↓ (orange cloud ON, origin cert or self-signed)
         Caddy handle /ipfs/* { reverse_proxy localhost:IPFS_GW_PORT }
             ↓
         IPFS Gateway (localhost:PORT)
             ↓
         IPFS Network
```

## Quick Setup

### 1. Find IPFS Gateway Port

```bash
cat ~/.ipfs/config | python3 -c "import json,sys; c=json.load(sys.stdin); print('Gateway:', c.get('Addresses',{}).get('Gateway',''))"
ss -tlnp | grep ipfs
```

### 2. Add Caddy Route (inside the domain block)

```caddy
# ── IPFS Gateway (censorship‑resistant content) ──
handle /ipfs/* {
    reverse_proxy 127.0.0.1:8082
}
handle /ipns/* {
    reverse_proxy 127.0.0.1:8082
}
```

Place BEFORE any catch-all `handle /*` block, AFTER service-specific handles.

```bash
caddy fmt --overwrite /etc/caddy/Caddyfile
caddy reload --config /etc/caddy/Caddyfile
```

### 3. Upload Content & Get CID

```bash
CID=$(ipfs add -Q --pin /path/to/file.html)
echo "$CID"
```

### 4. Test Direct Gateway

```bash
curl -s http://127.0.0.1:IPFS_GW_PORT/ipfs/$CID | head -5
# → HTML content = gateway works
```

### 5. Test Through Caddy (locally or via Cloudflare)

```bash
curl -s https://DOMAIN/ipfs/$CID | head -5
```

## DNSLink (CNAME-style IPFS Resolution)

DNSLink maps a domain to an IPFS CID via TXT record so users visit a clean domain instead of `/ipfs/CID`.

### Add TXT Record at Cloudflare

| Field | Value |
|-------|-------|
| Type | `TXT` |
| Name | `_dnslink` |
| Value | `dnslink=/ipfs/CID_HERE` |
| Proxy | 🔴 OFF (DNS only) |
| TTL | `60` |

### Verification

```bash
dig TXT _dnslink.DOMAIN +short
# → "dnslink=/ipfs/Qm..."
```

With DNSLink set, `https://DOMAIN` automatically resolves to the CID content when the IPFS gateway handles the request.

## Censorship Resistance Properties

| Attack Vector | Mitigation | Hardness |
|---------------|-----------|----------|
| DNS censorship | Cloudflare DNS (anycast) | Very Hard |
| IP blocking | Cloudflare reverse proxy hides origin | Very Hard |
| SNI filtering | Cloudflare terminates TLS; origin sees Cloudflare IP | Very Hard |
| DPI (deep packet inspection) | Traffic looks like normal HTTPS to Cloudflare | Very Hard |
| Public gateway blocking | Custom domain + dedicated gateway | Very Hard |
| IPFS protocol blocking | Content accessed via HTTPS, not direct IPFS protocol | Very Hard |

**To block this setup, an ISP must block Cloudflare entirely** — which would break thousands of normal websites. This is the fundamental strength of the approach.

## Troubleshooting

### 404 on /ipfs/* through Caddy

**Cause:** The `handle /ipfs/*` block is placed AFTER a catch-all `handle /*` block. Caddy evaluates handlers in order — the catch-all catches `/ipfs/*` first.

**Fix:** Move the IPFS block BEFORE the catch-all. Also verify with `caddy fmt` then reload.

### SSL Handshake Failure (525) through Cloudflare

**Cause:** Cloudflare proxy (orange cloud) is ON but Caddy's Let's Encrypt cert doesn't cover the domain/subdomain.

**Fix:** Either:
- Use Cloudflare Origin CA certificate (15-year, covers any subdomain) instead of Let's Encrypt
- Or use the root domain that already has a valid cert, and add `handle /ipfs/*` to ITS Caddy block
- Or temporarily set Cloudflare to DNS-only (grey cloud) while Let's Encrypt validates

### "No space left on device" from IPFS datastore

**Cause:** LevelDB corruption in `~/.ipfs/datastore/`. The `.log` file may be stale.

**Fix:**
```bash
pkill ipfs
rm -f ~/.ipfs/datastore/000*.log  # remove stale write-ahead logs
ipfs repo verify
ipfs repo gc
ipfs daemon &
```

## Key Files

- `~/.ipfs/config` — IPFS node config (gateway port, API port, swarm addresses)
- `~/.ipfs/datastore/` — LevelDB datastore (can corrupt, see troubleshooting)
- `/etc/caddy/Caddyfile` — Caddy config with `handle /ipfs/*` and `handle /ipns/*` blocks

## IPFS Node Management

```bash
# Status
ipfs id  # peer ID, addresses
ipfs swarm peers | wc -l  # connected peers

# Content
ipfs add -Q --pin <file>  # add and pin
ipfs pin ls                # list pinned CIDs
ipfs repo gc               # garbage collect

# Daemon
pkill ipfs; ipfs daemon &  # restart
```
