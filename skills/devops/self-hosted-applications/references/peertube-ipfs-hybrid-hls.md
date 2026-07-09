---
name: peertube-ipfs-hybrid-hls
description: >-
  Integrate IPFS with PeerTube HLS streaming for hybrid CDN delivery.
  First N minutes served from IPFS (fast), rest from PeerTube P2P/HTTP.
  Also covers multi-layer P2P CDN architectures: SwarmCloud WebRTC P2P,
  Clappr.js player integration, Bunny CDN fallback chains, and video
  streaming site analysis (iframe chain, player identification, CDN
  detection). Covers: HLS playlist manipulation with byte-range
  fragmented MP4, IPFS gateway setup, hybrid reverse proxy, Caddy
  configuration, PeerTube API upload & transcoding.
category: devops
---

# PeerTube IPFS Hybrid HLS

Combine IPFS and PeerTube HLS for optimized video delivery. First ~3min from IPFS (fast byte-range serving), rest from PeerTube.

See `references/p2p-cdn-architectures.md` for multi-layer P2P CDN patterns, SwarmCloud integration, Clappr.js player architecture, and video site analysis methodology.

See `references/vrack-cdn-architecture.md` for using OVH vRack private networks as a regional CDN backbone — connect 5+ Edge servers across continents via vRack, cache HLS segments on each, and serve users from the nearest location at zero bandwidth cost between servers.

See `references/domain-censorship-bypass.md` for Korean ISP censorship strategies: Cloudflare Proxy SNI hiding, multi-domain failover, DoH, and IPFS P2P fallback for uninterrupted video delivery.

See `references/cloudflare-video-bypass.md` for Cloudflare ToS video traffic compliance — grey-cloud domain separation strategy that keeps video traffic off Cloudflare's network entirely, avoiding ToS restriction while keeping Cloudflare for web/API.

## PeerTube Scalability (Official Stress Test, Dec 2023)

PeerTube with P2P (WebTorrent) dramatically reduces server load:

| Metric | Value |
|--------|-------|
| Test server | 4 vCore i7-8700 @ 3.2GHz, HDD, 4GB RAM, 1Gbps (~$20/mo) |
| Max concurrent viewers tested | **1,000** (real Chrome browsers, unique IPs) |
| P2P effect (Live Normal) | HTTP 150Mbps → 90Mbps, P2P 370Mbps |
| P2P effect (Live High Latency) | HTTP 65Mbps, P2P 370Mbps |
| P2P effect (VOD) | HTTP 25Mbps, P2P 1,150Mbps (peak 200Mbps HTTP) |
| Half P2P disabled | HTTP 260Mbps, P2P 190Mbps |

**Official FAQ**: "Recommended hardware for a big instance to handle 1,000 concurrent viewers" = 4 vCore, 4GB RAM. With P2P, server bandwidth load drops to ~25-90Mbps for 1,000 viewers vs 2Gbps+ without.

**Practical implications:**
- P2P reduces server throughput requirement by **4-10×** depending on scenario
- Key bottleneck is NOT the server — it's the P2P swarm health (enough peers sharing)
- For VOD viral scenarios, P2P handles up to 1.15Gbps while server only serves ~25Mbps
- Live streaming: P2P ratio depends on latency setting (more latency = better P2P ratio)

## When to Use

- PeerTube instance with limited upstream bandwidth
- Want faster initial buffering for viewers
- Have access to IPFS (local node or pinning service)
- Python available for the hybrid proxy
- Analyzing or building a multi-layer P2P CDN streaming platform

## Architecture

```
Viewer → ontvkorea.com
  → Caddy (port 80/443, TLS)
    → Hybrid Proxy (:9100)
      ├── / → HTML landing page
      ├── /hybrid/playlist.m3u8 → Modified HLS (IPFS + PeerTube)
      ├── /ipfs/{CID} → IPFS Gateway (:8082, byte-range)
      └── /peertube/* → PeerTube Upstream (:9000, fallback)
```

## Full Setup Guide

### 1. Prerequisites

- PeerTube source + PostgreSQL + Redis running
- IPFS (Kubo) installed (`ipfs init` done)
- Python 3, ffmpeg, yt-dlp
- Caddy or nginx for reverse proxy

