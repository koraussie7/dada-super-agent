# Concurrent Viewer Capacity Estimation

## Session Origin

June 2026 — user asked a series of capacity questions about video streaming architectures:

1. "110 서버 스팩으로 한서버에서 몇명동시접속 가능?" (How many concurrent on one 110-spec server?)
2. "Peertube 는 서버하나에 2500명접속 가능?" (Can PeerTube handle 2500 per server?)
3. "ovh 서버 vrack 으로 전세계에 5대 설치하면 동시 접속가능수?" (5 OVH vRack servers globally?)
4. "swarm cloud hls clappr caddy cdn cloudflare IPFS 이용하면 서버5대 동시접속자수?" (Full stack: SwarmCloud + CF + IPFS × 5 servers?)
5. "Swarm cloud 빼도 가능?" (Without SwarmCloud?)
6. "Clappr 는 동시접속 증가에 역할 있음 없음??" (Does Clappr affect concurrent capacity?)

## Server Spec (110 Server)

| Spec | Value |
|------|-------|
| CPU | Intel Xeon Gold 6230 @ 2.1GHz, 4 cores (no HT) |
| RAM | 15GB (8.1GB used, 6.3GB available) |
| Disk | SSD, 117GB (99GB used = 86%) |
| Network | 1Gbps (assumed, OVH standard) |

## PeerTube Official Stress Test Reference (Dec 2023)

**Source:** https://joinpeertube.org/news/stress-test-2023

**Test hardware:** 4 vCore i7-8700 @ 3.2GHz, HDD, 4GB RAM, 1Gbps (~$20/month)

**Results:**
- 1,000 concurrent Chrome browsers watching same video
- VOD: HTTP starts at 200Mbps → drops to 25Mbps stable
- VOD: P2P peaks at 2,000Mbps → stabilizes at 1,150Mbps
- Live (normal latency): HTTP 150Mbps → 90Mbps, P2P 370Mbps
- Live (high latency): HTTP 65Mbps, P2P 370Mbps
- Live (50% P2P disabled): HTTP 260Mbps, P2P 190Mbps

**Conclusion:** "a regular PeerTube website (~$20/month) can correctly handle 1,000 concurrent viewers"

## Capacity Formula

```
Effective concurrent viewers = (origin_bandwidth × CDN_offload × P2P_multiplier) / video_bitrate_per_viewer
```

Where:
- `origin_bandwidth`: total server egress (e.g. 1Gbps × 5 servers = 5Gbps)
- `CDN_offload`: Cloudflare absorbs 90-95% of requests → 10-20× multiplier
- `P2P_multiplier`: SwarmCloud/WebTorrent reduces remaining origin load by 70-90% → 3-5× multiplier
- `video_bitrate`: 2Mbps for 720p HLS

## Architecture Comparison

### Bare Metal (No CDN/P2P)

| Servers | Origin BW | Concurrent Viewers |
|---------|:---------:|:------------------:|
| 1       | 1 Gbps    | 500 |
| 5       | 5 Gbps    | 2,500 |

Formula: total_bandwidth / bitrate = 5000 / 2 = 2,500

### + Cloudflare CDN (90-95% cache hit)

| Servers | Origin BW | CF Multiplier | Effective BW | Concurrent Viewers |
|---------|:---------:|:-------------:|:------------:|:------------------:|
| 1       | 1 Gbps    | 10-20×        | 10-20 Gbps   | 5,000-10,000 |
| 5       | 5 Gbps    | 10-20×        | 50-100 Gbps  | 25,000-50,000 |

### + Cloudflare + SwarmCloud P2P (70-90% of remaining offloaded)

| Servers | Origin BW | CF + P2P Mult | Effective BW | Concurrent Viewers |
|---------|:---------:|:-------------:|:------------:|:------------------:|
| 1       | 1 Gbps    | 30-50×        | 30-50 Gbps   | 30,000-50,000 |
| 5       | 5 Gbps    | 30-50×        | 150-250 Gbps | 150,000-250,000 |

### Full Stack: CF + P2P + IPFS (+50% dedup)

| Servers | Concurrent Viewers |
|---------|:------------------:|
| 1       | 40,000-50,000 |
| 5       | 200,000-250,000 |

## Key Insights

### 1. Clappr.js has zero impact on capacity
Clappr is a client-side player (renders video in browser). It doesn't affect server load. The server's job ends at serving the .m3u8 playlist — Clappr/hls.js handles the rest.

### 2. SwarmCloud P2P is optional for moderate scale
Without P2P, Cloudflare CDN alone pushes capacity to 25,000-50,000 concurrent on 5 servers. P2P (SwarmCloud or WebTorrent) is only needed above that scale.

### 3. CDN cache ratio is the single most important factor
A 90% → 95% cache hit improvement doubles effective capacity. HLS segments (`.ts` files) are ideal for CDN caching — static, immutable, content-addressable.

### 4. vRack benefits
OVH vRack provides free internal bandwidth between servers. Benefits include:
- No egress cost for server-to-server sync/replication
- Low latency (0.5-2ms) for DB replication
- Regional P2P swarms (US/Europe/Asia peers share locally)
- Auto-failover: if 1 server dies, remaining 4 absorb the load

### 5. Server hardware is rarely the bottleneck
The PeerTube test proved: $20/month server (4GB RAM, HDD!) with P2P handles 1,000 concurrent viewers. The bottleneck hierarchy:

1. Serving path layers (proxy count)
2. CDN/P2P offload ratio
3. Segment size (4s vs 10s)
4. Network bandwidth
5. Server CPU/RAM (only for API/metadata)

## Edge Cases

### Live Streaming vs VOD
- Live: all viewers watch same segments → higher P2P efficiency, lower HTTP load
- VOD: viewers at different timestamps → P2P less effective for early viewers
- Live + High Latency setting: best P2P ratio (browsers have more buffer time)

### Geographic Distribution
- Single region: P2P efficiency is highest (same ISP/region peers)
- Global spread: cross-region P2P less efficient, CDN matters more
- vRack + Geo-DNS (like Cloudflare load balancing): each region served by nearest cluster

### Disk Space Constraint
The 110 server is at 86% disk (99G/117G). This is a practical limit — capacity is bounded by available storage for video content, not by compute.

## Verdict

| Question | Answer |
|----------|--------|
| 1 server, bare metal | 500 concurrent |
| 1 server + CF + P2P | 30,000-50,000 concurrent |
| 5 servers + CF only | 25,000-50,000 concurrent |
| 5 servers + CF + P2P + IPFS | 200,000-250,000 concurrent |
| Does Clappr help? | No, it's just a player |
| Can CF alone handle it? | Yes, up to 50,000 on 5 servers |
