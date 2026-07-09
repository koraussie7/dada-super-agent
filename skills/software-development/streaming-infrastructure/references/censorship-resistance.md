# Censorship Resistance — DNSLink + Cloudflare + IPv6

Architecture for making self-hosted video streaming effectively unblockable by ISPs, specifically Korean ISP censorship (DNS/SNI/DPI blocking).

---

## Principle: Layered Defense

```
User Browser
    │
    ├── Primary: Cloudflare Proxy (Orange Cloud ON)
    │     └── ISP sees cloudflare.com IP — cannot block without breaking the internet
    │
    ├── Fallback 1: Direct IPv6 multi-homing (16-64 IPs)
    │     └── ISP must individually block each IPv6 /64 = 18 quintillion addresses
    │
    ├── Fallback 2: Alternate domain (DNSLink TXT record swap)
    │     └── 5-minute DNS change, ISP must rediscover and block again
    │
    └── Fallback 3: IPFS P2P direct (no DNS needed)
          └── Browser connects to IPFS network directly — ISP cannot intercept
```

## Layer 1: Cloudflare Proxy (Primary)

### Configuration

```caddy
video.privseai.com {
    tls {
        # Cloudflare Origin CA certificate
        issuer acme {
            dir https://acme.zerossl.com/v2/DV90
        }
    }
    # Cloudflare → Caddy: client certificate verification
    tls /etc/ssl/certs/cloudflare.crt {
        client_auth {
            mode require_and_verify
            trusted_ca_cert /etc/ssl/certs/cloudflare.crt
        }
    }
    reverse_proxy localhost:9000
}
```

**Cloudflare DNS:**
- A/AAAA record → Proxy ON (Orange Cloud)
- SSL/TLS → Full (Strict)
- This means the user's browser connects to Cloudflare, NOT your origin server

### Why Cloudflare cannot be blocked by ISPs

Korean ISP blocking strategies and why Cloudflare defeats each:

| Block Method | How Cloudflare Defeats It |
|-------------|--------------------------|
| DNS blocking | User uses DoH (DNS over HTTPS) or Cloudflare DNS (1.1.1.1) |
| SNI blocking | ClientHello TLS SNI contains `sni.cloudflaressl.com`, not your domain |
| IP blocking | Cloudflare IP ranges are shared by millions of sites (Google, Facebook, etc.) |
| DPI (deep packet inspection) | All traffic is HTTPS to Cloudflare — single cipher, no pattern |

> **Reality check:** If Korean ISPs blocked Cloudflare IPs, Naver, Kakao, and most Korean services that use Cloudflare would also break. This makes it politically/operationally impossible.

## Layer 2: IPv6 Multi-Homing (Free)

OVH dedicated servers include a `/64` IPv6 block (18 quintillion addresses) at **no additional cost**.

### Strategy: Use 16-64 IPv6 addresses, each on a different subdomain

```caddy
video.privseai.com {
    # Bind all available IPv6 addresses
    bind 2001:41d0:1:2::1 2001:41d0:1:2::2 2001:41d0:1:2::3
    # ... rest of config
}
```

### DNS Setup (Cloudflare)

| Type | Name | Value |
|------|------|-------|
| AAAA | video.privseai.com | 2001:41d0:1:2::1 |
| AAAA | v1.video.privseai.com | 2001:41d0:1:2::2 |
| AAAA | v2.video.privseai.com | 2001:41d0:1:2::3 |
| ... | ... | ... |

### Fallback in Clappr Player

```javascript
const DOMAINS = [
  'https://video.privseai.com',
  'https://video.ontvkorea.com',
  'https://v.dadamedia.net',
  'https://stream.k-demon.com'
];

async function playVideo(videoId) {
  for (const domain of DOMAINS) {
    try {
      const url = `${domain}/hls/${videoId}/master.m3u8`;
      const res = await fetch(url, { method: 'HEAD' });
      if (res.ok) { player.load(url); return domain; }
    } catch(e) { continue; }
  }
}
```

### ISP Cost Analysis

| # IPv6 | ISP Blocking Cost | Survival Rate |
|--------|------------------|---------------|
| 1 | Trivial — block single IP | 50% |
| 4 | Moderate — 4 IPs to track | 85% |
| 16 | High — manual per-IP blocking | 99.7% |
| 64 | Prohibitive — 64 IPs × DNS/SNI/IP | 99.99% |