#### PostgreSQL Setup

```bash
sudo -u postgres psql -c "CREATE USER peertube WITH PASSWORD 'peertube';"
sudo -u postgres psql -c "CREATE DATABASE peertube OWNER peertube;"
sudo -u postgres psql -d peertube -c "CREATE EXTENSION IF NOT EXISTS pg_trgm;"
sudo -u postgres psql -d peertube -c "CREATE EXTENSION IF NOT EXISTS unaccent;"
```

#### Redis Setup
```bash
redis-server --daemonize yes
```

#### Build PeerTube from Source
```bash
cd /opt/peertube-fork
pnpm install --frozen-lockfile       # ~50s
npm run build:server                  # ~2-3min
```

#### Production Config
```yaml
# config/production.yaml — MUST include ALL storage keys
storage:
  tmp: '/opt/peertube-fork/storage/tmp/'
  avatars: '/opt/peertube-fork/storage/avatars/'
  videos: '/opt/peertube-fork/storage/videos/'
  web_videos: '/opt/peertube-fork/storage/web-videos/'
  streaming_playlists: '/opt/peertube-fork/storage/streaming-playlists/'
  original_video_files: '/opt/peertube-fork/storage/original-video-files/'
  logs: '/opt/peertube-fork/storage/logs/'
  thumbnails: '/opt/peertube-fork/storage/thumbnails/'
  previews: '/opt/peertube-fork/storage/previews/'
  torrents: '/opt/peertube-fork/storage/torrents/'
  captions: '/opt/peertube-fork/storage/captions/'
  cache: '/opt/peertube-fork/storage/cache/'
  plugins: '/opt/peertube-fork/storage/plugins/'
  redundancy: '/opt/peertube-fork/storage/redundancy/'
  podcast: '/opt/peertube-fork/storage/podcast/'

secrets:
  peertube: '<run: openssl rand -hex 32>'
```

> ⚠️ **Missing storage keys cause silent transcoding failures**: Jobs complete successfully but files go nowhere. Every storage subdirectory path must be explicitly listed in production.yaml.

### 2. Start IPFS

```bash
# Start with global DHT so content is findable
ipfs daemon

# Configure gateway on free port (avoid Apache on :8080)
ipfs config Addresses.Gateway "/ip4/0.0.0.0/tcp/8082"
ipfs config --json Gateway.PublicGateways '{"*": {"UseSubdomains": false, "Paths": ["/ipfs", "/ipns"]}}'
# Restart after config change
```

### 3. Upload Video & Get HLS

```bash
# Get PeerTube OAuth
curl -s http://peertube:9000/api/v1/oauth-clients/local
# Login
curl -s -X POST http://peertube:9000/api/v1/users/token \
  -d "client_id=..." -d "client_secret=..." \
  -d "grant_type=password" -d "username=root" -d "password=..."

# Upload
TOKEN="..."
curl -X POST http://peertube:9000/api/v1/videos/upload \
  -H "Authorization: Bearer $TOKEN" \
  -F "videofile=@video.mp4" -F "name=..." -F "channelId=1" \
  -F "privacy=1" -F "nsfw=false"

# Wait for transcoding, then get playlist
# Master: /static/streaming-playlists/hls/{uuid}/{variant}-master.m3u8
# 480p:   /static/streaming-playlists/hls/{uuid}/{variant}-480.m3u8
```

### 4. Upload Fragmented MP4 to IPFS

```bash
# Download the fragmented MP4 (single file with byte ranges)
curl -s -o frag.mp4 "http://peertube:9000/static/.../{variant}-480-fragmented.mp4"

# Upload to IPFS + pin
CID=$(ipfs add -Q frag.mp4)
ipfs pin add "$CID"
echo "CID=$CID"
```

### 5. Generate Hybrid Playlist

The HLS playlist uses `#EXT-X-BYTERANGE` directives within a single fragmented MP4. The hybrid playlist replaces the first N segments' URL with the IPFS gateway.

```python
# Keep header, #EXT-X-VERSION, #EXT-X-TARGETDURATION, etc.
# Replace #EXT-X-MAP URI with IPFS gateway URL
# For first CUTOFF segments: use ipfs gateway URL
# For rest: use peertube URL (or all-IPFS if PeerTube files unavailable)

CUTOFF = 45  # ~3 minutes at ~4s segments
```

### 6. Hybrid Proxy (Python)

The proxy intercepts:
- `/` → serve HTML page
- `/hybrid/playlist.m3u8` → serve modified playlist
- `/ipfs/{CID}` → proxy to local IPFS gateway with byte-range passthrough
- Everything else → proxy to PeerTube

Key implementation detail: IPFS gateway supports Range headers for partial content (HTTP 206), matching HLS byte-range requests.

```python
class HybridHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        # Route based on path
        # Proxy IPFS with Range header passthrough
        # Proxy PeerTube as fallback
```

### 7. Caddy Config

```caddy
ontvkorea.com {
    tls admin@example.com
    header Access-Control-Allow-Origin "*"
    reverse_proxy http://127.0.0.1:9100
}
```

### 8. HTML Page

Simple player page with:
- Native `<video>` tag with MP4 source from IPFS
- hls.js for HLS playback (fallback)
- Status bar showing source/resolution info
- Thumbnail poster from PeerTube

## Pitfalls

- **PeerTube storage config**: production.yaml MUST include ALL storage keys (`web_videos`, `streaming_playlists`, `original_video_files`, etc.). Missing keys cause silent transcoding failures (jobs complete but files go nowhere).
- **Port conflicts**: Apache on :8080 is common. Use :8082 for IPFS gateway.
- **HLS structure**: PeerTube uses a SINGLE fragmented MP4 with BYTERANGE offsets, not separate .ts segment files. Upload the whole fragmented.mp4 to IPFS, not individual segments.
- **CORS**: Both the proxy AND IPFS gateway need `Access-Control-Allow-Origin: *` headers for browser HLS players.
- **Mixed content**: When behind HTTPS, all playlist segment URLs must use HTTPS. The proxy should set scheme based on Host header.
- **Tunnels**: localhost.run / serveo.net provide temporary public URLs for testing. Each restart generates a new URL.
- **PeerTube first-run**: PeerTube auto-creates a `root` user with a random password on first start (logged to console). Save this password.
- **Redis**: Required by PeerTube for job queue. Start with `redis-server --daemonize yes`.
- **Caddy reverse_proxy path restriction**: Caddy's `reverse_proxy` directive does NOT support path components in upstream URLs. `reverse_proxy http://127.0.0.1:9100/hybrid/playlist.m3u8` fails with `"for now, URLs for proxy upstreams only support scheme, host, and port components"`. If you need path-based routing, use separate `handle` blocks with `reverse_proxy` to different upstreams or add path rewriting in a single upstream proxy.
- **PeerTube first-run**: PeerTube auto-creates a `root` user with a random password and a NEW OAuth client on each first-start (fresh database). The new client has different `client_id`/`client_secret` than any previous run. Save both the password (logged to console) and the OAuth client credentials from `/api/v1/oauth-clients/local`.
- **Project structure assumptions**: Always check the actual project structure (git remote, directory layout, package.json) before making architecture recommendations. The DTube/Avalon and PeerTube/Minima projects have different blockchain backends and P2P engines — do not conflate them.

## Verification

```bash
CID="QmYourCIDHere"

# Test IPFS gateway
curl -s -o /dev/null -w "%{http_code}" \
  -H "Range: bytes=0-200" \
  "http://127.0.0.1:8082/ipfs/$CID"

# Test hybrid playlist
curl -s "http://127.0.0.1:9100/hybrid/playlist.m3u8" | head -15

# Test via Caddy
curl -s -H "Host: ontvkorea.com" "http://127.0.0.1:80/hybrid/playlist.m3u8" | wc -l

# Count IPFS vs PeerTube URLs in playlist
curl -s "http://127.0.0.1:9100/hybrid/playlist.m3u8" | grep -c "ipfs"
curl -s "http://127.0.0.1:9100/hybrid/playlist.m3u8" | grep -c "peertube"
```

## CID Store

Maintain a mapping from PeerTube video UUID to IPFS CID:

```python
UUID_CID_MAP = {
    "video-uuid-here": "QmYourCID",
}
```

New videos need the fragmented MP4 downloaded and re-uploaded to IPFS, then the playlist regenerated.