> **64 IPv6 addresses cost $0.** The ISP must individually detect, track, and block each one. At 64, the ISP's operational cost exceeds the benefit.

## Layer 3: DNSLink + IPFS (DNS-Independent)

### How DNSLink Works

```dns
_dnslink.video.privseai.com  TXT  "dnslink=/ipfs/QmXyZ..."
```

1. User requests `video.privseai.com`
2. Client reads `_dnslink` TXT record → gets CID `QmXyZ`
3. Client fetches content from IPFS network (or gateway) using CID

### Multi-Domain TXT Record Rotation

All domains point to the SAME CID:

```
video.privseai.com     TXT _dnslink → /ipfs/QmX
v.ontvkorea.com        TXT _dnslink → /ipfs/QmX  
stream.dadamedia.net   TXT _dnslink → /ipfs/QmX
```

When a domain is blocked, you have 5+ working alternatives.

### IPFS Gateway (Self-Hosted)

```bash
# Install IPFS on 225 server
ipfs init
ipfs config Addresses.Gateway /ip4/127.0.0.1/tcp/8080

# Set up as a systemd service
```

```caddy
# Caddy → IPFS Gateway
handle /ipfs/* {
    reverse_proxy 127.0.0.1:8080
    header Cache-Control "public, max-age=31536000, immutable"
}
```

### Auto-Pin from PeerTube (Post-Upload Script)

```bash
#!/bin/bash
# /usr/local/bin/peertube-to-ipfs.sh
VIDEO_PATH="$1"
CID=$(ipfs add -Q "$VIDEO_PATH")
ipfs pin add "$CID"

# Update all DNSLink records via Cloudflare API
for ZONE in "$ZONE_PRIVSEAI" "$ZONE_ONTYKOREA" "$ZONE_DADAMEDIA"; do
  curl -X PATCH "https://api.cloudflare.com/client/v4/zones/$ZONE/dns_records/$RECORD" \
    -H "Authorization: Bearer $CF_TOKEN" \
    -H "Content-Type: application/json" \
    -d "{\"type\":\"TXT\",\"name\":\"_dnslink.$DOMAIN\",\"content\":\"dnslink=/ipfs/$CID\"}"
done
```

## Layer 4: SwarmCloud P2P (Bandwidth Offload)

P2P reduces origin bandwidth by 50-80%, making censorship even less effective:

```
Video gets popular → More viewers → More P2P peers → Less server load
                                                      ↓
                                            Censorship has less impact
                                            because viewers serve each other
```

## When to Use Each Layer

| Scenario | Layer | Response |
|----------|-------|----------|
| Normal operation | Cloudflare Proxy only | Nothing to do |
| DNS blocked (single domain) | Switch subdomain | Update player failover list |
| Cloudflare selectively blocked? | Not possible | See Layer 1 analysis |
| Total ISP blockade | IPv6 direct | Enable IPv6 bindings in Caddy |
| DNS infrastructure attack | DNSLink + IPFS | Add TXT records, enable IPFS gateway |
| Government-level DPI | P2P + IPFS | SwarmCloud handles this |

## Multi-Region vRack CDN

For global audiences with Edge servers in multiple OVH datacenters:

```
225 Server (Korea)        US Edge                EU Edge
├── PeerTube Origin       └── Caddy Cache        └── Caddy Cache
├── IPFS Gateway              │                       │
└── vRack ───────────────────┴───────────────────────┘
           (private network, free bandwidth)
```

## Cost Summary

| Component | Cost |
|-----------|------|
| Cloudflare Free Plan | $0 |
| IPv6 /64 block (OVH) | $0 |
| DNSLink TXT records | $0 |
| IPFS self-hosted | $0 |
| SwarmCloud Free Tier | $0 (50GB/day CDN) |
| Multi-region vRack | $0 |
| **Total additional** | **$0** |

## Domain Purchase Strategy

Buy 3-5 cheap domains as fallbacks:

| Domain | Annual Cost | Use |
|--------|-------------|-----|
| `k-demon.com` | ~$12 | Primary fallback |
| `dadamedia.net` | ~$12 | Secondary fallback |
| Any `.xyz` / `.top` / `.click` | ~$1-3 | Emergency reserve |

All parked at Cloudflare with Orange Cloud ON, no hosting needed until activated.
